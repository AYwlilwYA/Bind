"""Independent *simulated* external service: durable requests, balances, receipts.

It imports no graph, interpreter, runtime or business oracle. A caller's
operation key is independent of its transport request ID. Positive effects
commit in SQLite independently of whether a receipt is delivered; repeated
attempts may therefore debit twice if operation-key dedup is disabled. All
amounts are fictitious integer minor units, no real network or payment API.
"""
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import json
import sqlite3
import subprocess
import sys


def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def dec(x):return json.loads(x)
def key_hash(x):return hashlib.sha256(enc(x).encode()).hexdigest()


class PaymentService:
    def __init__(self,path,*,dedup=True):
        self._children={}  # Only handles spawned by this adapter instance can be signalled.
        self.db=sqlite3.connect(path,isolation_level=None,timeout=30)
        self.db.row_factory=sqlite3.Row
        self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA synchronous=FULL')
        self.db.executescript('''
          CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS plans(key TEXT PRIMARY KEY,entries TEXT NOT NULL,override TEXT NOT NULL,stuck TEXT NOT NULL,isolated TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS requests(id TEXT PRIMARY KEY,key TEXT NOT NULL,payload TEXT NOT NULL,
             endpoint TEXT NOT NULL,first_time INTEGER NOT NULL,ordinal INTEGER NOT NULL,outcome TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS effects(seq INTEGER PRIMARY KEY AUTOINCREMENT,key TEXT NOT NULL,payload TEXT NOT NULL,amount INTEGER NOT NULL,request TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS deliveries(id TEXT PRIMARY KEY,receipt TEXT NOT NULL,due INTEGER NOT NULL,acked INTEGER NOT NULL DEFAULT 0);
          CREATE TABLE IF NOT EXISTS cache(key TEXT PRIMARY KEY,payload TEXT NOT NULL,receipt_id TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS leases(request TEXT PRIMARY KEY,stuck INTEGER NOT NULL,isolated INTEGER NOT NULL,
            status TEXT NOT NULL,pid INTEGER,stop_requested INTEGER,terminate_requested INTEGER,ack_due INTEGER,
            exit_code INTEGER,ack_time INTEGER);
        ''')
        with self._tx():
            self.db.execute('INSERT OR IGNORE INTO settings VALUES(?,?)',('dedup',str(bool(dedup))))
            self.db.execute('INSERT OR IGNORE INTO settings VALUES(?,?)',('opening','1000000'))
            if self.db.execute("SELECT value FROM settings WHERE key='dedup'").fetchone()[0]!=str(bool(dedup)):
                raise ValueError('provider dedup configuration cannot change on restart')
        self.dedup=bool(dedup)
    def close(self):
        # Cleanup only subprocesses actually owned by this adapter. Never kill a
        # persisted PID from a previous process (it may already be reused).
        for child in self._children.values():
            if child.poll() is None:
                child.terminate()
                try:child.wait(timeout=2)
                except subprocess.TimeoutExpired:child.kill();child.wait(timeout=2)
            if child.stdin:child.stdin.close()
        self._children.clear();self.db.close()
    def __enter__(self):return self
    def __exit__(self,*_):self.close()
    @contextmanager
    def _tx(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:yield;self.db.execute('COMMIT')
        except BaseException:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise
    def plan(self,key,entries,*,override_receipt=None,stuck=(),isolated=()):
        allowed={'paid','declined','failed','network','pending409'}
        assert isinstance(key,str) and key and entries
        assert all(isinstance(p,(tuple,list)) and len(p)==2 and (p[0] is None or type(p[0]) is int and p[0]>=0) and p[1] in allowed for p in entries)
        with self._tx():
            need_indices=set(stuck)|set(isolated)
            assert all(type(i) is int and 0<=i<len(entries) for i in need_indices) and set(isolated)<=set(stuck)
            self.db.execute('INSERT INTO plans VALUES(?,?,?,?,?)',(key,enc(list(entries)),enc(override_receipt or {}),enc(list(stuck)),enc(list(isolated))))
    def submit(self,intent):
        id,key,payload,endpoint,t=intent['id'],intent['operation_key'],intent['payload'],intent['endpoint'],intent['time']
        assert endpoint=='simulated_charge' and type(payload) is dict and set(payload)=={'amount','currency'} and type(payload['amount']) is int and payload['amount']>0
        with self._tx():
            previous=self.db.execute('SELECT * FROM requests WHERE id=?',(id,)).fetchone()
            if previous is not None:
                # Transport replay of the SAME request is distinct from a new
                # attempt with the same business key. Even negative-control
                # mode retains this exact-request journal identity.
                assert (previous['key'],previous['payload'],previous['endpoint'])==(key,enc(payload),endpoint)
                return
            plan=self.db.execute('SELECT entries,override,stuck,isolated FROM plans WHERE key=?',(key,)).fetchone()
            if plan is None:raise ValueError('missing independent service scenario')
            ordinal=self.db.execute('SELECT COUNT(*) FROM requests WHERE key=?',(key,)).fetchone()[0]
            entries=dec(plan['entries']);delay,outcome=entries[ordinal] if ordinal<len(entries) else (None,'network')
            result={'source':'charge','detail':outcome};receipt_id=None
            if outcome=='paid':
                old=self.db.execute('SELECT payload,receipt_id FROM cache WHERE key=?',(key,)).fetchone() if self.dedup else None
                if old is not None and old['payload']!=enc(payload):
                    outcome='failed';result={'source':'charge','detail':'operation key payload mismatch'}
                else:
                    if old is None:
                        if self.balance < payload['amount']:raise ValueError('simulated provider balance exhausted')
                        cursor=self.db.execute('INSERT INTO effects(key,payload,amount,request) VALUES(?,?,?,?)',(key,enc(payload),payload['amount'],id))
                        receipt_id=str(cursor.lastrowid)
                        if self.dedup:self.db.execute('INSERT INTO cache VALUES(?,?,?)',(key,enc(payload),receipt_id))
                    else:receipt_id=old['receipt_id']
                    result={'receipt':int(receipt_id),'key':key,'params':deepcopy(payload)}
                    result.update(dec(plan['override']))
            self.db.execute('INSERT INTO requests VALUES(?,?,?,?,?,?,?)',(id,key,enc(payload),endpoint,t,ordinal,outcome))
            if 'lease' in intent:
                stuck=ordinal in dec(plan['stuck']);isolated=ordinal in dec(plan['isolated']);pid=None
                if isolated:
                    # Real independent child blocked on its own pipe. A parent
                    # process crash closes the pipe, so it cannot leak forever.
                    child=subprocess.Popen([sys.executable,'-c','import sys; sys.stdin.buffer.read()'],
                                           stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    self._children[id]=child;pid=child.pid
                self.db.execute('INSERT INTO leases(request,stuck,isolated,status,pid) VALUES(?,?,?,?,?)',(id,int(stuck),int(isolated),'active',pid))
            if delay is not None:
                delivery='delivery:'+key_hash([id,delay,outcome])
                known_effect=self.db.execute('SELECT 1 FROM effects WHERE key=? LIMIT 1',(key,)).fetchone() is not None
                terminal=outcome=='paid' or outcome=='declined' and not known_effect
                envelope={'delivery_id':delivery,'intent_id':id,'endpoint':endpoint,
                    'operation_key':result.get('key',key),'payload':result.get('params',payload),
                    'receipt_id':receipt_id,'outcome':outcome,'terminal':terminal,
                    'success':outcome=='paid','result':result,'due':t+delay}
                self.db.execute('INSERT INTO deliveries VALUES(?,?,?,0)',(delivery,enc(envelope),t+delay))
    def _lease(self,id):return self.db.execute('SELECT * FROM leases WHERE request=?',(id,)).fetchone()
    def _lease_response(self,row):
        if row is None:return {'status':'absent','proof':'no lease for exact request identity'}
        if row['status']=='stopped':return {'status':'stopped','isolated':bool(row['isolated']),
            'exit_code':row['exit_code'],'ack_time':row['ack_time'],'pid':row['pid'],
            'proof':'observed child exit' if row['isolated'] else 'cooperative simulated handle ack'}
        if row['status']=='terminating':return {'status':'terminating','ack_due':row['ack_due'],'terminate_requested':row['terminate_requested'],'exit_code':row['exit_code'],'pid':row['pid']}
        if row['status']=='quarantined':return {'status':'quarantined','proof':'no confirmed stop; unsafe to force terminate'}
        return {'status':'pending','isolated':bool(row['isolated'])}

    def stop_lease(self,id,now):
        with self._tx():
            row=self._lease(id)
            if row is None or row['status'] in ('stopped','terminating','quarantined'):return self._lease_response(row)
            if row['stuck']:
                self.db.execute("UPDATE leases SET status='stopping',stop_requested=COALESCE(stop_requested,?) WHERE request=?",(now,id))
            else:
                self.db.execute("UPDATE leases SET status='stopped',stop_requested=COALESCE(stop_requested,?),ack_time=? WHERE request=?",(now,now,id))
            return self._lease_response(self._lease(id))

    def watch_lease(self,id,now,action):
        with self._tx():
            row=self._lease(id)
            if row is None or row['status'] in ('stopped','terminating','quarantined'):return self._lease_response(row)
            child=self._children.get(id)
            if not row['isolated'] or action!='terminate_if_isolated' or child is None:
                # No safe local handle (e.g. provider process restarted). A
                # PID alone is never permission/identity to kill a process.
                self.db.execute("UPDATE leases SET status='quarantined' WHERE request=?",(id,))
                return self._lease_response(self._lease(id))
            if child.poll() is None:child.terminate()
            try:code=child.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.db.execute("UPDATE leases SET status='quarantined' WHERE request=?",(id,))
                return self._lease_response(self._lease(id))
            if child.stdin:child.stdin.close()
            # Actual wait() observed child exit. ACK delivery is intentionally
            # one virtual ms later, matching the old isolated-watch model.
            self.db.execute("UPDATE leases SET status='terminating',terminate_requested=?,ack_due=?,exit_code=? WHERE request=?",(now,now+1,code,id))
            return self._lease_response(self._lease(id))

    def lease_ack(self,id,now):
        with self._tx():
            row=self._lease(id)
            if row is not None and row['status']=='terminating' and row['ack_due']<=now and row['exit_code'] is not None:
                self.db.execute("UPDATE leases SET status='stopped',ack_time=? WHERE request=?",(now,id))
            return self._lease_response(self._lease(id))

    def leases(self):return [dict(r) for r in self.db.execute('SELECT * FROM leases ORDER BY request')]

    def next_due(self):return self.db.execute('SELECT MIN(due) FROM deliveries WHERE acked=0').fetchone()[0]
    def pending(self,now):return [dec(r[0]) for r in self.db.execute('SELECT receipt FROM deliveries WHERE acked=0 AND due<=? ORDER BY due,id',(now,))]
    def acknowledge(self,id):
        with self._tx():self.db.execute('UPDATE deliveries SET acked=1 WHERE id=?',(id,))
    def replay_delivery(self,id):
        """Simulate duplicate network delivery with the SAME identity/bytes."""
        with self._tx():
            cursor=self.db.execute('UPDATE deliveries SET acked=0 WHERE id=?',(id,));assert cursor.rowcount==1
    @property
    def balance(self):return int(self.db.execute("SELECT value FROM settings WHERE key='opening'").fetchone()[0])-self.db.execute('SELECT COALESCE(SUM(amount),0) FROM effects').fetchone()[0]
    def debits(self):return [{'key':r['key'],'amount':r['amount'],'receipt':r['seq'],'request':r['request']} for r in self.db.execute('SELECT * FROM effects ORDER BY seq')]
    def requests(self):return [{**dict(r),'payload':dec(r['payload'])} for r in self.db.execute('SELECT * FROM requests ORDER BY first_time,id')]
    def receipts(self):return [{**dict(r),'receipt':dec(r['receipt'])} for r in self.db.execute('SELECT * FROM deliveries ORDER BY due,id')]
