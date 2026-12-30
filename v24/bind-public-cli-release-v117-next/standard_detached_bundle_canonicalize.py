"""Explicit old detached pure static Bind bundle -> same canonical standard.
No accepted Store, approval, execution, runtime fallback or implicit migration.
"""
from pathlib import Path
import copy,hashlib,json,os,stat,subprocess,tempfile,re
from flat_profile import canon,sha,need,Error
import standard_bundle_nodes as bn
import standard_large_project as up
import standard_direct_large as direct
from standard_entry import CORE_SHA,STANDARD,NORMATIVE_SHA256
MAX_SOURCE=8*1024*1024
MAX_CHECK_OUTPUT=2*1024*1024

def _identity(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def _rawsha(b):return hashlib.sha256(b).hexdigest()
def _read(path):
    fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb')as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and 0<a.st_size<=MAX_SOURCE,'E_INPUT','bounded regular detached source')
        raw=f.read(MAX_SOURCE+1);b=os.fstat(f.fileno())
    need(len(raw)==a.st_size and _identity(a)==_identity(b)==_identity(path.lstat()),'E_STALE','detached old graph changed during read')
    return raw,_identity(a)
def _parse(raw):
    def pairs(xs):
        d={}
        for k,v in xs:need(k not in d,'E_SCHEMA','duplicate detached source field');d[k]=v
        return d
    def invalid(_):raise Error('E_SCHEMA','nonfinite detached source value')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)
