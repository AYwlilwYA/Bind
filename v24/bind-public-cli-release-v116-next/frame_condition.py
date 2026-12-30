"""Independently approved root-boundary frame relations over complete JSON
value observations. No execution, write tracking, source edit or new authority.
The allowed paths are explicitly authored, never inferred from implementation.
"""
from __future__ import annotations
import copy,hashlib,json
from pathlib import Path
from experiments.object_view import Error,need,canon,sha

PROFILE='bind.frame-condition-v1'
MAX_CONDITIONS=16
MAX_ALLOW=32
MAX_NODES=20000
MAX_VIOLATIONS=64
MAX_VALUE=1024
MISSING=object()

def ident(x):return type(x)is str and 0<len(x.encode())<=512 and '\x00'not in x
def part(x):return ident(x) or type(x)is int and 0<=x<1<<31
def wildcard(x):return type(x)is dict and x=={'each':'list'}
def path_valid(p,pattern=False):
    return type(p)is list and len(p)<=16 and all(part(x)or pattern and wildcard(x) for x in p)
def same_part(a,b):
    if wildcard(a):return wildcard(b)or type(b)is int
    if wildcard(b):return type(a)is int
    return type(a)is type(b)and a==b
def prefix(a,b):
    return len(a)<=len(b)and all(same_part(x,y)for x,y in zip(a,b))
def has_profile(t):return any('frame_condition'in c for c in t.get('channels',[]))

def validate_shape(doc):
    need(isinstance(doc,dict) and ident(doc.get('root_def_id')) and isinstance(doc.get('channels'),list) and 1<=len(doc['channels'])<=MAX_CONDITIONS,
         'E_SCHEMA','one to sixteen independent frame-condition channels')
    # Frame-only target to avoid silently dropping differently scoped relations.
    need(doc.get('cases')==[] and doc.get('edges')==[] and doc.get('interface') is None, 'E_SCHEMA','frame-only profile is a relation for every observed root result, not additional interface, finite cases or causal obligations')
    d=doc['root_def_id'];seen=set()
    for ch in doc['channels']:
        need(isinstance(ch,dict)and ident(ch.get('id'))and ch['id']not in seen,'E_SCHEMA','unique independent frame condition ID required');seen.add(ch['id'])
        c=ch.get('frame_condition')
        need(isinstance(c,dict)and set(c)=={'schema','before','after','allow'} and c['schema']==PROFILE,'E_SCHEMA','exact independent frame selector required')
        before=c['before'];after=c['after'];allow=c['allow']
        need(isinstance(before,dict)and set(before)=={'port_id','path'}and ident(before['port_id'])and path_valid(before['path']),'E_SCHEMA','frame before requires stable input port + data path')
        need(isinstance(after,dict)and set(after)=={'exit','path'}and after['exit']=='value'and path_valid(after['path']),'E_SCHEMA','frame after requires single ordinary value exit + data path')
        need(ch.get('path')==['frame',ch['id']]and ch.get('cardinality')=='one'and ch.get('role_paths')==[]and ch.get('endpoint')=={'def_id':d,'kind':'return','exit':'value'}and 'match_by'not in ch and 'open_channel'not in ch,'E_SCHEMA','frame channel has exact root return boundary and unique frame namespace')
        need(isinstance(allow,list)and len(allow)<=MAX_ALLOW,'E_RESOURCE','frame allowed path count bound')
        for i,p in enumerate(allow):
            need(path_valid(p,True)and len(p)>0,'E_SCHEMA','allowed subtree path must be nonempty; only explicit list-index wildcard')
            need(not any(prefix(p,q)or prefix(q,p)for q in allow[:i]),'E_SCHEMA','duplicate, overlapping or shadowed allowed paths')
    nodes=doc.get('nodes');need(type(nodes)is list and len(nodes)==len(seen) and all(type(n)is dict and n.get('kind')=='state' and n.get('channel')in seen and n.get('role_signature')==[] and 'obligation'not in n for n in nodes) and {n['channel']for n in nodes}==seen,'E_SCHEMA','one state role per frame condition; no additional obligations hidden in this profile')
    need(len(canon(doc))<=2*1024*1024,'E_RESOURCE','frame target size bound')
    return doc

def install(original_validate):
    def validate(doc):
        validate_shape(doc)
        plain=copy.deepcopy(doc)
        for c in plain['channels']:c.pop('frame_condition')
        original_validate(plain)
        return doc
    return validate

