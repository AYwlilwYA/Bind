"""Independent checked-schema5 typed-exit trace verifier.
No equality-based producer selection, no claim of aggregate field identity
when the existing bounded trace omits it. Only actual immutable selected
payload consumption is transported through the explicit new profile.
"""
from collections import defaultdict,deque
import hashlib,json
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(v):return hashlib.sha256(canon(v)).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
CORE='bd55652bfda112fa6af027f064d047120369eb485de5575cdb690ae46e43cd34'
CORE_VARIANT='993ae5dbf5b29b02e45b89eecdaad2ffcd17ade46d5be130f45d4ada5d316811'
SCHEMA='bind.actual-typed-match-flow-trace-v1'
JOURNAL='bind.typed-match-flow-journal-v1'
OP={'const':0,'load':1,'bind':2,'unbind':3,'list':4,'record':5,'prim':6,'call':7,'jump':10,'jump_false':11,'end':12,'dup':13,'pop':14,'variant':29,'match':30}
PRIMS={'add','sub','mul','div','mod','eq','ne','lt','le','gt','ge','and','or','not','select','len','get','append','remove','concat','has','put','drop_key','keys','slice'}
DATA={'typed_return_publication','typed_result_matched','matched_payload_load','payload_field_get','payload_operand_consumption','payload_port_consumption'}
def type_ok(t,d=0,payload=False):
    if d>6:return False
    if isinstance(t,str):return t in ('i64','bool','text','unit')
    if not isinstance(t,dict)or len(t)!=1:return False
    k,v=next(iter(t.items()))
    if k in ('list','map')and not payload:return type_ok(v,d+1)
    return (k=='record'or k=='sum'and not payload)and isinstance(v,dict)and len(v)<=16 and all(type_ok(x,d+1,payload)for x in v.values())
def value(outline,t):
    """Complete scalar/record typed payload only."""
    need(isinstance(outline,dict),'bad payload outline')
    if isinstance(t,str):
        need(set(outline)=={'kind','value'}and outline['kind']==t and type(outline['value'])is {'i64':int,'text':str,'bool':bool,'unit':type(None)}[t],'wrong selected scalar payload type')
        if t=='i64':need(-(1<<63)<=outline['value']<1<<63,'i64 payload range')
        return outline['value']
    need(set(t)=={'record'}and set(outline)=={'kind','complete','field_count','fields'}and outline['kind']=='record'and outline['complete']is True and outline['field_count']==len(t['record'])and set(outline['fields'])==set(t['record']),'wrong/incomplete selected record payload')
    return {k:value(outline['fields'][k],v)for k,v in t['record'].items()}
def complete_outline(o):
    return isinstance(o,dict)and not o.get('omitted',False)and (o.get('complete')is True if o.get('kind')=='record'else 'value'in o)
def typed(f):return len(f['exits'])>1 and isinstance(f['returns'],dict)and set(f['returns'])=={'sum'} and list(sorted(f['returns']['sum']))==f['exits']
def jmake(lock,entry,args,actual,trace_limit):
    x={'schema':JOURNAL,'lock':lock,'entry':entry,'args':args,'args_sha256':sha(args),'trace_limit':trace_limit,'actual':actual}
    x['actual_sha256']=sha(actual);x['journal_sha256']=sha(x);return x
