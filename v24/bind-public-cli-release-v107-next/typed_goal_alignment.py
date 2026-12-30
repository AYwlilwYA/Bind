"""Read-only exact V39 typed-match goal comparison. No goal modification."""
import json,hashlib
from pathlib import Path
from experiments.object_view import need,canon,sha
from typed_goal_profile import validate_common,selector,install
import typed_match_evidence as ev
import typed_match_observer as observer
EVIDENCE_HASH='efe46f33bb1e429c1f21d1aff7bcbf5ab34215695b874b8d3b9cabd3765ad286'
OBSERVER_HASH='b9b09a4bdc2a0a1213ebadd7417b2d57440a8c482fd8d0c2e55d4af52c4d9be6'
# Exact observer hash is injected below from frozen V39 source; no fallback.
def raw(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_bytes(canon(x))
def read(p):return json.loads(p.read_bytes())
def extract(v,p):
    for k in p:
        if not isinstance(v,dict)or k not in v:raise ValueError('value field not retained')
        v=v[k]
    return v
def exact_type(f):return ev.typed(f)
def checked(s,ir):
    fn={f['id']:f for f in ir['functions']};f=fn.get(s['def_id'])
    if not f:return None
    k=s['kind']
    if k=='return_payload':
        if not exact_type(f)or s['case']not in f['returns']['sum']:return None
        t=f['returns']['sum'][s['case']]
    elif k=='match_payload':
        matches=[i for i in f['code']if i['op']=='match'and i['path']==s['source_path']]
        if len(matches)!=1 or s['case']not in matches[0]['type']['sum']:return None
        t=matches[0]['type']['sum'][s['case']]
    elif k=='activation_input':
        caller=fn.get(s['caller_def_id'])
        if not caller:return None
        calls=[i for i in caller['code']if i['op']=='call'and i['path']==s['source_path']and i['a']==f['index']]
        ports=[p for p in f['ports']if p['id']==s['port_id']]
        if len(calls)!=1 or len(ports)!=1:return None
        t=ports[0]['type']
        return {'type':t,'pc':calls[0]['pc']}
    else:return {'type':f['returns']}
    # Check every field against independently admitted complete type.
    for key in s['value_path']:
        if not isinstance(t,dict)or 'record'not in t or key not in t['record']:return None
        t=t['record'][key]
    return {'type':(f['returns']['sum'][s['case']]if k=='return_payload'else matches[0]['type']['sum'][s['case']]),'pc':matches[0]['pc']if k=='match_payload'else None}
def candidates(s,c,ir,a):
    k=s['kind'];rows=[];lost=False
    if k=='result':return [{'seq':None,'value':a['value'],'selector':s}],False
    for e in a['trace']['events']:
        if e.get('definition')!=s['def_id']:continue
        if k=='return_payload'and e['kind']=='return'and e['exit']==s['case']and e.get('typed_exit'):
            outline=e['payload']
        elif k=='match_payload'and e['kind']=='match'and e['case']==s['case']and e['path']==s['source_path']and e['pc']==c['pc']:
            outline=e['payload']
        elif k=='activation_input'and e['kind']=='activation'and e.get('callsite')=={'definition':s['caller_def_id'],'kind':'call','path':s['source_path'],'pc':c['pc']}:
            outline=e['inputs'].get(s['port_id'])
        else:continue
        try:v=extract(ev.value(outline,c['type']),s['value_path'])
        except (ValueError,KeyError,TypeError):lost=True;continue
        rows.append({'seq':e['seq'],'context':e['context'],'value':v,'selector':s,'kind':e['kind']})
    return rows,lost
def ancestors(graph,seq):
    # Only positive typed publication→match edges are used to identify a
    # particular producer. Mere earlier sequence or equal numeric value is irrelevant.
    into=[e for e in graph['edges']if e['kind']=='typed_result_matched'and e['to']==seq]
    if len(into)!=1:return None
    pubs=[e for e in graph['edges']if e['kind']=='typed_return_publication'and e['to']==into[0]['from']]
    return pubs[0]['from']if len(pubs)==1 else None
def relation(edge,mapped,graph):
    a,b=mapped.get(edge['from']),mapped.get(edge['to']);kind=edge['kind']
    if a is None or b is None:return {'status':'unknown','reason':'target occurrence missing/ambiguous or not equal'}
    first,last=a['seq'],b['seq'];s,t=a['selector'],b['selector']
    if kind=='typed_return_to_match':
        known=ancestors(graph,last)
        if known is not None and known!=first:return {'status':'conflict','reason':'actual matched payload comes from a different verified return occurrence','actual_return_seq':known,'required_return_seq':first}
        proof=ev.reach(graph,first,last)
        return {'status':'observed_match'if known==first and proof['status']=='observed_payload_dependency'else'unknown','witness':proof}
    # Exact field consumed at exactly this stable port. A full observed
    # producer of another case/field is a concrete conflict. Missing lineage is unknown.
    ports=[e for e in graph['edges']if e['kind']=='payload_port_consumption'and e['to']==last and e['evidence']['port_id']==t['port_id']]
    if len(ports)!=1:return {'status':'unknown','reason':'actual consumption at exact port not uniquely established'}
    p=ports[0];m=p['evidence']['match_seq'];known=m if kind=='typed_match_to_port'else ancestors(graph,m)
    if known is not None and known!=first:return {'status':'conflict','reason':'actual port consumes another proven payload occurrence','expected_source_seq':first,'actual_source_seq':known,'actual_port_evidence':p}
    if p['evidence']['field_path']!=s['value_path']or p['evidence']['case']!=s['case']:
        return {'status':'conflict','reason':'actual port consumes different selected field or case','expected_field':s['value_path'],'expected_case':s['case'],'actual_port_evidence':p}
    proof=ev.reach(graph,first,last)
    return {'status':'observed_match'if known==first and proof['status']=='observed_payload_dependency'else'unknown','witness':proof,'actual_port_evidence':p}
def align(target,j,ir):
    need(target.get('schema')=='bind.approved-flow-v1'and target.get('authority',{}).get('kind')=='explicit local host approval','E_SCOPE','only independently approved target is admitted')
    validate_common(target);e=ev.Evidence(j,ir);graph=e.report();a=j['actual']
    result={'schema':'bind.approved-typed-match-alignment-v1','target_sha256':sha(target),'journal_sha256':j['journal_sha256'],'checked_ir_sha256':sha(ir),'status':'unknown','observations':[],'relations':[]}
    def unknown(reason):return {**result,'reason':reason}
    if graph['status']!='verified_complete':return unknown('incomplete or omitted actual selected payload')
    if j['entry']!=target['root_def_id']:return unknown('actual entry differs from independently approved root')
    if target['interface'] is not None:
        f=next((f for f in ir['functions']if f['id']==j['entry']),None)
        if f is None:return unknown('checked interface unavailable')
        actual={'params':{p['id']:p['type']for p in f['ports']},'returns':f['returns']}
        if 'type_params'in target['interface']:actual['type_params']=f['type_params']
        same=sha(actual)==sha(target['interface']);result['observations'].append({'channel':'approved-interface','status':'observed_match'if same else'conflict','expected':target['interface'],'actual':actual})
    cases=[c for c in target['cases']if c['input_sha256']==j['args_sha256']]
    if len(cases)!=1:return unknown('no unique independently approved exact input case')
    case=cases[0];result['case_id']=case['id'];mapped={}
    for channel in target['channels']:
        s=selector(channel);cid=channel['id'];bound=checked(s,ir);expected=case['observations'][cid]
        if bound is None:
            result['observations'].append({'channel':cid,'status':'unknown','reason':'checked locator absent/ambiguous'});continue
        rows,lost=candidates(s,bound,ir,a)
        if lost or channel['cardinality']=='one'and len(rows)>1:
            result['observations'].append({'channel':cid,'status':'unknown','reason':'observation omitted or one-value selector ambiguous','actual_count':len(rows)});continue
        if len(rows)!=len(expected):
            result['observations'].append({'channel':cid,'status':'conflict','reason':'complete closed observation cardinality differs','actual_count':len(rows),'expected_count':len(expected)});continue
        for ex,v in zip(expected,rows):
            good=sha(v['value'])==ex['value_sha256'];result['observations'].append({'channel':cid,'occurrence':ex['id'],'status':'observed_match'if good else'conflict','expected':ex['value'],'actual':v['value'],'actual_seq':v['seq']})
            if good:mapped[ex['id']]=v
    for edge in case['edges']:result['relations'].append({**edge,**relation(edge,mapped,graph)})
    statuses=[v['status']for v in result['observations']+result['relations']]
    result['status']='conflict'if 'conflict'in statuses else'observed_match'if statuses and all(v=='observed_match'for v in statuses)else'unknown'
    return result
def run(core,source,args,out,trace_limit,view):
    need(raw(ev.__file__)==EVIDENCE_HASH and raw(observer.__file__)==OBSERVER_HASH,'E_ENGINE','exact V39 observer component differs')
    target=view['object'];approved=view['pin']['approved_sha256'];need(sha(target)==approved,'E_PIN','approved target bytes differ')
    validate_common(target);need(not out.exists(),'E_INPUT','new output directory required')
    # No target or expected case is passed into actual observation engine.
    observed=observer.run(core,source,args,out,trace_limit)
    s=read(out/'source-journal.json');i=read(out/'checked-ir-journal.json');wire=read(out/'checked-ir.json')
    x=align(target,s,wire);y=align(target,i,wire)
    need({k:v for k,v in x.items()if k!='journal_sha256'}=={k:v for k,v in y.items()if k!='journal_sha256'},'E_PIN','independent source/IR approved alignment differs')
    save(out/'approved-target-view.json',view);save(out/'source-alignment.json',x);save(out/'checked-ir-alignment.json',y)
    return {'status':x['status'],'approved_target_sha256':approved,'goal_pin':view['pin'],'actual_source_ir_agreement':True,'actual_value':observed['actual_value'],'alignment':x,'scope':'explicit typed case/field/port observations against unchanged independent GoalStore approval; not a source edit or global proof'}
