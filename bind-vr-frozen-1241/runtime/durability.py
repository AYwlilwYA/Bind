"""Durable event activation over the one Bind engine, with a generic outbox.

The persisted unit is an explicit graph state plus an unconsumed event, not a
serialized Python frame. Each event is evaluated by the pinned JSON graph's
entry definition. It returns state/reconciliation-state and declarative generic
commands; this module never chooses a payment retry, order outcome or amount.
SQLite commits local input consumption, state, outputs and outbox atomically.
There is NO atomic transaction with an arbitrary external service. A crash in
that interval is handled by re-delivering the same intent identity to an
independent idempotent host. Unknown operations remain reconcilable after TTL.
"""
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import json
import os
import sqlite3

ROOT = 'root'
ACTIVE, EXPIRED, CLOSED = 'Active', 'Expired', 'Closed'
SYSTEM_TTL = '__durable_ttl__'


class DurableError(RuntimeError):
    pass


def need(test, message):
    if not test: raise DurableError(message)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def decode(value):
    return json.loads(value) if value is not None else None


def hash_value(value):
    return sha256(encode(value).encode('utf-8')).hexdigest()


def ident(value):
    return type(value) is str and bool(value)


def token(value):
    need(ident(value) or type(value) is int, 'context identity must be nonempty text or integer')
    return encode(value)


def priority(value):
    need(type(value) is int, 'event priority must be integer')
    return value


def millis(value):
    need(type(value) is int and value >= 0, 'virtual time must be nonnegative integer milliseconds')
    return value


