"""Read-only control/data/effect projection of an actually admitted Checked IR.

Not a second compiler; no evaluation, type inference, branch prediction,
runtime effect dispatch, or invented persistent OpIDs. Abstract sets track
may-reaching value-producing IR operations only on the ordinary checked CFG.
"""
from __future__ import annotations
from collections import deque,Counter
from experiments.object_view import Error,need,canon,sha,locate

# Labels for existing checker effect bits; they are not permissions.
EFFECTS={1:'heap',2:'activation_scheduler',4:'clock',8:'state_read',
         16:'state_write',32:'atomic',64:'foreign',128:'dynamic_unknown',256:'context'}
PRIMITIVE_EFFECT={'alloc':1,'read':1,'write':1,'group_new':2,'group_close':2,'group_cancel':2,
                  'now':4,'cell_read':8,'cell_write':16,'context_id':256}
KNOWN={'const','const_int','load','bind','unbind','list','record','prim','call','closure','invoke',
       'jump','jump_false','end','dup','pop','emit','wait','spawn','join','atomic_begin','atomic_end',
       'foreign_call','int_binary','bit_binary','bit_unary','shift','int_compare','cast_int','variant','match'}
MAX_OPS=20000
MAX_WORK=250000
MAX_EDGES=250000

def did(d):return 'def:'+d
def opid(d,p):return 'op:'+d+':'+str(p)
def eid(d):return 'entry:'+d
def rid(d,x):return 'return:'+sha([d,x])
def pid(d,p):return 'input_port:'+sha([d,p])
def uid(d,p):return 'unknown_target:'+d+':'+str(p)
def xid(d):return 'trap:'+d
def moduleid(origin):return 'module:'+sha([origin.get('package'),origin.get('version'),origin.get('module')])
def effectid(mask):return 'effect:'+EFFECTS[mask]
def label_text(value,cap=48):
    s=canon(value).decode()
    return s if len(s)<=cap else s[:cap-1]+'…'

