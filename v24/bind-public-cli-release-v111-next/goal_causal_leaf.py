"""Read-only identity binding from the existing checked IR and real causal DAG.
No authority, runtime, payload-equality guess or independent evaluator."""
from collections import defaultdict
from experiments.object_view import need,sha
from schema5_trace_view import observe

def pk(e,kind=None,name=None):
    return (e.get('program_revision'),e.get('root_context'),e.get('context'),e.get('step'),kind or e.get('pause_kind'),e.get('name') if name is None else name)

class Bindings:
    def __init__(self,graph,ir,journal,actual_evidence,causal_graph,root):
        need(sha(ir)==graph['checked']['checked_ir_sha256'],'E_PIN','identity selector IR differs')
        self.ir=ir;self.t=actual_evidence.t;self.events=actual_evidence.events;self.prefix=actual_evidence.prefix
        self.actual=actual_evidence;self.root=root;self.rev=journal['lock']['revision'];self.graph=causal_graph
        self.journal=journal['journal_sha256']
        self.byseq={e['seq']:e for e in self.events};self.fby={f['id']:f for f in ir['functions']}
        self.sites={(f['id'],i['pc'],i['path']):i for f in ir['functions'] for i in f['code']}
        self.pause=defaultdict(list);self.byid=defaultdict(lambda:defaultdict(list));self.edges=defaultdict(list);self.edge_index=set();self.edges_from=defaultdict(list)
        for e in self.events:
            if e['kind']=='pause_request':self.pause[pk(e)].append(e)
            if type(e.get('event_id')) is int and e['event_id']>=0:self.byid[e['event_id']][e['kind']].append(e)
        for e in causal_graph['edges']:
            k=e.get('evidence',{}).get('event_id');self.edges[e['kind']].append(e)
            self.edge_index.add((e['kind'],e['from'],e['to'],k));self.edges_from[e['kind'],e['from'],k].append(e)
        # Task lifecycle is actual scheduler evidence. A group owner is not
        # necessarily the spawning context, and task roots differ from tree.
        regs=actual_evidence.registration;acts=actual_evidence.activation
        self.roots=set()
        r=regs.get(root)
        if r and r.get('tree_context')==root and r.get('parent_task') is None and root not in actual_evidence.ambiguous_contexts:
            for cid,reg in regs.items():
                if reg.get('tree_context')!=root or cid in actual_evidence.ambiguous_contexts or cid not in acts:continue
                seen=set();cur=cid
                while cur not in seen and cur in regs and regs[cur].get('tree_context')==root:
                    if cur==root:self.roots.add(cid);break
                    seen.add(cur);cur=regs[cur].get('parent_task')
        self.binding_scope_known=root in self.roots
        self.commit_rows=observe(ir,self.t)[0]['constraint_observations'] if ir['schema']==5 else []

    def unique(self,eid,kind):
        rows=self.byid[eid].get(kind,[])
        return rows[0] if len(rows)==1 else None
    def proof(self,kind,a,b,eid):
        x=self.actual.occurrence(a);y=self.actual.occurrence(b)
        return (kind,x,y,eid) in self.edge_index
    def actual_scope(self,e):
        return e.get('root_context') in self.roots and e.get('program_revision')==self.rev
    def checked_pause(self,p):
        i=self.sites.get((p['definition'],p['pc'],p['path']))
        need(i is not None and i['op']==p['pause_kind'] and i.get('text')==p['name'],'E_PIN','actual pause differs from checked operation')
        return i
    def bound(self,s):
        d=s['def_id'];kind=s['kind'];f=self.fby.get(d)
        if f is None:return None
        if kind in ('event_emit','event_receive'):
            op='emit'if kind=='event_emit'else 'wait'
            sites=[i for i in f['code']if i['op']==op and i.get('text')==s['event'] and (op!='wait'or f['locals'][i['a']]==s['target_local_id'])]
            # Explicit send stream, exactly one selected receiver binding.
            if not sites or op=='wait' and len(sites)!=1:return None
            return {'sites':{(d,i['pc'],i['path'])for i in sites},'checked_node':('op:'+d+':'+str(sites[0]['pc']) if op=='wait' else 'def:'+d)}
        c=[c for c in self.ir.get('constraints',[])if c['id']==s['constraint_id'] and c['revision']==s['constraint_revision'] and c['target']==d and c['boundary']=='commit' and c.get('atomic')==s['atomic']]
        r=[r for r in self.ir.get('atomic_regions',[])if r['target']==d and r['id']==s['atomic']]
        if len(c)!=1 or len(r)!=1:return None
        return {'relation':c[0],'region':r[0],'checked_node':'atomic_region:'+sha([d,s['atomic']])}
    def extract(self,s):
        """Returns actual event/value/identity metadata, loss flag, checked node."""
        b=self.bound(s)
        if not b or not self.binding_scope_known:return [],True,None
        rows=[];lost=False;k=s['kind']
        if k in ('event_emit','event_receive'):
            event_kind='event_emitted'if k=='event_emit'else 'event_resume_outcome'
            for e in self.events:
                if e['kind']!=event_kind or not self.actual_scope(e) or e.get('event')!=s['event']:continue
                eid=e.get('event_id')
                if type(eid)is not int or eid<0:lost=True;continue
                if k=='event_emit':
                    ps=self.pause.get(pk(e,'emit',e['event']),[]);q=self.unique(eid,'scheduled_event_enqueued')
                    if len(ps)!=1:lost=True;continue
                    p=ps[0];self.checked_pause(p)
                    if (p['definition'],p['pc'],p['path'])not in b['sites']:continue
                    if not q or not self.proof('event_enqueue_receipt',q,e,eid):lost=True;continue
                    value='queued'
                else:
                    request=self.unique(eid,'event_resume_requested')
                    if not request:lost=True;continue
                    if request.get('delivery')!='message':continue # timeout is not receipt
                    ps=self.pause.get(pk(request,'wait',request['event']),[])
                    if len(ps)!=1:lost=True;continue
                    p=ps[0];self.checked_pause(p)
                    if (p['definition'],p['pc'],p['path'])not in b['sites']:continue
                    if not self.proof('event_resume_outcome',request,e,eid):lost=True;continue
                    response_edges=self.edges_from['event_resume',self.actual.occurrence(request),eid]
                    if len(response_edges)!=1:lost=True;continue
                    response=self.byseq.get(int(response_edges[0]['to'].rsplit(':',1)[1]))
                    if not response or not self.proof('response_outcome',response,e,eid):lost=True;continue
                    value=e['status']
                if e['seq']>self.prefix:lost=True;continue
                meta={'checked_anchor':{k:p[k]for k in ('definition','pc','path')},'identity_kind':'event','event_id':eid,'actual_event_kind':e['kind'],'pause_request_seq':p['seq'],'journal_sha256':self.journal}
                rows.append((e,value,meta))
        else:
            for g in self.commit_rows:
                if any(g.get(x)!=s[y]for x,y in (('target','def_id'),('atomic','atomic'),('constraint_id','constraint_id'),('constraint_revision','constraint_revision'))) or g.get('boundary')!='commit':continue
                if g['root_context']not in self.roots:continue
                if g['actual_status']!='observed_checked_relation':lost=True;continue
                if k=='commit_verdict':
                    e=self.byseq.get(g['seq']);value=g['verdict']
                    # A verdict is still provisional; do not attach publication
                    # by interpreting a true predicate as committed.
                    loc={'definition':g['predicate'],'pc':g['pc'],'path':g['path']}
                else:
                    status=g['publication_status']
                    if status.startswith('unknown'):lost=True;continue
                    if status!='observed_committed':continue
                    e=self.byseq.get(g['resolution_seq']);value='committed'
                    loc={'definition':g['target'],'pc':g['disposition_pc'],'path':g['disposition_path']}
                    need(e is not None and e['kind']=='atomic_commit','E_PIN','publication observation must be actual scheduler commit')
                if not e or e['seq']>self.prefix:lost=True;continue
                meta={'checked_anchor':loc,'identity_kind':'attempt','attempt_key':[self.rev,g['root_context'],g['target_context'],g['atomic_begin_step'],g['attempt']],
                      'atomic':g['atomic'],'constraint_id':g['constraint_id'],'constraint_revision':g['constraint_revision'],
                      'publication_status':g['publication_status'],'actual_event_kind':e['kind'],'journal_sha256':self.journal}
                rows.append((e,value,meta))
        rows.sort(key=lambda r:r[0]['seq'])
        # A projection hole could hide an earlier ordinal in this selected
        # stream. Do not shift a later known event onto an earlier approved
        # occurrence. Other channels with exact retained identity remain usable.
        if lost:rows=[]
        return rows,lost,b['checked_node']