def _check(cli,core,source,wanted_source,root,*,standard=False):
    args=[str(cli),'check','--source',str(source)]
    args+=['--standard',STANDARD]if standard else ['--core',str(core),'--core-sha256',CORE_SHA]
    try:r=subprocess.run(args,capture_output=True,timeout=90,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    except subprocess.TimeoutExpired as e:raise Error('E_TIMEOUT','actual original detached source check timed out')from e
    need(len(r.stdout)<=MAX_CHECK_OUTPUT,'E_RESOURCE','bounded actual check response')
    x=_parse(r.stdout);need(isinstance(x,dict)and type(x.get('ok'))is bool,'E_ENGINE','actual check response')
    if r.returncode or not x['ok']:raise Error(x.get('code','E_ADMISSION'),x.get('error','actual original source check refused'))
    c=x.get('core',{});p=x.get('program',{})
    need(x.get('engine',{}).get('sha256')==CORE_SHA and p.get('source_sha256')==wanted_source and p.get('store_id')is None and p.get('snapshot_sha256')is None and c.get('ok')is True and c.get('entry')==root and c.get('effect_mask')==0 and c.get('requires_atomic')is False and c.get('may_pause')is False and c.get('checked_ir_serializable')is True and c.get('independent_transport_verified')is True and c.get('source_kind')=='bundle_source' and c.get('source_schema')=='bind-bundle-v1' and type(c.get('functions'))is int and isinstance(c.get('checked_ir_sha256'),str)and re.fullmatch('[0-9a-f]{64}',c['checked_ir_sha256']),'E_PIN','actual pure original check/independent IR/entry differs')
    if standard:
        need(x.get('status')=='standard_source_checked_not_business_accepted'and x.get('business_accepted')is False and x.get('workspace_created')is False and x.get('standard',{}).get('id')==STANDARD and x['standard'].get('normative_sha256')==NORMATIVE_SHA256 and x.get('transport_source_sha256')==c.get('source_sha256'),'E_PIN','actual standard read-only preflight evidence differs')
    else:need(c.get('source_sha256')==wanted_source,'E_PIN','actual original detached graph check source differs')
    return c

def project(g):
    # Exact old ordinary bundle only. Original schema/role/host/guard bounds
    # and new strict walker, no source operation introduced here.
    root,origins=up.bn.legacy.eligibility(g);o,d=bn.source_views(g)
    need(all(k=='defs' for k in (v['section']for v in origins.values())),'E_SCOPE','detached pure defined static source only')
    old_positions=bn.locations(d)
    calls=0
    for f,fn in d.items():
        for path,k,x in bn.walk(fn):
            if k=='closure_type' or k=='expr' and x['op']in ('closure','invoke'):raise Error('E_SCOPE','detached canonicalization only static direct calls')
            if k=='expr'and x['op']=='call':calls+=1
    compat={**g,'schema':up.SCHEMA,'types':{},'role_scope':[]}
    o,d=up.views(compat);pr=bn.tp.initial(bn.port_view(d));b=direct.direct_from_wire(compat,pr);w,rev,_=direct.wire_from_direct(b);oo,dd=up.views(w)
    need(set(d)==set(dd)and canon(rev)==canon(pr)and bn.locations(dd)==old_positions,'E_DIFF','exact original identities/semantic positions differ')
    norm=[]
    def walk(x,y,owner,path=()):
        if canon(x)==canon(y):return
        if isinstance(x,dict)and isinstance(y,dict)and set(x)==set(y):
            for k in x:walk(x[k],y[k],owner,path+(k,))
            return
        if isinstance(x,list)and isinstance(y,list)and len(x)==len(y):
            for i,(a,b)in enumerate(zip(x,y)):walk(a,b,owner,path+(i,))
            return
        # Only differently spelled existing static callable targets may
        # change; require exact original source semantic call position.
        need(path and path[-1]=='target' and old_positions.get((owner,path[:-1]))=='expr','E_DIFF','non-target source changed')
        parent=direct.at(d[owner],path[:-1]);need(parent.get('op')=='call' and bn.Q.target_q(o[owner],x)==bn.Q.target_q(oo[owner],y),'E_DIFF','resolved original call target differs')
        norm.append((owner,path,bn.Q.target_q(o[owner],x)))
    for f in d:walk(d[f],dd[f],f)
    back=copy.deepcopy(w);_,dest=up.views(back)
    for f,p,_ in norm:
        x=direct.at(dest[f],p[:-1]);x[p[-1]]=copy.deepcopy(direct.at(d[f],p))
    need(canon(back)==canon(compat)and canon(up.lower(back))==canon(g),'E_DIFF','exact original source/ordered call edge inverse differs')
    # Detached old name labels receive explicit new PortIDs, never claim old
    # Store/NodeIDs or approval. A mapping digest plus canonical output
    # retains exact owner/name/type, order and new identity.
    mapping=[{'definition_id':v['definition_id'],'old_name':v['name'],'new_port_id':i,'display_index':pr['display'][v['definition_id']].index(i),'type_sha256':sha(d[v['definition_id']]['params'][v['name']])}for i,v in sorted(pr['live'].items())]
    need(len(canon(b))+1<=MAX_SOURCE and len(canon(mapping))<=MAX_CHECK_OUTPUT,'E_RESOURCE','bounded canonical source and explicit port mapping')
    return b,root,{'definition_count':len(d),'source_semantic_positions':len(old_positions),'static_call_count':calls,'normalized_same_resolved_call_target_count':len(norm),'target_normalization_sha256':sha(norm),'raw_inverse_source_equal':canon(w)==canon(compat),'inverse_original_source_exact_after_target_spelling_restored':True,'exact_port_mapping_inverse':True,'port_count':len(mapping),'port_mapping_sha256':sha(mapping),'source_position_identity_sha256':sha([[f,list(p),k]for (f,p),k in sorted(old_positions.items(),key=lambda x:(x[0][0],repr(x[0][1])))]),'preexisting_stable_node_ids':False,'derived_transport_source_sha256':sha(up.lower(w))},mapping

def invoke(source,expected,output,*,cli,publish_files):
    source=Path(source).absolute();output=Path(output).absolute();cli=Path(cli).resolve();root_dir=cli.parent.parent
    need(isinstance(expected,str)and re.fullmatch('[0-9a-f]{64}',expected),'E_PIN','explicit raw detached source SHA required')
    need(not os.path.lexists(output)and output.parent.is_dir()and not output.resolve().is_relative_to(root_dir),'E_OUTPUT','new detached output outside installed toolchain required')
    original,state=_read(source);need(_rawsha(original)==expected,'E_PIN','exact detached source bytes differ')
    g=_parse(original);need(canon(g)==original or canon(g)+b'\n'==original,'E_SCHEMA','exact canonical old detached JSON bytes required')
    core=root_dir/'bind-v37-flow-fix/bind-core-flow-fix';need(_rawsha(core.read_bytes())==CORE_SHA,'E_ENGINE','exact original V37 core required')
    cli_sha=_rawsha(cli.read_bytes());b,entry,proof,mapping=project(g);raw=canon(b)
    with tempfile.TemporaryDirectory(prefix='bind-detached-canonical-')as td:
        p=Path(td)/'original.json';p.write_bytes(canon(g));q=Path(td)/'canonical.json';q.write_bytes(raw)
        old=_check(cli,core,p,sha(g),entry);new=_check(cli,core,q,sha(b),entry,standard=True)
    need(old['checked_ir_sha256']==new['checked_ir_sha256'] and old.get('resolved_graph_sha256')==new.get('resolved_graph_sha256') and old['functions']==new['functions'] and new.get('source_sha256')==proof['derived_transport_source_sha256'],'E_DIFF','actual independently checked old and canonical IR or resolved graph differs')
    after,afterstate=_read(source);need(after==original and afterstate==state,'E_STALE','exact detached source changed before publish')
    need(_rawsha(cli.read_bytes())==cli_sha and _rawsha(core.read_bytes())==CORE_SHA,'E_ENGINE','actual exact CLI/core changed before publish')
    publish_files([(output,raw+b'\n')]);return {'ok':True,'status':'detached_canonical_source_prepared_not_committed','source_raw_sha256':expected,'source_sha256':sha(g),'canonical_source_sha256':sha(b),'output':str(output),'checked_ir_sha256':new['checked_ir_sha256'],'resolved_graph_sha256':new['resolved_graph_sha256'],'actual_checked_function_count':new['functions'],'independent_transport_verified':True,'old_source_unchanged':True,'approval_granted':False,'business_accepted':False,'workspace_created':False,'scope':'exact detached pure static source only; no Store, prior authority, approval or implicit migration',**proof,'port_mapping':mapping},0