class Graph:
    def __init__(self,source,ir,program,checked,select=None,detail=None):
        self.source=source;self.ir=ir;self.program=program;self.checked=checked
        need(ir.get('schema') in (1,2,5),'E_FLOW_UNSUPPORTED','checked IR schema not supported by flow projection')
        self.functions=ir['functions'];self.imports=ir['imports']
        self.sources=locate(source);self.fby={f['id']:f for f in self.functions}
        need(len(self.fby)==len(self.functions),'E_FLOW','duplicate actual checked definitions')
        need(all(f['id'] in self.sources for f in self.functions),'E_FLOW','checked definition has no exact source identity')
        need(all(x['id'] in self.sources for x in self.imports),'E_FLOW','checked import has no exact source identity')
        if select is not None:need(isinstance(select,str) and select in self.fby,'E_SCOPE','definition not in this admitted root; choose actual checked scope')
        self.select=select
        self.detail=detail or ('full' if select else 'overview')
        need(self.detail in ('overview','full') and (self.detail=='full' or select is None),'E_QUERY','select definition implies full flow detail')
        self.expanded=([self.fby[select]] if select else self.functions) if self.detail=='full' else []
        need(sum(len(f['code']) for f in self.expanded)<=MAX_OPS,'E_RESOURCE','expanded flow too large; query one definition')
        self.nodes={};self.edges={};self.work=0;self.data_unknown=0;self.binding_rows=0
    def node(self,id,kind,**fields):
        row={'id':id,'kind':kind,**fields}
        if id in self.nodes:need(self.nodes[id]==row,'E_FLOW','duplicate node identity mismatch '+id)
        else:self.nodes[id]=row
        return id
    def edge(self,kind,src,dst,role,**fields):
        need(src in self.nodes and dst in self.nodes,'E_FLOW','dangling projected relation')
        row={'kind':kind,'from':src,'to':dst,'role':role,**fields}
        self.edges[canon(row)]=row
        need(len(self.edges)<=MAX_EDGES,'E_RESOURCE','flow edge bound; query one definition')
    def definition(self,d):
        f=self.fby.get(d);o=self.sources[d]
        imp=next((x for x in self.imports if x['id']==d),None)
        mid=moduleid(o);m=' / '.join(x for x in (o.get('package'),o.get('version'),o.get('module')) if x is not None) or 'source (flat)'
        self.node(mid,'module',label=m,package=o.get('package'),version=o.get('version'),module=o.get('module'))
        n=self.node(did(d),'definition' if o['section']=='defs' else 'import',
                    def_id=d,label=d,origin=o,checked_in_scope=f is not None or any(x['id']==d for x in self.imports),
                    effect_mask=f['effect_mask'] if f else None,
                    requires_atomic=f['requires_atomic'] if f else None,
                    may_pause=f['may_pause'] if f else None,
                    ports=f['ports'] if f else imp['ports'] if imp else None,returns=f['returns'] if f else imp['returns'] if imp else None,exits=f['exits'] if f else None,
                    **({'external':{k:imp[k] for k in ('package','version','operation','abi','effect')}} if imp else {}))
        self.edge('contains',mid,n,'module_owns_definition')
        return n
    def boundary_port(self,d,p,kind='input'):
        self.definition(d)
        f=next((x for x in self.imports if x['id']==d),None) if kind=='import' else self.fby[d]
        pmeta=next(x for x in f['ports'] if x['id']==p)
        n=self.node(pid(d,p),'input_port',def_id=d,port_id=p,slot=pmeta['slot'],type=pmeta['type'],label=p)
        self.edge('contains',did(d),n,'definition_port');return n
    def boundary_return(self,d,reason):
        self.definition(d)
        f=self.fby[d]
        n=self.node(rid(d,reason),'return',def_id=d,exit=reason,label='return '+reason,type=f['returns'])
        self.edge('contains',did(d),n,'definition_return');return n
    def add_effect(self,n,mask,role,**extra):
        for bit,label in EFFECTS.items():
            if mask&bit:
                e=self.node(effectid(bit),'effect',label=label,effect_bit=bit)
                self.edge('effect',n,e,role,effect=label,**extra)
    def callsite(self,d,i,src,overview=False):
        op=i['op'];meta={'site':{'def_id':d,'pc':i['pc'],'path':i['path']}}
        if op in ('call','spawn','closure','foreign_call'):
            target=(self.imports if op=='foreign_call' else self.functions)[i['a']]
            dest=self.definition(target['id'])
            order=[target['ports'][j]['id'] for j in i['edges']]
            self.edge('call',src,dest,{'call':'direct_call','closure':'closure_capture','spawn':'spawn_activation','foreign_call':'foreign_call'}[op],
                      port_order=order,status='static_reference_not_runtime_event',**meta)
            if op=='foreign_call':
                # Actual checked import descriptor, no capability grant or call.
                self.add_effect(src,64,'foreign_boundary',import_id=target['id'],
                                package=target['package'],version=target['version'],operation=target['operation'])
            elif op in ('call','spawn'):
                self.add_effect(src,target['effect_mask'],'callee_checked_transitive_effect',target_def_id=target['id'])
        elif op=='invoke':
            n=self.node(uid(d,i['pc']),'unknown_target',def_id=d,pc=i['pc'],path=i['path'],label='dynamic target unknown')
            self.edge('call',src,n,'dynamic_invoke',port_order=i['literal'],status='target_not_resolved_by_this_projection',**meta)
    def local_effects(self,i):
        op=i['op']
        if op=='prim':return PRIMITIVE_EFFECT.get(i['primitive'],0)
        return {'closure':1,'spawn':2,'emit':2,'wait':2,'join':2,'atomic_begin':32,
                'atomic_end':32,'foreign_call':64,'invoke':128}.get(op,0)
    def op_label(self,i,f):
        op=i['op']
        if op=='const':return 'const '+label_text(i['literal'])
        if op=='const_int':return 'bits '+str(i['literal'].get('bits_hex','?'))
        if op in ('load','bind','unbind'):return op+' '+f['locals'][i['a']]
        if op=='prim':return ('attempt ' if 'attempt' in i else '')+i['primitive']
        if op=='variant':return 'variant '+i['case']
        if op=='match':return 'match / case'
        if op in ('call','closure','spawn','foreign_call'):
            return op+' '+(self.imports if op=='foreign_call' else self.functions)[i['a']]['id']
        if op=='invoke':return 'invoke (dynamic)'
        if op in ('wait','emit'):return op+' '+i.get('text','')
        if op=='jump_false':return 'if / branch'
        if op=='end':return 'return '+f['exits'][i['a']]
        if op in ('int_binary','bit_binary','int_compare','bit_unary','shift'):return i['operator']
        return op
    def successors(self,f,pc):
        i=f['code'][pc];op=i['op']
        if op=='end':return []
        if op=='jump':return [(i['a'],'jump')]
        if op=='jump_false':return [(pc+1,'branch_true'),(i['a'],'branch_false')]
        if op=='match':return [(a['target_pc'],'match_case') for a in i['arms']]
        return [(pc+1,'next')]
    def add_control(self,f):
        d=f['id'];code=f['code'];n=len(code)
        entry=self.node(eid(d),'entry',def_id=d,label='entry')
        trap=self.node(xid(d),'trap',def_id=d,label='runtime trap / cancellation (possible)')
        self.edge('contains',did(d),entry,'definition_entry')
        self.edge('contains',did(d),trap,'possible_exception_terminal')
        for p in f['ports']:self.boundary_port(d,p['id'])
        for x in f['exits']:self.boundary_return(d,x)
        # Ordinary structurally reachable PCs, irrespective of condition
        # values. No predicate evaluation or path feasibility claim.
        reached=set();todo=[0]
        while todo:
            p=todo.pop()
            if p in reached:continue
            need(0<=p<n,'E_FLOW','checked normal CFG outside function')
            reached.add(p);todo.extend(k for k,_ in self.successors(f,p))
        for i in code:
            p=i['pc'];need(0<=p<n and code[p]==i,'E_FLOW','invalid checked PC')
            need(i['op'] in KNOWN,'E_FLOW_UNSUPPORTED','unknown checked opcode '+i['op'])
            role={'jump_false':'branch','jump':'jump','end':'exit','call':'call','invoke':'dynamic_call',
                  'foreign_call':'external_effect','emit':'event_emit','wait':'event_wait','spawn':'task_spawn',
                  'join':'task_join','match':'multiway_branch','atomic_begin':'transaction_begin','atomic_end':'transaction_end'}.get(i['op'],'operation')
            node=self.node(opid(d,p),'operation',def_id=d,pc=p,path=i['path'],op=i['op'],
                role=role,label=self.op_label(i,f),structurally_reachable=p in reached,
                **({'local_id':f['locals'][i['a']]} if i['op'] in ('load','bind','unbind','wait','join') else {}),
                **({'primitive':i['primitive']} if i['op']=='prim' else {}),
                **({'attempt':i['attempt']} if 'attempt' in i else {}),
                **({'case':i['case'],'sum_type':i['type']} if i['op']=='variant' else {}),
                **({'arms':i['arms'],'sum_type':i['type']} if i['op']=='match' else {}),
                **({'map_type':i['type']} if i['op']=='record' and 'type' in i else {}),
                **({'literal':i['literal']} if i['op'] in ('const','const_int') and len(canon(i['literal']))<=256 else {}),
                **({'event':i.get('text')} if i['op'] in ('emit','wait') else {}))
            self.edge('contains',did(d),node,'definition_operation')
        self.edge('control',entry,opid(d,0),'entry',status='structural_possible')
        for i in code:
            p=i['pc'];src=opid(d,p);op=i['op']
            status='structural_possible' if p in reached else 'structurally_unreachable_from_definition_entry'
            for arm_index,(q,role) in enumerate(self.successors(f,p)):
                # A terminal unreachable trailing jump outside code may appear
                # in an admitted old IR. Never invent an executable node.
                if q>=n:
                    need(p not in reached,'E_FLOW','reachable fallthrough')
                    continue
                meta={'status':status,'backedge_candidate':q<=p}
                if role.startswith('branch_'):
                    meta['guard']={'def_id':d,'pc':p,'path':i['path'],'condition':'true' if role=='branch_true' else 'false'}
                    meta['branch_analysis']='not_evaluated'
                if role=='match_case':
                    arm=i['arms'][arm_index]
                    meta.update(guard={'def_id':d,'pc':p,'path':i['path'],'condition':arm['case']},payload_bind_slot=arm['bind_slot'],branch_analysis='not_evaluated')
                self.edge('control',src,opid(d,q),role,**meta)
            if op=='end':self.edge('control',src,rid(d,f['exits'][i['a']]),'return',status=status)
            if op=='atomic_end':
                self.edge('control',src,opid(d,i['a']+1),'transaction_conflict_retry',
                          status='runtime_conditional_not_predicted',backedge_candidate=True,
                          restores_checkpoint=True,guard={'condition':'transaction_commit_conflict','def_id':d,'pc':p,'path':i['path']})
            # A generic potential terminal path, not a prediction of a
            # particular exception or proof any of these instructions fail.
            if p in reached:
                self.edge('control',src,trap,'runtime_trap_or_cancel_possible',status='not_predicted')
            self.callsite(d,i,src)
            self.add_effect(src,self.local_effects(i),'local_checked_operation_effect')
        return reached
    def dataflow(self,f,reached):
        d=f['id'];code=f['code'];n=len(code)
        def unknown(slot):
            u='unknown_local:'+sha([d,slot]);self.node(u,'unknown_local',def_id=d,local_id=f['locals'][slot],label='unresolved reaching local')
            return u
        # Reaching producer sets; initial slots are actual stable input-port
        # IDs. We do not infer or execute values, memory contents or aliases.
        slots=[frozenset() for _ in f['locals']]
        for p in f['ports']:slots[p['slot']]=frozenset([pid(d,p['id'])])
        initial=(tuple(),tuple(slots))
        states={0:initial};todo=deque([0]);queued={0}
        def value_edge(producers,consumer,role,**meta):
            for v in sorted(producers):self.edge('data',v,consumer,role,status='may_reach_on_normal_cfg',**meta)
        def merge(old,new):
            need(len(old[0])==len(new[0]) and len(old[1])==len(new[1]),'E_FLOW','checked stack/local shape changed')
            return tuple(tuple(a|b for a,b in zip(x,y)) for x,y in zip(old,new))
        def transfer(p,state):
            i=code[p];op=i['op'];here=opid(d,p);stack=list(state[0]);local=list(state[1])
            def take(k):
                need(0<=k<=len(stack),'E_FLOW','checked operand provenance stack underflow')
                if not k:return []
                v=stack[-k:];del stack[-k:];return v
            def use(v,role='operand',**meta):value_edge(v,here,role,**meta)
            def push():stack.append(frozenset([here]))
            if op in ('const','const_int'):push()
            elif op=='load':
                v=local[i['a']]
                if not v:
                    v=frozenset([unknown(i['a'])]);self.data_unknown+=1
                use(v,'local_reaching_definition',local_id=f['locals'][i['a']]);push()
            elif op=='bind':
                use(take(1)[0],'bound_value',local_id=f['locals'][i['a']])
                local[i['a']]=frozenset([here])
            elif op=='unbind':local[i['a']]=frozenset()
            elif op in ('list','record'):
                for j,v in enumerate(take(i['a'])):
                    meta={'operand_index':j}
                    if op=='record':meta['field_id']=i['literal'][j]
                    use(v,'element' if op=='list' else 'field_value',**meta)
                push()
            elif op in ('prim','int_binary','bit_binary','int_compare','shift','bit_unary','cast_int'):
                k=i['b'] if op=='prim' else (1 if op in ('bit_unary','cast_int') else 2)
                for j,v in enumerate(take(k)):use(v,operand_index=j)
                push()
            elif op in ('call','spawn','closure','foreign_call'):
                target=(self.imports if op=='foreign_call' else self.functions)[i['a']]
                for j,v in enumerate(take(len(i['edges']))):
                    slot=i['edges'][j];port=target['ports'][slot]['id'];meta={'argument_index':j,'port_id':port,'target_def_id':target['id']}
                    if op=='closure':meta['capture_mode']='reference' if i['refs'][j]>=0 else 'value'
                    use(v,'capture' if op=='closure' else 'stable_port_argument',**meta)
                    inlet=self.boundary_port(target['id'],port,'import' if op=='foreign_call' else 'input')
                    # Call-site to target port is an interface reference, not
                    # an activation value: preserve invocation context in edge.
                    self.edge('data',here,inlet,'declared_port_connection',status='static_interface_not_runtime_instance',**meta)
                    self.binding_rows+=1
                if op=='spawn':
                    use(take(1)[0],'task_group')
                    if i['b']>=0:local[i['b']]=frozenset([here])
                else:
                    if op=='call':
                        for exit in target['exits']:
                            r=self.boundary_return(target['id'],exit)
                            self.edge('data',r,here,'possible_call_return',status='static_interface_not_runtime_instance',target_def_id=target['id'],exit=exit)
                    push()
            elif op=='invoke':
                for j,v in enumerate(take(i['a'])):use(v,'dynamic_argument',port_id=i['literal'][j],argument_index=j)
                use(take(1)[0],'dynamic_callable');push()
            elif op=='variant':use(take(1)[0],'variant_payload',case=i['case']);push()
            elif op=='match':use(take(1)[0],'match_subject')
            elif op=='jump_false':use(take(1)[0],'branch_condition')
            elif op=='jump':pass
            elif op=='end':
                use(take(1)[0],'return_value',exit=f['exits'][i['a']])
                self.edge('data',here,rid(d,f['exits'][i['a']]),'returned_value_boundary',status='normal_return_possible')
            elif op=='dup':
                need(bool(stack),'E_FLOW','checked dup empty')
                use(stack[-1],'duplicated_value');push()
            elif op=='pop':use(take(1)[0],'discarded_value')
            elif op=='emit':
                if i['a']:use(take(1)[0],'event_target')
                use(take(1)[0],'event_payload')
            elif op=='wait':
                if i['b']:use(take(1)[0],'timeout')
                local[i['a']]=frozenset([here])
            elif op=='join':
                use(take(1)[0],'task_group');local[i['a']]=frozenset([here])
            elif op in ('atomic_begin','atomic_end'):pass
            else:raise Error('E_FLOW_UNSUPPORTED','no provenance projection for '+op)
            return tuple(stack),tuple(local)
        while todo:
            p=todo.popleft();queued.discard(p);self.work+=1
            need(self.work<=MAX_WORK,'E_RESOURCE','data provenance fixpoint budget exceeded')
            out=transfer(p,states[p])
            for arm_index,(q,role) in enumerate(self.successors(f,p)):
                successor=out
                if role=='match_case':
                    arm=code[p]['arms'][arm_index];slot=arm['bind_slot']
                    if slot is not None:
                        local=list(out[1]);local[slot]=frozenset([opid(d,p)]);successor=(out[0],tuple(local))
                need(q in reached,'E_FLOW','provenance successor not normal-reachable')
                y=successor if q not in states else merge(states[q],successor)
                if q not in states or y!=states[q]:
                    states[q]=y
                    if q not in queued:todo.append(q);queued.add(q)
        need(set(states)==reached,'E_FLOW','normal CFG and data reachability differ')
    def schema5_relations(self):
        # These are admitted relation objects, not dynamic invocations.
        for c in self.ir.get('constraints',[]):
            if self.select is not None and self.select not in (c['target'],c['predicate']):continue
            target=self.definition(c['target']);predicate=self.definition(c['predicate'])
            node=self.node('constraint:'+sha([c['id'],c['revision']]),'constraint',constraint_id=c['id'],revision=c['revision'],boundary=c['boundary'],label=c['id'],relation=c)
            self.edge('constraint',target,node,'checked_constraint_subject',status='declared_not_executed')
            self.edge('constraint',node,predicate,'checked_constraint_predicate',status='declared_not_executed')
            for b in c['bindings']:
                obs=b['observe'];port=self.boundary_port(c['predicate'],b['port'])
                if obs['kind']=='input':src=self.boundary_port(c['target'],obs['port'])
                elif obs['kind']=='result':src=self.boundary_return(c['target'],obs['exit'])
                else:src=node
                self.edge('constraint',src,port,'checked_constraint_observation',constraint_id=c['id'],constraint_revision=c['revision'],observe=obs,status='declared_not_executed')
        for r in self.ir.get('atomic_regions',[]):
            d=r['target']
            if self.select is not None and self.select!=d:continue
            node=self.node('atomic_region:'+sha([d,r['id']]),'atomic_region',def_id=d,region_id=r['id'],label=r['id'],region=r)
            self.edge('contains',self.definition(d),node,'checked_atomic_region')
            for k in ('begin_pc','end_pc'):
                dest=opid(d,r[k])
                if dest in self.nodes:self.edge('contains',node,dest,'checked_region_'+k)
    def build(self):
        # Preserve all original definitions (including ones not reached by
        # this checked root) as navigation only. No fabricated body flows.
        if self.select is None:
            for d in sorted(self.sources):self.definition(d)
        else:self.definition(self.select)
        for f in self.functions:
            d=f['id']
            if self.select is not None and d!=self.select:continue
            self.add_effect(did(d),f['effect_mask'],'definition_checked_effect_summary')
            # Overview actual call edges: no expanded body and no control
            # claims. Exact selected views do not include unrelated bodies.
            if f not in self.expanded:
                for i in f['code']:
                    self.callsite(d,i,did(d),overview=True)
        for f in self.expanded:self.dataflow(f,self.add_control(f))
        if self.ir['schema']==5:self.schema5_relations()
        nodes=sorted(self.nodes.values(),key=lambda n:n['id']);edges=sorted(self.edges.values(),key=canon)
        counts={'nodes':len(nodes),'edges':len(edges),
                'node_kinds':dict(Counter(n['kind'] for n in nodes)),
                'edge_kinds':dict(Counter(e['kind'] for e in edges)),
                'expanded_definitions':len(self.expanded),'checked_definitions':len(self.functions),
                'source_definitions':sum(o['section']=='defs' for o in self.sources.values()),
                'branch_edges':sum(e['role'] in ('branch_true','branch_false','match_case') for e in edges),
                **({'match_case_edges':sum(e['role']=='match_case' for e in edges),'constraint_objects':sum(n['kind']=='constraint' for n in nodes)} if self.ir['schema']==5 else {}),
                'unknown_dynamic_targets':sum(e['role']=='dynamic_invoke' for e in edges),
                'provenance_iterations':self.work,'unknown_local_provenance_observations':self.data_unknown}
        return {'schema':'bind.flow-evidence-v1','program':self.program,'checked':self.checked,
                **({'checked_descriptor_schema':5} if self.ir['schema']==5 else {}),
                'scope':{'definition_id':self.select,'detail':self.detail},'nodes':nodes,'edges':edges,'summary':counts,
                'coverage':{'authority':'derived_read_only_checked_ir',
                 'control':'structural_possible_edges; not branch feasibility/prediction',
                 'data':'may_reaching_IR_value_producers_on_normal_cfg_only; no heap alias or rollback state analysis',
                 'effects':'checked effect masks and operation categories; not permissions or actual effect execution',
                 'exceptions':'generic conservative possible runtime trap/cancel; not exact exception feasibility',
                 'persistent_op_ids':False,'op_locator':'checked IR SHA + exact DefID/PC/path',
                 'trace':'none; no claim any branch actually executed',
                 'unlinked_source':'navigation only; checked root may omit source definitions'}}

