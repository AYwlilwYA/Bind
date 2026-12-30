"""Independent verifier of actual scalar call-flow trace v2, not old v1.

Replay checked instruction *descriptors* on actual dispatched PCs and exact
synchronous context lifecycle. Track occurrence tokens through stack/local
transfers and evaluated scalar operands; never evaluate source or match values
to guess a producer. Data dependency is not message/payload identity or
counterfactual mathematical influence. Old trace/causal profile untouched.
"""
from __future__ import annotations
import hashlib,json
from collections import defaultdict,deque
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def need(x,msg):
    if not x:raise ValueError(msg)
SCHEMA='bind.actual-call-flow-trace-v2'
JOURNAL='bind.call-flow-reexecution-v2'
OP={'const':0,'load':1,'bind':2,'unbind':3,'prim':6,'call':7,'jump':10,'jump_false':11,'end':12,'dup':13,'pop':14}
PRIMS={'add','sub','mul','div','mod','eq','ne','lt','le','gt','ge','and','or','not','select','concat','len','slice'}
DATA_EDGES={'actual_return_to_call_result','call_input_dependency','return_operand_dependency','branch_operand_dependency'}
MAX_EVENTS=16384
def scalar(x):
    need(isinstance(x,dict)and set(x)=={'kind','value'},'actual scalar value outline omitted/malformed')
    k,v=x['kind'],x['value']
    need(k in ('i64','bool','text','unit')and type(v)=={'i64':int,'bool':bool,'text':str,'unit':type(None)}[k],'actual scalar outline kind differs')
    return v
def origin_union(values):
    known=set();complete=True
    for ids,c in values:known.update(ids);complete=complete and c
    if len(known)>128:return (frozenset(),False)
    return (frozenset(known),complete)
EMPTY=(frozenset(),True)
UNKNOWN=(frozenset(),False)
def journal(lock,entry,case_id,args,actual,exit_code,trace_limit,budget=100000):
    body={'schema':JOURNAL,'scope':'actual_interpreted_call_flow_checked_scalar_profile','lock':lock,'entry':entry,'case':case_id,'args_sha256':sha(args),'input':{'args':args,'scheduler':False,'trace_limit':trace_limit,'budget':budget},'result':{'status':'actual_execution','trace_available':True,'exit':exit_code,'actual':actual}}
    body['result_sha256']=sha(body['result']);body['journal_sha256']=sha(body)
    return body
