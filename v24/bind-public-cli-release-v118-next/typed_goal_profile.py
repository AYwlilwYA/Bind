"""Opt-in authoring validation. Existing independent GoalStore persists and
HMAC-approves the exact original document, not the structural projection."""
import copy
from experiments.object_view import need
PROFILE='bind.typed-match-leaf-selector-v1'
REL={'typed_return_to_match','typed_return_to_port','typed_match_to_port'}
def id_(x):return type(x)is str and 0<len(x.encode())<=512 and '\0'not in x
def path(p):return type(p)is list and len(p)<=8 and all(id_(k)for k in p)
def source_path(s):return id_(s)and s.startswith('$/defs/')
def selector(c):
    s=c.get('typed_match_leaf');need(type(s)is dict and s.get('schema')==PROFILE and id_(s.get('def_id')),'E_SCHEMA','explicit typed match leaf selector required')
    k=s.get('kind');extra={'return_payload':{'case'},'match_payload':{'case','source_path'},'activation_input':{'port_id','caller_def_id','source_path'},'result':set()}.get(k)
    need(extra is not None and set(s)=={'schema','kind','def_id','value_path'}|extra and path(s['value_path']),'E_SCHEMA','invalid typed-match selector fields')
    need(c['path']==['runtime',c['id']]and c['cardinality']in ('one','sequence')and c['role_paths']==[]and 'match_by'not in c and not c.get('open_channel',False),'E_SCHEMA','typed selector needs exact closed ordered channel')
    if k=='return_payload':need(id_(s['case'])and c['endpoint']=={'def_id':s['def_id'],'kind':'return','exit':s['case']},'E_SCHEMA','typed return selector must name stable exit')
    elif k=='match_payload':need(id_(s['case'])and source_path(s['source_path'])and c['endpoint']is None,'E_SCHEMA','match selector requires explicit case and checked source path')
    elif k=='activation_input':need(id_(s['port_id'])and id_(s['caller_def_id'])and source_path(s['source_path'])and not s['value_path']and c['endpoint']=={'def_id':s['def_id'],'kind':'input_port','port_id':s['port_id']},'E_SCHEMA','consumer selector requires exact caller path and stable complete port')
    else:need(not s['value_path']and c['endpoint']is None,'E_SCHEMA','root result selector must select whole result')
    return s
def validate_common(doc):
    need(isinstance(doc,dict)and type(doc.get('channels'))is list and 1<=len(doc['channels'])<=128 and type(doc.get('cases'))is list,'E_SCHEMA','typed target channel/case tables required')
    ch={c['id']:selector(c)for c in doc['channels']};need(len(ch)==len(doc['channels'])and all(s['def_id']==doc['root_def_id']for s in ch.values()if s['kind']=='result'),'E_SCHEMA','duplicate channel or wrong result root')
    need(doc['edges']==[] and all(n.get('kind')in ('input','output','state','event')and n.get('channel')in ch for n in doc['nodes']),'E_SCHEMA','typed finite profile admits observation roles only; all required relations must select exact finite occurrences')
    for case in doc['cases']:
        need(set(case['observations'])==set(ch)and all(type(rows)is list for rows in case['observations'].values())and sum(map(len,case['observations'].values()))<=4096 and len(case['edges'])<=1024,'E_SCHEMA','all closed channels need finite explicit observations')
        occ={o['id']:ch[c]for c,rows in case['observations'].items()for o in rows}
        for c in doc['channels']:
            if c['cardinality']=='one':need(len(case['observations'][c['id']])==1,'E_SCHEMA','one channel must specify exactly one expected occurrence')
        for e in case['edges']:
            k=e['kind'];need(k in REL,'E_SCHEMA','only explicit typed payload relation admitted')
            a,b=occ.get(e['from']),occ.get(e['to']);need(a and b,'E_SCHEMA','relation occurrence missing')
            expected={'typed_return_to_match':('return_payload','match_payload'),'typed_return_to_port':('return_payload','activation_input'),'typed_match_to_port':('match_payload','activation_input')}[k]
            need((a['kind'],b['kind'])==expected,'E_SCHEMA','typed payload relation endpoints differ')
            if k=='typed_return_to_match':need(a['case']==b['case']and a['value_path']==b['value_path'],'E_SCHEMA','typed match must retain exact case and payload field path')
            # actual port consumption is the whole selected field or payload,
            # never a guessed relation between equal numbers.
    return doc
def install(original_validate):
    def validate(doc):
        validate_common(doc);san=copy.deepcopy(doc)
        for c in san['channels']:c.pop('typed_match_leaf')
        for case in san['cases']:
            for e in case['edges']:e['kind']='observed_order'
        original_validate(san);return doc
    return validate