class Evidence:
    def __init__(self,j,ir):
        need(j['schema']==JOURNAL,'explicit typed-match journal required')
        z=dict(j);self.run=z.pop('journal_sha256');need(self.run==sha(z)and j['args_sha256']==sha(j['args'])and j['actual_sha256']==sha(j['actual']),'journal checksum mismatch')
        self.lock=j['lock'];a=j['actual'];self.actual=a;t=a['trace'];self.t=t;self.events=t['events']
        need(self.lock['core_sha256'] in (CORE,CORE_VARIANT) and t['schema']==SCHEMA and t['scope']=='interpreted_actual_dispatch'and a['mode']=='interpreted','wrong actual profile and core pin')
        key='checked_ir_sha256'if self.lock['kind']=='checked-ir'else'source_sha256'
        need(self.lock['kind']in ('checked-ir','source')and a[key]==self.lock['canonical_sha256']==t['program'][key] and a['input_raw_sha256']==self.lock['raw_sha256']and a['checked_ir_sha256']==sha(ir)and a['revision']==t['program_revision']==self.lock['revision']and t['program']['entry']==j['entry'],'actual identity/IR differs')
        need(ir['schema']==5 and not ir['imports']and not ir['constraints']and not ir['atomic_regions'],'not exact pure schema5')
        self.fn={f['id']:f for f in ir['functions']};self.idx={f['index']:f for f in ir['functions']}
        need(len(self.fn)==len(self.idx)==len(ir['functions'])and any(typed(f)for f in ir['functions']),'typed function identity absent')
        for f in ir['functions']:
            need(f['effect_mask']==0 and not f['may_pause']and not f['requires_atomic']and not f['type_params']and type_ok(f['returns'])and all(type_ok(p['type'])for p in f['ports'])and (typed(f)or f['exits']==['value']),'unsupported checked activation')
            if typed(f):need(all(type_ok(v,payload=True)for v in f['returns']['sum'].values()),'unsupported typed exit payload')
            need(all(i['op']in OP and (i['op']!='variant'or self.lock['core_sha256']==CORE_VARIANT) and (i['op']!='prim'or i.get('primitive')in PRIMS and 'literal'not in i)for i in f['code']),'unchecked primitive/operation')
        seq=[e['seq']for e in self.events];need(len(seq)<=16384 and seq==sorted(set(seq))and all(type(n)is int and n>0 for n in seq)and t['total_events']>=len(seq)and (not seq or seq[-1]<=t['total_events'])and t['omitted_events']==t['total_events']-len(seq)and t['event_stream_complete']==(t['omitted_events']==0),'trace occurrence/omission mismatch')
        self.edges=[];self.unknown=[];self.frames=[];self.pending=None;self.result=None;self.control=None;self.used=set();self.steps=0;self.root=None
        self.complete=t['event_stream_complete']and not t.get('projection_failures',0)and a.get('ok')and a.get('status')=='returned'
        if self.complete and any(e['kind']=='match'and not e.get('payload_complete')or e['kind']in ('return','typed_flow_result')and e.get('typed_exit')and not e.get('payload_complete')for e in self.events):
            self.complete=False;self.unknown.append('bounded selected payload omitted')
        if not self.complete:
            self.unknown.append('incomplete, omitted-payload, or non-normal actual trace; no data proof');return
        need(seq==list(range(1,t['total_events']+1)),'noncontiguous complete trace')
        for e in self.events:
            need(e['program_revision']==self.lock['revision'],'wrong event revision')
            self.event(e,j)
        need(not self.frames and self.pending is None and self.result is None and self.control is None and self.steps==a['steps'],'unclosed actual activation/step lifecycle')
    def edge(self,a,b,kind,**evidence):
        need(type(a)is int and a<b,'invalid causal occurrence order')
        self.edges.append({'from':a,'to':b,'kind':kind,'evidence':evidence})
    def top(self,e):
        need(self.frames,'event without current activation');f=self.frames[-1]
        need(e['context']==f['ctx']and e['definition']==f['fn']['id']and e['root_context']==self.root,'wrong current activation')
        return f
    def pop(self,f,n):
        need(type(n)is int and 0<=n<=len(f['stack']),'shadow stack underflow')
        if not n:return []
        v=f['stack'][-n:];del f['stack'][-n:];return v
    def scalar_input(self,e,p,token=None):
        if token is not None and token.get('tag')=='payload':
            # Only complete exact selected payload paths are propagated.
            if not complete_outline(e['inputs'].get(p['id'])):
                self.unknown.append('bounded selected consumer input omitted at seq '+str(e['seq'])+' port '+p['id']);return False
            observed=value(e['inputs'][p['id']],p['type'])
            need(observed==token['value'] and type(observed)is type(token['value'])and p['type']==token['type'],'actual selected payload port value/type differs')
            self.edge(token['origin'],e['seq'],'payload_port_consumption',port_id=p['id'],case=token['case'],field_path=token['fields'],match_seq=token['match']);return True
    def event(self,e,j):
        k=e['kind']
        if self.pending is not None:need(k=='activation','checked call missing child activation')
        if self.result is not None:need(k=='typed_flow_result','callee publication missing')
        if self.control is not None:need(k==self.control['kind'],'checked decision missing actual result')
        if k=='activation':
            fn=self.fn.get(e['definition']);ctx=e['context'];need(fn and type(ctx)is int and ctx>0 and ctx not in self.used and e['pc']is None and e['path']=='$','invalid activation identity')
            self.used.add(ctx);ports=fn['ports'];need(e['input_port_count']==len(ports)and set(e['inputs'])<=set(p['id']for p in ports),'bad bounded actual input outline')
            if not self.frames:
                need(self.root is None and e['parent_context']is None and e['origin']=='root'and e['definition']==j['entry']and e['step']==0,'wrong root activation')
                self.root=ctx;locals_={p['slot']:None for p in ports}
                # Compare complete scalar root inputs; partial aggregates are never proof of value identity.
                for p in ports:
                    if isinstance(p['type'],str):
                        if complete_outline(e['inputs'].get(p['id'])):need(value(e['inputs'][p['id']],p['type'])==j['args'][p['id']],'scalar root input differs')
                        else:self.unknown.append('bounded scalar root input omitted: '+p['id'])
            else:
                p=self.pending;parent=self.frames[-1];need(p and p['target']==fn['id']and e['parent_context']==parent['ctx']and e['callsite']==p['site']and e['origin']=='call_or_invoke'and e['step']==p['event']['step'],'wrong actual direct call context/edge')
                self.edge(p['event']['seq'],e['seq'],'actual_call_dispatch',callsite=p['site'],child_context=ctx)
                locals_={}
                for port in ports:
                    token=p['tokens'][port['id']]
                    if token is not None and token.get('tag')=='payload':
                        if not self.scalar_input(e,port,token):token=None
                    locals_[port['slot']]=token
                self.pending=None
            need(e['root_context']==self.root,'wrong root context')
            self.frames.append({'ctx':ctx,'fn':fn,'pc':0,'stack':[],'locals':locals_,'ending':None,'callsite':e.get('callsite')});return
        if k=='typed_flow_instruction':
            f=self.top(e);pc=f['pc'];need(f['ending']is None and 0<=pc<len(f['fn']['code']),'invalid checked instruction occurrence')
            i=f['fn']['code'][pc];op=i['op']
            need(pc==i['pc']==e['pc']and e['path']==i['path']and e['opcode']==OP[op]and e['stack_before']==len(f['stack']),f'dispatch PC/opcode/path/stack mismatch expected {pc} {op} {len(f["stack"])} got {e}')
            self.steps+=1;need(e['step']==self.steps,'dispatch step differs');f['pc']=pc+1
            st=f['stack'];loc=f['locals'];seq=e['seq']
            if op=='const':st.append({'tag':'constant','value':i['literal']})
            elif op=='load':
                need(i['a']in loc,'load unbound shadow slot');v=loc[i['a']]
                if v and v.get('tag')=='payload':
                    self.edge(v['origin'],seq,'matched_payload_load',slot=i['a'],case=v['case'],field_path=v['fields'],match_seq=v['match']);v={**v,'origin':seq}
                st.append(v)
            elif op=='bind':loc[i['a']]=self.pop(f,1)[0]
            elif op=='unbind':loc.pop(i['a'],None)
            elif op=='dup':need(st,'duplicate empty stack');st.append(st[-1])
            elif op=='pop':self.pop(f,1)
            elif op in ('list','record'):
                self.pop(f,i['a']);st.append(None) # no guessed ancestry across different aggregate members
            elif op=='variant':
                # Existing checked Sum constructor: exact stack transition.
                # The retained ordinary aggregate outline omits its full type
                # witness, so do not invent constructor-to-consumer lineage.
                need(self.lock['core_sha256']==CORE_VARIANT and isinstance(i.get('type'),dict) and set(i['type'])=={'sum'} and i.get('case') in i['type']['sum'] and type_ok(i['type']), 'unsupported exact variant witness')
                self.pop(f,1);st.append(None)
            elif op=='prim':
                vals=self.pop(f,i['b']);name=i['primitive'];out=None
                for ix,v in enumerate(vals):
                    if v and v.get('tag')=='payload':
                        self.edge(v['origin'],seq,'payload_operand_consumption',primitive=name,operand=ix,case=v['case'],field_path=v['fields'],match_seq=v['match'])
                if name=='get'and vals[0]and vals[0].get('tag')=='payload'and vals[1]and vals[1].get('tag')=='constant':
                    v=vals[0];key=vals[1]['value'];t=v['type']
                    if isinstance(t,dict)and 'record'in t and isinstance(key,str)and key in t['record']:
                        self.edge(v['origin'],seq,'payload_field_get',field=key,case=v['case'],match_seq=v['match'])
                        out={**v,'origin':seq,'fields':v['fields']+[key],'type':t['record'][key],'value':v['value'][key]}
                st.append(out)
            elif op=='jump':f['pc']=i['a']
            elif op in ('match','jump_false'):
                self.control={'kind':'match'if op=='match'else'branch','event':e,'i':i,'token':self.pop(f,1)[0],'frame':f}
            elif op=='call':
                target=self.idx[i['a']];edges=i['edges'];need(len(edges)==i['b']==len(target['ports'])and sorted(edges)==list(range(len(edges))),'checked stable call ports differ')
                vals=self.pop(f,i['b']);self.pending={'target':target['id'],'tokens':{target['ports'][z]['id']:v for z,v in zip(edges,vals)},'event':e,'site':{'definition':f['fn']['id'],'kind':'call','path':i['path'],'pc':pc}}
            elif op=='end':
                f['ending']={'event':e,'i':i,'token':self.pop(f,1)[0]};need(not st,'unexpected values at checked End')
            return
        if k in ('match','branch'):
            f=self.top(e);p=self.control;need(p and p['frame']is f,'unexpected control event');i=p['i'];tok=p['token']
            need(e['pc']==i['pc']and e['path']==i['path']and e['step']==p['event']['step'],'actual control locator differs')
            if k=='branch':
                need(type(e['condition'])is bool and e['successor_pc']==(i['pc']+1 if e['condition']else i['a']),'actual binary successor differs');f['pc']=e['successor_pc']
            else:
                arms={x['case']:x for x in i['arms']};t=i['type']['sum'];need(set(arms)==set(t)and e['case']in arms,'actual match case not checked')
                arm=arms[e['case']];need(e['successor_pc']==arm['target_pc']and e['bind_slot']==arm['bind_slot']and e['payload_complete']is True,'wrong checked match arm/slot')
                v=value(e['payload'],t[e['case']])
                if tok and tok.get('tag')=='sum':
                    need(tok['type']==i['type']and tok['case']==e['case']and tok['value']==v,'actual matched case/payload differs from its specific publication')
                    self.edge(tok['origin'],e['seq'],'typed_result_matched',case=e['case'],bind_slot=arm['bind_slot'],callee_context=tok['child'],payload=v)
                else:self.unknown.append('match source is not a tracked actual typed publication at seq '+str(e['seq']))
                if arm['bind_slot']>=0:f['locals'][arm['bind_slot']]={'tag':'payload','origin':e['seq'],'match':e['seq'],'case':e['case'],'fields':[],'value':v,'type':t[e['case']]}
                f['pc']=arm['target_pc']
            self.control=None;return
        if k=='return':
            f=self.top(e);p=f['ending'];need(p,'actual return without End');i=p['i'];fn=f['fn'];is_typed=typed(fn)
            need(e['pc']==i['pc']and e['path']==i['path']and e['step']==p['event']['step']and e['exit']==fn['exits'][i['a']]and e['typed_exit']is is_typed and e['value']==e['payload'],'actual checked return/exit differs')
            v=value(e['payload'],fn['returns']['sum'][e['exit']])if is_typed else None
            self.frames.pop()
            if not self.frames:
                need(e['parent_context']is None,'wrong root return parent')
                if is_typed:need(self.actual['value']=={'case':e['exit'],'value':v},'actual root typed result differs')
            else:
                need(e['parent_context']==self.frames[-1]['ctx'],'wrong parent return identity');self.result={'child':f,'event':e,'value':v}
            return
        if k=='typed_flow_result':
            f=self.top(e);r=self.result;need(r,'unsolicited actual publication');child=r['child'];s=child['callsite'];ret=r['event'];fn=child['fn'];is_typed=typed(fn)
            need(s and e['child_context']==child['ctx']and e['child_definition']==fn['id']and e['pc']==s['pc']and e['path']==s['path']and e['step']==ret['step']and e['stack_after']==len(f['stack'])+1 and e['exit']==ret['exit']and e['typed_exit']is is_typed,'publication context/site/case/stack differs')
            token=None
            if is_typed:
                v=value(e['payload'],fn['returns']['sum'][e['exit']]);need(e['payload_complete']is True and v==r['value'],'actual typed publication payload mismatch')
                self.edge(ret['seq'],e['seq'],'typed_return_publication',case=e['exit'],child_context=child['ctx'],callsite=s,payload=v)
                token={'tag':'sum','origin':e['seq'],'case':e['exit'],'value':v,'type':fn['returns'],'child':child['ctx']}
            f['stack'].append(token);self.result=None;return
        raise ValueError('unadmitted actual event '+str(k))
    def report(self):
        return {'schema':'bind.typed-match-causal-evidence-v1','run_sha256':self.run,'status':'verified_complete'if self.complete else'unknown','scope':'actual typed publication, matched payload and checked exact consumption; not inferred intent, no omitted aggregate equality','edges':self.edges,'unknown_links':self.unknown,'trace_total_events':self.t['total_events'],'trace_omitted_events':self.t['omitted_events']}
def reach(g,a,b):
    if g['status']!='verified_complete':return {'status':'unknown','reason':'incomplete actual observation'}
    adj=defaultdict(list)
    for e in g['edges']:
        if e['kind']in DATA:adj[e['from']].append(e)
    q=deque([a]);parents={a:None}
    while q:
        n=q.popleft()
        if n==b and n!=a:
            w=[]
            while parents[n]is not None:e=parents[n];w.append(e);n=e['from']
            return {'status':'observed_payload_dependency','witness':list(reversed(w))}
        for e in adj[n]:
            if e['to']not in parents:parents[e['to']]=e;q.append(e['to'])
    return {'status':'unknown','reason':'no tracked payload consumption path'}