def get(x,p):
    for k in p:
        if type(x)is dict and type(k)is str and k in x:x=x[k]
        elif type(x)is list and type(k)is int and 0<=k<len(x):x=x[k]
        else:return MISSING
    return x

def witness(v,which,row):
    row[which+'_present']=v is not MISSING
    if v is MISSING:return
    raw=canon(v)
    if len(raw)<=MAX_VALUE:row[which]=v
    else:row[which+'_sha256']=hashlib.sha256(raw).hexdigest();row[which+'_value_bytes']=len(raw);row[which+'_value_omitted']=True

def relation(c,old,new):
    row={'definition':c,'status':'unknown','compared_nodes':0,'allowed_subtrees':0,'violations':[],'omitted_violations':0,'reason':None}
    if old is MISSING:
        row['reason']='declared input observation path absent; frame relation outside observed domain';return row
    unresolved=False
    def conflict(path,kind,a,b):
        if len(row['violations'])>=MAX_VIOLATIONS:row['omitted_violations']+=1;return
        v={'path':path,'kind':kind};witness(a,'before',v);witness(b,'after',v);row['violations'].append(v)
    def walk(a,b,p):
        nonlocal unresolved
        if row['compared_nodes']>=MAX_NODES or len(p)>64:unresolved=True;return
        row['compared_nodes']+=1
        if any(len(q)==len(p)and prefix(q,p)for q in c['allow']):
            row['allowed_subtrees']+=1;return
        if a is MISSING or b is MISSING:
            conflict(p,'unexpected_added_subtree'if a is MISSING else 'preserved_subtree_missing',a,b);return
        if type(a)is not type(b):conflict(p,'preserved_type_changed',a,b);return
        if type(a)is dict:
            for k in sorted(a.keys()|b.keys()):
                walk(a.get(k,MISSING),b.get(k,MISSING),p+[k])
                if unresolved:break
        elif type(a)is list:
            if len(a)!=len(b):
                # Individual allowed item subpaths cannot authorize changing
                # list shape/order; allow the enclosing list explicitly.
                conflict(p,'preserved_list_length_changed',len(a),len(b))
            for i,(x,y)in enumerate(zip(a,b)):
                walk(x,y,p+[i])
                if unresolved:break
        elif a!=b:conflict(p,'preserved_value_changed',a,b)
    walk(old,new,[])
    row['status']='conflict'if row['violations']or row['omitted_violations']else 'unknown'if unresolved else 'observed_match'
    row['reason']='observation comparison resource bound; remaining paths unknown'if unresolved else None
    return row

def observe(target,target_pin,graph,journal,*,program=None,checked=None,source_manifest_sha=None):
    validate_shape(target)
    # Caller has verified exact approved canonical digest. Never use source
    # or observed changes to manufacture a new approved relation.
    digest=sha(target)
    if target_pin is not None:need(target_pin['approved_sha256']==digest and target_pin['target_id']==target['id'] and target_pin['approved_revision']==target['revision'],'E_STALE','selected independent target pin differs')
    pin=graph['program']if graph else program
    ir=graph['checked']['checked_ir_sha256']if graph else (checked or {}).get('checked_ir_sha256')
    law=target['root_def_id']
    info={'schema':'bind.frame-observation-v1','component_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'program':pin,'checked_ir_sha256':ir,'approved_goal_pin':target_pin,'approved_target_sha256':digest,
          'source_manifest_sha256':source_manifest_sha,'journal_sha256':None,'args_sha256':None,'result_sha256':None,
          'entry':law,'status':'unknown','conditions':[],
          'scope':'actual successful pure root input-to-return observed values only; permitted subtrees explicitly independently approved; no claim about intermediate writes, all inputs, arbitrary effects, or automatic source/goal edit'}
    reason=None
    if not graph or not journal:reason='no exact admitted checked flow and actual journal'
    else:
        a=journal['result']['actual'];lock=journal['lock'];args=journal['input']['args']
        need(sha(args)==journal['args_sha256'],'E_PIN','actual argument hash mismatch')
        info.update(journal_sha256=journal['journal_sha256'],args_sha256=journal['args_sha256'],result_sha256=sha(a['value'])if a.get('status')=='returned'and 'value'in a else None,entry=a.get('entry'))
        definitions=[d for d in graph['nodes']if d['kind']=='definition'and d['def_id']==law and d.get('checked_in_scope')]
        if len(definitions)!=1 or a.get('entry')!=law or journal['entry']!=law:reason='selected checked root definition not this actual entry'
        elif definitions[0].get('effect_mask')!=0 or definitions[0].get('exits')!=['value'] or a.get('effect_mask')!=0 or a.get('exits')!=['value'] or a.get('mode')!='interpreted'or journal['input']['scheduler']:reason='frame comparison only admitted pure synchronous single-value root'
        elif a.get('ok')is not True or a.get('status')!='returned'or 'value'not in a or a.get('reason')!='value':reason='normal complete root result not observed'
        else:
            # These are exact ordinary root values, not a trace outline. A
            # truncated interior journal does not erase an actual complete
            # terminal before/after observation; invisible interior writes
            # remain outside this relation.
            ports={p['id']for p in definitions[0]['ports']}
            for ch in target['channels']:
                c=ch['frame_condition'];port=c['before']['port_id']
                if port not in ports:
                    r={'definition':c,'status':'unknown','reason':'before stable port not in current checked root','violations':[],'omitted_violations':0,'compared_nodes':0,'allowed_subtrees':0}
                else:r=relation(c,get(args,[port]+c['before']['path']),get(a['value'],c['after']['path']))
                info['conditions'].append({'id':ch['id'],**r})
    if reason:
        info['conditions']=[{'id':ch['id'],'definition':ch['frame_condition'],'status':'unknown','reason':reason,'compared_nodes':0,'allowed_subtrees':0,'violations':[],'omitted_violations':0}for ch in target['channels']]
    statuses={r['status']for r in info['conditions']}
    info['status']='conflict'if 'conflict'in statuses else 'unknown'if 'unknown'in statuses else 'observed_match'
    return info