def derive(source,ir,program,checked,select=None,detail=None):
    need(sha(source)==program['source_sha256'] and sha(ir)==checked['checked_ir_sha256'],'E_PIN','source/checked flow identity differs')
    need(checked.get('program')==program,'E_PIN','checked flow ProgramPin differs')
    return Graph(source,ir,program,checked,select,detail).build()

def page(graph,request):
    sec=request.get('section','summary');off=request.get('offset',0);limit=request.get('limit',20);cap=request.get('max_bytes',8192)
    need(sec in ('summary','nodes','edges') and type(off)is int and off>=0 and type(limit)is int and 1<=limit<=100 and type(cap)is int and 2048<=cap<=65536,'E_QUERY','invalid flow pagination')
    gh=sha(graph);expected=request.get('expected_graph_sha256')
    need(not off or expected is not None,'E_QUERY','flow paging needs expected_graph_sha256')
    need(expected is None or expected==gh,'E_STALE','flow graph revision differs')
    out={'ok':True,'mode':'derived_checked_flow_query','graph_sha256':gh,'scope':graph['scope'],
         'checked':graph['checked'],'section':sec,'summary':graph['summary'],'coverage':graph['coverage']}
    if sec=='summary':
        need(off==0 and 'kind' not in request and 'role' not in request,'E_QUERY','summary has no page/filter')
        if graph['scope']['definition_id']:
            from flow_diagram import outline
            whole=outline(graph);out['outline']={'total_blocks':len(whole),'rows':[],'omitted':len(whole),
                                                'possible_runtime_exception':'expand control edges role runtime_trap_or_cancel_possible'}
            for row in whole[:16]:
                out['outline']['rows'].append(row);out['outline']['omitted']=len(whole)-len(out['outline']['rows'])
                if len(canon(out))+1>cap:
                    out['outline']['rows'].pop();out['outline']['omitted']=len(whole)-len(out['outline']['rows']);break
        need(len(canon(out))+1<=cap,'E_RESOURCE','flow summary exceeds max_bytes');return out
    rows=graph[sec]
    if 'kind' in request:
        need(isinstance(request['kind'],str),'E_QUERY','flow kind filter must be text')
        rows=[r for r in rows if r['kind']==request['kind']];out['kind_filter']=request['kind']
    if 'role' in request:
        need(isinstance(request['role'],str),'E_QUERY','flow role filter must be text')
        rows=[r for r in rows if r.get('role')==request['role']];out['role_filter']=request['role']
    need(off<=len(rows),'E_QUERY','flow offset beyond result')
    out.update(offset=off,total=len(rows),next_offset=None,rows=[])
    for row in rows[off:off+limit]:
        out['rows'].append(row);n=off+len(out['rows']);out['next_offset']=n if n<len(rows) else None
        if len(canon(out))+1>cap:
            out['rows'].pop();need(bool(out['rows']),'E_RESOURCE','flow row exceeds page budget');break
    n=off+len(out['rows']);out['next_offset']=n if n<len(rows) else None
    need(len(canon(out))+1<=cap,'E_RESOURCE','flow page exceeds max_bytes')
    return out