class Evidence:
    def __init__(self,journal,ir,core_sha):
        need(journal.get('schema')==JOURNAL,'explicit call-flow journal v2 required')
        x=dict(journal);self.run=x.pop('journal_sha256');need(self.run==sha(x)and x['result_sha256']==sha(x['result']),'journal checksum mismatch')
        self.lock=journal['lock'];self.actual=journal['result']['actual'];self.t=self.actual.get('trace',{})
        t=self.t;a=self.actual
        need(self.lock['core_sha256']==core_sha,'wrong exact actual core pin')
        need(t.get('schema')==SCHEMA and t.get('scope')=='interpreted_actual_dispatch'and a.get('mode')=='interpreted'and not journal['input']['scheduler'],'only explicit actual synchronous interpreted call-flow trace admitted')
        key='checked_ir_sha256'if self.lock['kind']=='checked-ir'else'source_sha256'
        need(a[key]==self.lock['expected_canonical_sha256']and a['input_raw_sha256']==self.lock['raw_program_sha256']and a['revision']==self.lock['revision']and t['program'][key]==self.lock['expected_canonical_sha256']and t['program_revision']==self.lock['revision']and t['program']['entry']==journal['entry']and a['checked_ir_sha256']==sha(ir),'actual journal/checked IR identity differs')
        need(ir['schema']==1,'only exact ordinary checked schema1 transport')
        self.events=t['events'];need(isinstance(self.events,list)and len(self.events)<=MAX_EVENTS,'trace event bound')
        seq=[e['seq']for e in self.events];need(seq==sorted(set(seq))and all(type(i)is int and i>0 for i in seq),'invalid occurrence sequence')
        need(t['total_events']>=len(seq)and (not seq or seq[-1]<=t['total_events'])and t['omitted_events']==t['total_events']-len(seq)and t['event_stream_complete']==(t['omitted_events']==0),'trace omission receipt differs')
        self.prefix=0
        for i in seq:
            if i!=self.prefix+1:break
            self.prefix=i
        self.edges=[];self.edge_keys=set();self.unknown=[]
        self.frames=[];self.used=set();self.pending=None;self.after_return=None;self.branch=None;self.dispatched=0
        self.functions={f['id']:f for f in ir['functions']};self.idx={f['index']:f for f in ir['functions']}
        need(len(self.functions)==len(self.idx)==len(ir['functions']),'duplicate checked definition identity')
        types={'i64','bool','text','unit'}
        for f in ir['functions']:
            need(f['effect_mask']==0 and f['requires_atomic']is False and f['may_pause']is False and not f['type_params']and f['returns']in types and f['exits']==['value']and all(p['type']in types for p in f['ports']),'checked profile is not exact ordinary monomorphic scalar')
            need(all(i['op']in OP and (i['op']!='prim'or i.get('primitive')in PRIMS and 'literal'not in i)for i in f['code']),'checked operation outside scalar call-flow profile')
        self.complete=t['event_stream_complete']and not t.get('projection_failures',0)and a.get('ok')and a.get('status')=='returned'
        if not self.complete:
            self.unknown.append({'reason':'incomplete trace or non-normal execution: no call/data proof inferred'})
            return
        need(self.prefix==t['total_events'],'complete trace not contiguous')
        for e in self.events:
            need(e['program_revision']==self.lock['revision'],'event revision differs')
            self.event(e,journal)
        need(not self.frames and self.pending is None and self.after_return is None and self.branch is None,'complete trace leaves pending activation/instruction')
        need(self.dispatched==a['steps'],'actual dispatch count differs from logical steps')
    def occurrence(self,e):return 'run:'+self.run+':'+str(e['seq'])
    def edge(self,fr,to,kind,**why):
        f=fr if isinstance(fr,int)else fr['seq'];z=to if isinstance(to,int)else to['seq']
        need(f<z,'causal relation must follow verified actual dispatch')
        k=(f,z,kind,canon(why))
        if k in self.edge_keys:return
        self.edge_keys.add(k);self.edges.append({'from':'run:'+self.run+':'+str(f),'to':'run:'+self.run+':'+str(z),'kind':kind,'evidence':why})
    def data(self,orig,event,kind,**why):
        ids,complete=orig
        for i in sorted(ids):self.edge(i,event,kind,origin_token=i,complete_lineage=complete,**why)
    def top(self,e):
        need(self.frames,'event without actual activation');f=self.frames[-1]
        need(e['context']==f['ctx']and e['definition']==f['fn']['id']and e['root_context']==self.root,'wrong current activation identity')
        return f
    def local(self,f,e):
        if f.get('last') is not None:self.edge(f['last'],e,'verified_activation_progress',context=f['ctx'])
        f['last']=e['seq']
    @staticmethod
    def pop(f,n):
        need(type(n)is int and n>=0 and n<=len(f['stack']),'checked stack underflow in observed trace')
        if not n:return []
        a=f['stack'][-n:];del f['stack'][-n:];return a
    def event(self,e,journal):
        k=e['kind']
        if self.pending is not None:need(k=='activation','actual checked call did not enter expected child')
        if self.after_return is not None:need(k=='call_flow_result','actual callee return missing caller receipt')
        if self.branch is not None:need(k=='branch','actual branch result missing')
        if k=='activation':
            ctx=e['context'];fn=self.functions.get(e['definition'])
            need(fn is not None and type(ctx)is int and ctx>0 and ctx not in self.used and e['pc']is None and e['path']=='$','invalid fresh activation identity')
            self.used.add(ctx)
            need(e.get('inputs_complete')is True and e['input_port_count']==len(fn['ports'])and set(e['inputs'])=={p['id']for p in fn['ports']},'actual activation input outline omitted')
            vals={k:scalar(v)for k,v in e['inputs'].items()}
            need(all(e['inputs'][p['id']]['kind']==p['type']for p in fn['ports']),'actual activation scalar type differs from checked port')
            if not self.frames:
                need(e['step']==0 and not hasattr(self,'root')and e['parent_context']is None and e['origin']=='root'and e['definition']==journal['entry']and canon(vals)==canon(journal['input']['args']),'wrong actual root activation/input')
                self.root=ctx;orig={p['id']:EMPTY for p in fn['ports']}
            else:
                pending=self.pending;parent=self.frames[-1]
                need(pending is not None and pending['target']==fn['id']and e['parent_context']==parent['ctx']and e['origin']=='call_or_invoke'and e['callsite']==pending['site']and e['step']==pending['event']['step'],'actual child/callsite/stable-port identity differs')
                orig=pending['origins'];need(set(orig)==set(vals),'actual child port identities differ')
                self.edge(pending['event'],e,'actual_call_dispatch',parent_context=parent['ctx'],child_context=ctx,callsite=pending['site'])
                for port,o in orig.items():self.data(o,e,'call_input_dependency',port_id=port,dispatch_seq=pending['event']['seq'],callsite=pending['site'])
                self.pending=None
            need(e['root_context']==self.root,'wrong root context')
            self.frames.append({'ctx':ctx,'fn':fn,'pc':0,'stack':[],'locals':{p['slot']:orig[p['id']]for p in fn['ports']},'last':e['seq'],'ending':None,'callsite':e.get('callsite')})
            return
        if k=='call_flow_instruction':
            f=self.top(e);need(f['ending'] is None,'instruction after normal End')
            pc=f['pc'];fn=f['fn'];need(type(pc)is int and 0<=pc<len(fn['code']),'checked instruction outside definition')
            i=fn['code'][pc];op=i['op']
            need(op in OP and e['pc']==pc==i['pc']and e['path']==i['path']and e['opcode']==OP[op]and e['stack_before']==len(f['stack']),'actual dispatch does not match checked IR PC/opcode/stack')
            self.dispatched+=1;need(e['step']==self.dispatched,'actual logical step sequence mismatch')
            self.local(f,e);f['pc']=pc+1
            if op=='const':f['stack'].append(EMPTY)
            elif op=='load':need(i['a']in f['locals'],'load unbound shadow local');f['stack'].append(f['locals'][i['a']])
            elif op=='bind':f['locals'][i['a']]=self.pop(f,1)[0]
            elif op=='unbind':f['locals'].pop(i['a'],None)
            elif op=='dup':
                need(f['stack'],'dup shadow underflow');f['stack'].append(f['stack'][-1])
            elif op=='pop':self.pop(f,1)
            elif op=='prim':
                name=i.get('primitive');need(name in PRIMS,'unsupported checked scalar primitive')
                v=self.pop(f,i['b'])
                # Never claim branch-selected payload ancestry if no actual
                # selector provenance retained. Other eager operands are
                # actually consumed; their known origins may still prove
                # positive dependency even if a sibling is unknown.
                f['stack'].append(UNKNOWN if name=='select'else origin_union(v))
            elif op=='jump':f['pc']=i['a']
            elif op=='jump_false':self.branch={'frame':f,'i':i,'event':e,'origin':self.pop(f,1)[0]}
            elif op=='call':
                target=self.idx.get(i['a']);need(target is not None and len(i['edges'])==i['b']and len(set(i['edges']))==len(i['edges'])==len(target['ports']),'exact checked call edge table differs')
                values=self.pop(f,i['b'])
                origins={target['ports'][j]['id']:v for j,v in zip(i['edges'],values)}
                self.pending={'target':target['id'],'origins':origins,'event':e,'site':{'definition':fn['id'],'kind':'call','path':i['path'],'pc':pc}}
            elif op=='end':f['ending']={'i':i,'event':e,'origin':self.pop(f,1)[0]};need(not f['stack'],'normal End left unexpected stack values')
            return
        if k=='branch':
            f=self.top(e);p=self.branch;need(p and p['frame']is f,'unbound actual branch')
            i=p['i'];need(e['pc']==i['pc']and e['path']==i['path']and type(e['condition'])is bool and e['step']==p['event']['step'],'actual branch site differs')
            dest=i['pc']+1 if e['condition']else i['a'];need(e['successor_pc']==dest,'checked actual branch successor differs')
            self.local(f,e);self.data(p['origin'],e,'branch_operand_dependency',pc=i['pc']);f['pc']=dest;self.branch=None;return
        if k=='return':
            f=self.top(e);p=f['ending'];need(p is not None,'actual return without checked End')
            i=p['i'];need(e['pc']==i['pc']and e['path']==i['path']and e['step']==p['event']['step']and e['exit']==f['fn']['exits'][i['a']],'actual return site/value exit differs')
            scalar(e['value']);self.local(f,e);self.data(p['origin'],e,'return_operand_dependency',pc=i['pc'])
            self.frames.pop()
            if not self.frames:need(e['parent_context']is None and canon(scalar(e['value']))==canon(self.actual['value']),'root actual return differs')
            else:
                need(e['parent_context']==self.frames[-1]['ctx'],'actual return parent differs')
                self.after_return={'child':f,'event':e,'site':f['callsite']}
            return
        if k=='call_flow_result':
            f=self.top(e);r=self.after_return;need(r is not None,'unsolicited actual call result')
            site=r['site'];child=r['child'];v=r['event']
            need(site is not None and e['child_context']==child['ctx']and e['child_definition']==child['fn']['id']and e['pc']==site['pc']and e['path']==site['path']and e['exit']==v['exit']and e['step']==v['step']and e['stack_after']==len(f['stack'])+1,'actual call result identity/site/stack differs')
            # Value equality is consistency check ONLY after exact context and
            # executed callsite identity match, never producer selection.
            need(canon(scalar(e['value']))==canon(scalar(v['value'])),'actual returned/published scalar differs')
            self.local(f,e);self.edge(v,e,'actual_return_to_call_result',child_context=child['ctx'],parent_context=f['ctx'],callsite=site)
            f['stack'].append((frozenset({e['seq']}),True));self.after_return=None;return
        raise ValueError('unadmitted trace event '+str(k))
    def report(self):
        fields=('kind','seq','definition','pc','path','context','root_context','program_revision','step','child_context','child_definition')
        return {'schema':'bind.actual-call-causal-evidence-v2','scope':'actual verified synchronous dispatch plus scalar evaluation dependencies, not message identity','run_id':self.run,'source_lock':self.lock,'trace_event_stream_complete':self.t['event_stream_complete'],'trace_total_events':self.t['total_events'],'omitted_events':self.t['omitted_events'],'observed_contiguous_prefix':self.prefix,'occurrences':[{'id':self.occurrence(e),**{k:e[k]for k in fields if k in e}}for e in self.events],'edges':self.edges,'unknown_links':self.unknown,'status':'verified_complete'if self.complete else'unknown','provenance':'exact independently checked IR descriptors and actual v2 VM instruction/call-result receipts; no value-name/time matching'}
def reach_data(graph,from_seq,to_seq):
    """Only actual return/result and verified scalar operand/port consumption.
    No generic execution order edges; equal values are never identity."""
    ident=lambda n:'run:'+graph['run_id']+':'+str(n)
    a,b=ident(from_seq),ident(to_seq);adj=defaultdict(list)
    for e in graph['edges']:
        if e['kind']in DATA_EDGES:adj[e['from']].append(e)
    if graph['status']!='verified_complete':return {'status':'unknown','reason':'incomplete actual proof'}
    todo=deque([a]);parents={a:None}
    while todo:
        n=todo.popleft()
        if n==b and n!=a:
            out=[]
            while parents[n]is not None:e=parents[n];out.append(e);n=e['from']
            return {'status':'observed_data_dependency','witness':list(reversed(out))}
        for e in adj[n]:
            if e['to']not in parents:parents[e['to']]=e;todo.append(e['to'])
    return {'status':'unknown','reason':'no verified scalar consumption path; not proof of independence or identity'}