def from_collection(directory,manifest_sha,approved,expected_pin,read_json):
    """Reuse the existing caller-pinned exact journal collector and component
    checks. A separately selected goal can retrospectively evaluate an older
    immutable run; this does not imply goal was present during that run."""
    import flow_evidence
    from goal_alignment_view import pinned_file
    p=Path(directory);mp=p/'manifest.json';m=pinned_file(mp,manifest_sha,read_json)
    need(m.get('schema')=='bind.flow-evidence-collection-v1'and m['program']==expected_pin and m['summary']['program']==expected_pin,'E_STALE','actual collection does not match explicit ProgramPin')
    members={};size=0
    for r in m['files']:
        n=r['file'];need(set(r)=={'file','bytes','sha256'}and type(n)is str and Path(n).name==n and n not in members and type(r['bytes'])is int and r['bytes']>=0,'E_PIN','invalid manifest member')
        members[n]=r;size+=r['bytes']
    need(size<=24*1024*1024 and len(members)<=32,'E_RESOURCE','actual collection bound')
    def load(n):
        need(n in members,'E_SCOPE','actual collection missing '+n)
        r=members[n];f=p/n;need(f.stat().st_size==r['bytes'],'E_PIN','actual member size differs')
        return pinned_file(f,r['sha256'],read_json)
    g=load('flow.json');j=load('journal.json');transport=load('run-input.json')
    need(g['program']==expected_pin and g['checked']['program']==expected_pin and g['checked']['checked_ir_sha256']==m['summary']['flow']['checked_ir_sha256'],'E_PIN','actual flow or checked identity differs')
    lock=j['lock'];need(members['run-input.json']['sha256']==lock['raw_program_sha256']and sha(transport)==lock['expected_canonical_sha256'],'E_PIN','actual immutable transport differs')
    if lock['kind']=='checked-ir':
        e=load('checked-input-evidence.json');need(e['program']==expected_pin and sha(e)==lock['authority']['evidence_sha256']and e['checked']['checked_ir_sha256']==g['checked']['checked_ir_sha256'],'E_PIN','actual checked authority envelope differs')
    _,_,_,causal,_,pins=flow_evidence.components()
    ev,_=flow_evidence.load_journal(j,members['journal.json']['sha256'],expected_pin,g['checked'],causal)
    need(ev is not None and ev.run==m['summary']['journal_sha256'],'E_PIN','actual journal identity differs')
    need(j['result']['actual'].get('checked_ir_sha256')==g['checked']['checked_ir_sha256'],'E_PIN','actual run checked IR identity differs')
    result=observe(approved['object'],approved['pin'],g,j,source_manifest_sha=manifest_sha)
    need(flow_evidence.rawsha(mp)==manifest_sha and flow_evidence.verify_components()==pins,'E_PIN','manifest or existing evidence component changed')
    return result