class DurableRuntime:
    """Single durable journal writer; separate host protocol, deterministic clock.

    A service supplies submit(intent), next_due(), pending(now), acknowledge(id).
    The service is an independent process-safe adapter, not part of graph IR.
    Its receipt envelope is authenticated by that trusted local adapter; key,
    payload, intent, source and terminal evidence are checked again at ingress.
    `fault(point)` is an optional test-only subprocess crash hook.
    """
    def __init__(self, path, service, *, fault=None, budget=100000):
        self._writer_lock=None
        if os.fspath(path) != ':memory:':
            # SQLite protects each local transaction, not the external call
            # between them. One journal dispatcher owns the file at a time.
            # Kernel releases the lock on actual SIGKILL; no stale owner file.
            import fcntl
            handle=open(os.fspath(path)+'.writer.lock','a+b')
            try:fcntl.flock(handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:
                handle.close();raise DurableError('durable journal already has an active writer')
            self._writer_lock=handle
        self.db = sqlite3.connect(path, isolation_level=None, timeout=30)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute('PRAGMA foreign_keys=ON')
        self.service, self.fault, self.budget = service, fault, budget
        self.db.executescript('''
          CREATE TABLE IF NOT EXISTS metadata(k TEXT PRIMARY KEY,v TEXT NOT NULL);
          INSERT OR IGNORE INTO metadata VALUES('now','0');
          CREATE TABLE IF NOT EXISTS versions(id TEXT PRIMARY KEY, graph TEXT NOT NULL, snapshot TEXT, content_hash TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS roots(id TEXT PRIMARY KEY, version TEXT NOT NULL, state TEXT, reconcile TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS contexts(root TEXT NOT NULL, token TEXT NOT NULL, parent TEXT,
            phase TEXT NOT NULL CHECK(phase IN ('Active','Expired','Closed')), created INTEGER NOT NULL,
            expired INTEGER, ttl INTEGER, closed INTEGER, deadline INTEGER, PRIMARY KEY(root,token));
          CREATE TABLE IF NOT EXISTS inbox(seq INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT UNIQUE NOT NULL,
            root TEXT NOT NULL,ctx TEXT NOT NULL,due INTEGER NOT NULL,priority INTEGER NOT NULL,
            kind TEXT NOT NULL,payload TEXT NOT NULL,source TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',note TEXT,processed_at INTEGER);
          CREATE INDEX IF NOT EXISTS inbox_due ON inbox(status,due,priority,seq);
          CREATE TABLE IF NOT EXISTS intents(id TEXT PRIMARY KEY,root TEXT NOT NULL,ctx TEXT NOT NULL,
            endpoint TEXT NOT NULL,op_key TEXT NOT NULL,payload TEXT NOT NULL,meta TEXT NOT NULL,
            kind TEXT NOT NULL,priorities TEXT NOT NULL,allow_expired TEXT NOT NULL,allow_closed TEXT NOT NULL,
            created INTEGER NOT NULL,status TEXT NOT NULL,local_live INTEGER NOT NULL);
          CREATE TABLE IF NOT EXISTS leases(intent TEXT PRIMARY KEY,root TEXT NOT NULL,ctx TEXT NOT NULL,policy TEXT NOT NULL,
            status TEXT NOT NULL,stop_requested INTEGER,watch_due INTEGER,terminate_requested INTEGER,ack_due INTEGER,
            released_at INTEGER,evidence TEXT);
          CREATE TABLE IF NOT EXISTS operations(root TEXT NOT NULL,op_key TEXT NOT NULL,version TEXT NOT NULL,
            endpoint TEXT NOT NULL,payload TEXT NOT NULL,status TEXT NOT NULL,receipt_id TEXT,
            PRIMARY KEY(root,op_key));
          CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY,root TEXT, intent TEXT NOT NULL,envelope TEXT NOT NULL,
            status TEXT NOT NULL,note TEXT);
          CREATE TABLE IF NOT EXISTS outputs(seq INTEGER PRIMARY KEY AUTOINCREMENT,root TEXT NOT NULL,
            time INTEGER NOT NULL,name TEXT NOT NULL,value TEXT NOT NULL);
        ''')

    def close(self):
        self.db.close()
        if self._writer_lock is not None:
            self._writer_lock.close();self._writer_lock=None
    def __enter__(self): return self
    def __exit__(self, *_): self.close()

    @contextmanager
    def _tx(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield
            self.db.execute('COMMIT')
        except BaseException:
            if self.db.in_transaction: self.db.execute('ROLLBACK')
            raise

    def _crash(self, point):
        if self.fault is not None: self.fault(point)

    @property
    def now(self): return int(self.db.execute("SELECT v FROM metadata WHERE k='now'").fetchone()[0])
    @property
    def head(self):
        row=self.db.execute("SELECT v FROM metadata WHERE k='head'").fetchone()
        return row[0] if row else None

    def publish(self, source, version=None):
        """Store immutable graph bytes, optionally exact exported VersionStore version."""
        from .engine import Engine
        snapshot = source.export(version) if hasattr(source, 'export') else None
        graph = snapshot['graph'] if snapshot is not None else source
        # Validate with the same engine before publishing. No execution here.
        Engine(graph)
        content = hash_value(graph)
        if snapshot is not None:
            from .versioning import VersionStore
            VersionStore.restore(snapshot)
            vid = hash_value(snapshot)
        else:
            vid=content
        encoded=encode(graph); saved=encode(snapshot) if snapshot is not None else None
        with self._tx():
            self.db.execute('INSERT OR IGNORE INTO versions VALUES(?,?,?,?)',(vid,encoded,saved,content))
            row=self.db.execute('SELECT * FROM versions WHERE id=?',(vid,)).fetchone()
            need(row['graph']==encoded and row['snapshot']==saved and row['content_hash']==content, 'version identity collision')
            self.db.execute("INSERT INTO metadata(k,v) VALUES('head',?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",(vid,))
        return vid

    def versions(self):return [dict(row) for row in self.db.execute('SELECT id,content_hash FROM versions ORDER BY id')]

    def collect_versions(self):
        """Closed execution contexts do not pin forever; unresolved operations do."""
        with self._tx():
            keep={self.head}
            keep.update(r[0] for r in self.db.execute("SELECT DISTINCT r.version FROM roots r JOIN contexts c ON c.root=r.id WHERE c.phase!='Closed'"))
            keep.update(r[0] for r in self.db.execute("SELECT DISTINCT version FROM operations WHERE status IN ('unknown','conflict')"))
            keep.update(r[0] for r in self.db.execute("SELECT DISTINCT r.version FROM roots r JOIN intents i ON i.root=r.id WHERE i.local_live=1"))
            removed=[r[0] for r in self.db.execute('SELECT id FROM versions') if r[0] not in keep]
            self.db.executemany('DELETE FROM versions WHERE id=?',[(v,) for v in removed])
        return sorted(removed)

    def _context(self, root, ctx):
        row=self.db.execute('SELECT * FROM contexts WHERE root=? AND token=?',(root,token(ctx))).fetchone()
        need(row is not None, 'unknown context identity')
        return row

    def _root(self, root):
        row=self.db.execute('SELECT * FROM roots WHERE id=?',(root,)).fetchone();need(row is not None,'unknown root')
        return row

    def _enqueue(self, id,root,ctx,due,rank,kind,payload,source):
        need(ident(id) and ident(kind), 'invalid event identity');millis(due);priority(rank)
        self._context(root,ctx)
        self.db.execute('INSERT INTO inbox(id,root,ctx,due,priority,kind,payload,source) VALUES(?,?,?,?,?,?,?,?)',
            (id,root,token(ctx),due,rank,kind,encode(payload),source))

    def start(self, root, state, *, version=None, event='start', payload=None, priority=0):
        need(ident(root), 'invalid root identity');version=version or self.head
        with self._tx():
            need(self.db.execute('SELECT 1 FROM versions WHERE id=?',(version,)).fetchone() is not None, 'missing pinned version')
            self.db.execute('INSERT INTO roots VALUES(?,?,?,?)',(root,version,encode(state),encode(None)))
            self.db.execute('INSERT INTO contexts(root,token,parent,phase,created) VALUES(?,?,?,?,?)',(root,token(ROOT),None,ACTIVE,self.now))
            self._enqueue('start:'+root,root,ROOT,self.now,priority,event,payload,'external')
        return root

    def post(self, root, kind, payload=None, *, at=None, priority=1, event_id=None, context=ROOT):
        at=self.now if at is None else millis(at)
        need(at>=self.now,'cannot schedule a new event in the past')
        event_id=event_id or 'event:'+hash_value([root,context,at,priority,kind,payload])
        with self._tx():self._enqueue(event_id,root,context,at,priority,kind,payload,'external')
        return event_id

    def _open(self,root,cmd,now):
        ctx=cmd['context'];parent=cmd.get('parent',ROOT)
        need(self._context(root,parent)['phase']==ACTIVE,'parent not active')
        deadline=now+millis(cmd['timeout']) if 'timeout' in cmd else None
        self.db.execute('INSERT INTO contexts(root,token,parent,phase,created,deadline) VALUES(?,?,?,?,?,?)',(root,token(ctx),token(parent),ACTIVE,now,deadline))

    def _request_lease_stop(self,root,ctx,now,*,expiring=False):
        # The local graph lifetime ends immediately, but an external lease is
        # a separate resource: do not equate close with physical stop/ack.
        for row in self.db.execute("""SELECT l.*,i.status AS intent_status,i.allow_expired FROM leases l
                JOIN intents i ON i.id=l.intent WHERE l.root=? AND l.ctx=? AND l.status IN ('pending','active')""",
                (root,token(ctx))).fetchall():
            policy=decode(row['policy'])
            if (expiring and policy['retain_on_expired'] and decode(row['allow_expired'])
                    and row['intent_status']=='sent'):
                continue
            self.db.execute("UPDATE leases SET status='stop_pending',stop_requested=? WHERE intent=?",(now,row['intent']))

    def _close_context(self,root,ctx,now):
        target=token(ctx)
        # All descendants are closed in one local transition. Local handle
        # release is distinct from whether an external result is known.
        keys=[target];i=0
        while i<len(keys):
            children=[r[0] for r in self.db.execute('SELECT token FROM contexts WHERE root=? AND parent=?',(root,keys[i]))]
            keys.extend(children);i+=1
        for key in keys:
            self.db.execute("UPDATE contexts SET phase='Closed',closed=? WHERE root=? AND token=? AND phase!='Closed'",(now,root,key))
            self.db.execute("UPDATE intents SET local_live=0,status=CASE WHEN status='pending' THEN 'suppressed' ELSE status END WHERE root=? AND ctx=?",(root,key))
            self._request_lease_stop(root,decode(key),now)

    def _expire(self,root,ctx,ttl,now,event_id):
        ttl=millis(ttl);row=self._context(root,ctx)
        need(row['phase']==ACTIVE,'only active context may expire')
        self.db.execute("UPDATE contexts SET phase='Expired',expired=?,ttl=? WHERE root=? AND token=?",(now,now+ttl,root,token(ctx)))
        self.db.execute("UPDATE intents SET status='suppressed',local_live=0 WHERE root=? AND ctx=? AND status='pending'",(root,token(ctx)))
        self._request_lease_stop(root,ctx,now,expiring=True)
        self._enqueue(event_id+':ttl:'+hash_value(ctx),root,ctx,now+ttl,100,SYSTEM_TTL,None,'system')

    def _dispatch_intent(self,root,id,cmd,now):
        ctx=cmd.get('context',ROOT)
        current=self._context(root,ctx)
        need(current['phase']==ACTIVE and self._context(root,ROOT)['phase']==ACTIVE
             and (current['deadline'] is None or now<current['deadline']),'expired or closed context cannot dispatch')
        endpoint,key=cmd['endpoint'],cmd['operation_key'];payload=encode(cmd['payload'])
        need(ident(endpoint) and ident(key) and ident(cmd['receipt_kind']),'invalid external operation identity')
        priorities=cmd.get('priorities',{})
        need(type(priorities) is dict and all(ident(k) and type(v) is int for k,v in priorities.items()),'invalid receipt priorities')
        late,closed=cmd.get('allow_expired',[]),cmd.get('allow_closed',[])
        need(all(type(x) is list and all(ident(v) for v in x) for x in (late,closed)),'invalid explicit receipt subscriptions')
        version=self._root(root)['version']
        self.db.execute('INSERT OR IGNORE INTO operations VALUES(?,?,?,?,?,?,NULL)',(root,key,version,endpoint,payload,'unknown'))
        op=self.db.execute('SELECT * FROM operations WHERE root=? AND op_key=?',(root,key)).fetchone()
        need(op['payload']==payload and op['endpoint']==endpoint and op['version']==version,'operation key cannot change endpoint, payload or version')
        need(op['status']=='unknown','terminal operation cannot dispatch again')
        self.db.execute('INSERT INTO intents VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,1)',(id,root,token(ctx),endpoint,key,payload,
            encode(cmd.get('metadata')),cmd['receipt_kind'],encode(priorities),encode(late),encode(closed),now,'pending'))
        if 'lease' in cmd:
            policy=cmd['lease']
            need(type(policy) is dict and set(policy)=={'watchdog_ms','retain_on_expired','watch_action'}
                 and type(policy['retain_on_expired']) is bool and policy['watch_action'] in ('quarantine','terminate_if_isolated'),
                 'invalid external lease policy')
            millis(policy['watchdog_ms'])
            self.db.execute("INSERT INTO leases(intent,root,ctx,policy,status) VALUES(?,?,?,?, 'pending')",(id,root,token(ctx),encode(policy)))

    def _resolve(self,root,cmd,event):
        # Settlement may never be inferred from timeout, cancellation or a
        # graph's unverified guess. A terminal authenticated host receipt is
        # required; contradictory terminal evidence remains a reconciliation conflict.
        evidence=event.get('receipt')
        need(type(evidence) is dict and evidence.get('authorized') is True and evidence.get('terminal') is True,
             'resolution requires an authorized terminal receipt')
        key=cmd['operation_key'];status=cmd['status']
        need(key==evidence['operation_key'] and status in ('confirmed','failed')
             and (status=='confirmed')==(evidence.get('success') is True),'resolution receipt mismatch')
        op=self.db.execute('SELECT * FROM operations WHERE root=? AND op_key=?',(root,key)).fetchone();need(op is not None,'unknown operation')
        previous=op['status'];receipt_id=evidence.get('receipt_id')
        need(status!='confirmed' or ident(receipt_id),'confirmed receipt needs stable external receipt identity')
        # A distinct successful receipt for an already-confirmed operation is
        # conflicting evidence (e.g. provider dedup off), not an ordinary retry.
        same_receipt=previous==status and op['receipt_id']==receipt_id
        terminal=status if previous=='unknown' or same_receipt else 'conflict'
        retained=receipt_id if previous=='unknown' else op['receipt_id']
        self.db.execute('UPDATE operations SET status=?,receipt_id=? WHERE root=? AND op_key=?',(terminal,retained,root,key))

    def _activate(self,root,event):
        from .engine import Engine
        row=self.db.execute('SELECT * FROM versions WHERE id=?',(root['version'],)).fetchone();need(row is not None,'pinned graph missing')
        graph=decode(row['graph']);need(hash_value(graph)==row['content_hash'],'pinned graph hash mismatch')
        if row['snapshot'] is not None:
            from .versioning import VersionStore
            snapshot=decode(row['snapshot']);need(hash_value(snapshot)==root['version'],'version transport hash mismatch')
            source=VersionStore.restore(snapshot)
        else:
            need(hash_value(graph)==root['version'],'version content identity mismatch')
            source=graph
        machine=Engine(source,budget=self.budget)
        root_phase=self._context(root['id'],ROOT)['phase']
        state=decode(root['reconcile'] if root_phase==CLOSED else root['state'])
        ctx=machine.submit(graph['entry'],{'state':state,'event':event})
        machine.run()
        outcome=machine.result(ctx)
        need(outcome['status']=='returned',f"graph activation incomplete: {outcome.get('status')} {outcome.get('error')}")
        result=outcome['value']
        need(type(result) is dict and {'state','commands'}<=set(result)<= {'state','commands','reconcile'} and type(result['commands']) is list,'invalid durable activation result')
        return result

    def _event(self,row):
        root,ctx,now=row['root'],decode(row['ctx']),max(row['due'],self.now)
        phase=self._context(root,ctx)['phase'];root_phase=self._context(root,ROOT)['phase']
        if row['source']=='system':
            need(row['kind']==SYSTEM_TTL,'invalid system event')
            if phase==EXPIRED:self._close_context(root,ctx,now)
            if ctx==ROOT and self._context(root,ROOT)['phase']==CLOSED:self.db.execute('UPDATE roots SET state=NULL WHERE id=?',(root,))
            return 'consumed','TTL release; operation outcome retained separately'
        receipt=decode(row['payload']) if row['source']=='receipt' else None
        callbacks=None
        if receipt is not None:
            intent=self.db.execute('SELECT * FROM intents WHERE id=?',(receipt['intent_id'],)).fetchone();need(intent is not None,'receipt intent missing')
            if not receipt['authorized'] and phase!=ACTIVE:return 'ignored','invalid late receipt'
            if phase==EXPIRED and receipt['outcome'] not in decode(intent['allow_expired']):return 'ignored','expired receipt has no subscription'
            if (phase==CLOSED or root_phase==CLOSED) and receipt['outcome'] not in decode(intent['allow_closed']):return 'ignored','closed receipt has no subscription'
            if not self.db.execute('SELECT 1 FROM versions WHERE id=?',(self._root(root)['version'],)).fetchone():
                return 'ignored','retired version; receipt retained for independent reconciliation'
        elif phase!=ACTIVE or root_phase!=ACTIVE:return 'ignored','nonactive context cannot consume local work'
        event={'id':row['id'],'kind':row['kind'],'payload':decode(row['payload']),'context':ctx,
               'phase':phase,'root_phase':root_phase,'now':now,'due':row['due'],'source':row['source'],'receipt':receipt}
        result=self._activate(self._root(root),event)
        for index,cmd in enumerate(result['commands']):
            need(type(cmd) is dict and ident(cmd.get('op')),'invalid graph command')
            op=cmd['op'];id=row['id']+':'+str(index)
            required, optional = {
                'open':({'context'},{'parent','timeout'}),
                'schedule':({'after','kind'},{'context','priority','payload'}),
                'dispatch':({'endpoint','operation_key','payload','receipt_kind'},
                            {'context','metadata','priorities','allow_expired','allow_closed','lease'}),
                'expire':({'context','ttl'},set()),'close':(set(),{'context'}),
                'emit':({'name'},{'value'}),'resolve':({'operation_key','status'},set()),
            }.get(op,(None,None))
            need(required is not None and required<=cmd.keys()<=required|optional|{'op'},
                 'unknown or malformed durable graph command: '+op)
            if op in ('open','schedule','dispatch'):
                need(phase==ACTIVE and root_phase==ACTIVE,'expired/closed activation cannot initiate work')
            if op=='open':self._open(root,cmd,now)
            elif op=='schedule':
                dest=cmd.get('context',ROOT)
                need(self._context(root,dest)['phase']==ACTIVE,'cannot schedule work for inactive context')
                self._enqueue(id,root,dest,now+millis(cmd['after']),priority(cmd.get('priority',10)),cmd['kind'],cmd.get('payload'),'local')
            elif op=='dispatch':self._dispatch_intent(root,id,cmd,now)
            elif op=='expire':self._expire(root,cmd['context'],cmd['ttl'],now,id)
            elif op=='close':self._close_context(root,cmd.get('context',ROOT),now)
            elif op=='emit':
                need(ident(cmd['name']),'invalid output name')
                self.db.execute('INSERT INTO outputs(root,time,name,value) VALUES(?,?,?,?)',(root,now,cmd['name'],encode(cmd.get('value'))))
            elif op=='resolve':self._resolve(root,cmd,event)
            else:raise DurableError('unknown durable graph command: '+op)
        if self._context(root,ROOT)['phase']==CLOSED:
            self.db.execute('UPDATE roots SET state=NULL,reconcile=? WHERE id=?',(encode(result.get('reconcile',result['state'])),root))
        else:self.db.execute('UPDATE roots SET state=?,reconcile=? WHERE id=?',(encode(result['state']),encode(result.get('reconcile')),root))
        return 'consumed',None

    def _process_one(self, row, now):
        with self._tx():
            self.db.execute("UPDATE metadata SET v=? WHERE k='now'",(str(max(self.now,now)),))
            status,note=self._event(row)
            self.db.execute('UPDATE inbox SET status=?,note=?,processed_at=? WHERE id=?',(status,note,self.now,row['id']))
            if row['source']=='receipt':
                self.db.execute('UPDATE receipts SET status=?,note=? WHERE id=?',(status,note,row['id'][len('receipt:'):]))
            # Real subprocess os._exit here must roll back partial state,
            # processed bit, outbox and outputs together.
            self._crash('before_event_commit')

    def _flush(self):
        """No remote call in the SQLite state transaction. Crash-safe retry ID."""
        pending=list(self.db.execute("SELECT * FROM intents WHERE status='pending' ORDER BY created,id"))
        for row in pending:
            ctx=decode(row['ctx']);current=self._context(row['root'],ctx)
            operation=self.db.execute('SELECT status FROM operations WHERE root=? AND op_key=?',(row['root'],row['op_key'])).fetchone()
            if (operation is None or operation['status']!='unknown' or current['phase']!=ACTIVE
                    or self._context(row['root'],ROOT)['phase']!=ACTIVE
                    or current['deadline'] is not None and self.now>=current['deadline']):
                with self._tx():
                    self.db.execute("UPDATE intents SET status='suppressed',local_live=0 WHERE id=?",(row['id'],))
                    self._request_lease_stop(row['root'],ctx,self.now)
                continue
            intent={'id':row['id'],'root':row['root'],'context':ctx,'endpoint':row['endpoint'],
                    'operation_key':row['op_key'],'payload':decode(row['payload']),'metadata':decode(row['meta']),
                    'time':self.now}
            lease=self.db.execute('SELECT policy FROM leases WHERE intent=?',(row['id'],)).fetchone()
            if lease is not None:intent['lease']=decode(lease['policy'])
            self.service.submit(intent)
            self._crash('after_external_submit')
            with self._tx():
                self.db.execute("UPDATE intents SET status='sent' WHERE id=? AND status='pending'",(row['id'],))
                self.db.execute("UPDATE leases SET status='active' WHERE intent=? AND status='pending'",(row['id'],))

    def _ingest(self,now):
        for envelope in self.service.pending(now):
            rid=envelope['delivery_id'];need(ident(rid),'invalid external delivery ID');raw=encode(envelope)
            with self._tx():
                prior=self.db.execute('SELECT envelope FROM receipts WHERE id=?',(rid,)).fetchone()
                if prior:
                    need(prior['envelope']==raw,'same delivery ID has different bytes')
                else:
                    intent=self.db.execute('SELECT * FROM intents WHERE id=?',(envelope['intent_id'],)).fetchone()
                    if intent is None:
                        self.db.execute('INSERT INTO receipts VALUES(?,?,?,?,?,?)',(rid,None,envelope['intent_id'],raw,'ignored','unknown external intent'))
                    else:
                        authorized=(envelope.get('endpoint')==intent['endpoint'] and envelope.get('operation_key')==intent['op_key']
                                    and encode(envelope.get('payload'))==intent['payload'])
                        received=dict(envelope,authorized=bool(authorized),metadata=decode(intent['meta']))
                        if not authorized:received.update(outcome='invalid_receipt',terminal=False,success=False)
                        need(ident(received['outcome']),'invalid external outcome')
                        self.db.execute('INSERT INTO receipts VALUES(?,?,?,?,?,?)',(rid,intent['root'],intent['id'],raw,'queued',None))
                        rank=decode(intent['priorities']).get(received['outcome'],20)
                        self._enqueue('receipt:'+rid,intent['root'],decode(intent['ctx']),millis(envelope['due']),rank,intent['kind'],received,'receipt')
                        self.db.execute("UPDATE intents SET status='received',local_live=0 WHERE id=?",(intent['id'],))
                        if self._context(intent['root'],decode(intent['ctx']))['phase']!=ACTIVE:
                            self._request_lease_stop(intent['root'],decode(intent['ctx']),now)
                self._crash('before_receipt_commit')
            self._crash('after_receipt_commit')
            self.service.acknowledge(rid)

    def _lease_due(self):
        return self.db.execute("""SELECT MIN(due) FROM (SELECT watch_due AS due FROM leases WHERE status='stopping'
                              UNION ALL SELECT ack_due FROM leases WHERE status='terminating')""").fetchone()[0]

    def _flush_leases(self,now):
        """Idempotent host stop/watch/ack outside the journal transaction.

        These are generic external resource commands, not the core Bind syntax.
        An isolated termination is successful only via the host's explicit
        stopped acknowledgment. Noncooperative unsupported resources remain
        quarantined/unknown, never presented as physically released.
        """
        rows=self.db.execute("""SELECT * FROM leases WHERE status='stop_pending'
            OR status='stopping' AND watch_due<=? OR status='terminating' AND ack_due<=?
            ORDER BY COALESCE(stop_requested,0),intent""",(now,now)).fetchall()
        for row in rows:
            policy=decode(row['policy']);current=row['status'];id=row['intent']
            if current=='stop_pending':response=self.service.stop_lease(id,now)
            elif current=='stopping':response=self.service.watch_lease(id,now,policy['watch_action'])
            else:response=self.service.lease_ack(id,now)
            need(type(response) is dict and response.get('status') in ('stopped','absent','pending','terminating','quarantined'),
                 'invalid external lease acknowledgment')
            status=response['status'];evidence=encode(response)
            self._crash('after_lease_action')
            with self._tx():
                if status in ('stopped','absent'):
                    self.db.execute("UPDATE leases SET status='released',released_at=?,evidence=? WHERE intent=?",(now,evidence,id))
                elif status=='quarantined':
                    self.db.execute("UPDATE leases SET status='quarantined',evidence=? WHERE intent=?",(evidence,id))
                elif status=='terminating':
                    due=max(now,millis(response['ack_due']))
                    terminated=millis(response.get('terminate_requested',now));need(terminated<=now,'invalid external termination time')
                    self.db.execute("UPDATE leases SET status='terminating',terminate_requested=COALESCE(terminate_requested,?),ack_due=?,evidence=? WHERE intent=?",
                        (terminated,due,evidence,id))
                elif current=='stop_pending':
                    self.db.execute("UPDATE leases SET status='stopping',watch_due=?,evidence=? WHERE intent=?",
                        (max(now,row['stop_requested']+policy['watchdog_ms']),evidence,id))
                else:
                    self.db.execute("UPDATE leases SET status='quarantined',evidence=? WHERE intent=?",(evidence,id))

    def run_until(self, until, *, max_events=100000):
        """Virtual clock; actual process persistence. No sleeping/backdated dispatch.

        Call `resume_at(t)` before running after a downtime interval to avoid
        treating elapsed local timers as if an external effect was sent then.
        Same-instant delivery and timer priority are graph-authored integers.
        """
        until=millis(until);need(until>=self.now,'clock cannot rewind')
        processed=0
        while True:
            # Recovery after actual downtime: ingress every already-available
            # receipt and drain overdue local lifecycle/events before initiating
            # any new effects. New retries remain outbox intents until the
            # catch-up barrier clears; terminal receipt evidence can suppress
            # them. This barrier itself is persisted across another crash.
            catchup=self.db.execute("SELECT v FROM metadata WHERE k='catchup'").fetchone()
            if catchup is not None:
                self._ingest(self.now);self._flush_leases(self.now)
                row=self.db.execute("SELECT * FROM inbox WHERE status='pending' AND due<=? ORDER BY due,priority,seq LIMIT 1",(self.now,)).fetchone()
                if row is not None:
                    need(processed<max_events,'durable event budget exhausted')
                    self._process_one(row,self.now);processed+=1;continue
                with self._tx():self.db.execute("DELETE FROM metadata WHERE k='catchup'")
            self._flush();self._flush_leases(self.now);self._ingest(self.now);self._flush_leases(self.now)
            local=self.db.execute("SELECT * FROM inbox WHERE status='pending' ORDER BY due,priority,seq LIMIT 1").fetchone()
            remote=self.service.next_due();lease_due=self._lease_due()
            due=min([x for x in (local['due'] if local else None,remote,lease_due) if x is not None],default=None)
            if due is None or due>until:break
            next_now=max(self.now,due)
            # Bring all same-time service receipts into the durable queue before
            # choosing by priority. On downtime all overdue events retain due order.
            self._ingest(next_now)
            row=self.db.execute("SELECT * FROM inbox WHERE status='pending' AND due<=? ORDER BY due,priority,seq LIMIT 1",(next_now,)).fetchone()
            if row is None:
                need(lease_due is not None and lease_due<=next_now,'external service did not provide advertised due receipt')
                with self._tx():self.db.execute("UPDATE metadata SET v=? WHERE k='now'",(str(next_now),))
                self._flush_leases(next_now)
            else:
                need(processed<max_events,'durable event budget exhausted')
                self._process_one(row,next_now);processed+=1
        with self._tx():self.db.execute("UPDATE metadata SET v=? WHERE k='now'",(str(until),))
        return processed

    def resume_at(self, when):
        when=millis(when);need(when>=self.now,'clock cannot rewind')
        with self._tx():
            self.db.execute("UPDATE metadata SET v=? WHERE k='now'",(str(when),))
            self.db.execute("INSERT INTO metadata(k,v) VALUES('catchup',?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",(str(when),))

    def events(self,root):
        return [{**dict(row),'ctx':decode(row['ctx']),'payload':decode(row['payload'])} for row in self.db.execute('SELECT * FROM inbox WHERE root=? ORDER BY due,priority,seq',(root,))]
    def outputs(self,root):
        return [dict(name=r['name'],value=decode(r['value']),time=r['time']) for r in self.db.execute('SELECT * FROM outputs WHERE root=? ORDER BY seq',(root,))]
    def intents(self,root):
        return [{**dict(r),'ctx':decode(r['ctx']),'payload':decode(r['payload']),'meta':decode(r['meta'])} for r in self.db.execute('SELECT * FROM intents WHERE root=? ORDER BY created,id',(root,))]
    def contexts(self,root):
        return [{**dict(r),'token':decode(r['token']),'parent':decode(r['parent'])} for r in self.db.execute('SELECT * FROM contexts WHERE root=? ORDER BY created,token',(root,))]
    def leases(self,root):
        return [{**dict(row),'ctx':decode(row['ctx']),'policy':decode(row['policy']),'evidence':decode(row['evidence'])} for row in self.db.execute('SELECT * FROM leases WHERE root=? ORDER BY intent',(root,))]
    def operations(self,root):
        return [{**dict(r),'payload':decode(r['payload'])} for r in self.db.execute('SELECT * FROM operations WHERE root=? ORDER BY op_key',(root,))]
    def receipts(self,root):
        return [{**dict(r),'envelope':decode(r['envelope'])} for r in self.db.execute('SELECT * FROM receipts WHERE root=? ORDER BY id',(root,))]
    def root(self,root):
        row=self._root(root);return {**dict(row),'state':decode(row['state']),'reconcile':decode(row['reconcile'])}
