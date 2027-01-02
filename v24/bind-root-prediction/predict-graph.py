#!/usr/bin/env python3
"""Graph-first prediction request builder: actual current query, no graph writes."""
import argparse,base64,gzip,hashlib,json,os,re,stat,subprocess,sys
from pathlib import Path
BIND_SHA='0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd'
PREDICT_SHA='380ef6c0344d36b6442baf47a693e67c3e1b6d43210549f049f1a799f95e79e4'
ROOT_SHA='300ad5075f7b85ba05320a3e9574b4f96b01f621a330fc5c910e9b7043ca437d'
PATH_SHA='96e0dcef94a749a0465279cb582899b3cbc7f5009ecca9a094d5c2c63e6f45d2'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def need(x,msg,code='E_PREDICTION_INPUT'):
    if not x:raise Refusal(code,msg)
class Refusal(ValueError):
    def __init__(self,code,msg):super().__init__(msg);self.code=code
def capture(p,expected=None,limit=8*1024*1024):
    p=Path(p);need(p.is_absolute()and p.resolve()==p,'exact canonical regular input')
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        a=os.fstat(fd);sig=lambda z:(z.st_dev,z.st_ino,z.st_mode,z.st_nlink,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
        need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and a.st_size<=limit,'bounded regular single-link input')
        with os.fdopen(os.dup(fd),'rb')as f:b=f.read(limit+1)
        need(len(b)==a.st_size and sig(a)==sig(os.fstat(fd))==sig(p.lstat()) and p.resolve()==p and (expected is None or sha(b)==expected),'exact captured stable SHA','E_PIN')
        return b,sig(a)
    finally:os.close(fd)
def j(b):
    def pairs(xs):
        d={}
        for k,v in xs:need(k not in d,'duplicate field');d[k]=v
        return d
    return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(Refusal('E_INPUT','invalid JSON constant')))
def domains(raw):
    # A small independent data-only text format. No expressions, defaults or
    # inferred business semantics; each root parameter must be supplied.
    d={}
    for line in raw.decode('utf-8').splitlines():
        if not line.strip()or line.lstrip().startswith('#'):continue
        fields=line.split(None,2);need(len(fields)==3,'parameter type domain per line')
        k,t,v=fields;need(re.fullmatch('[A-Za-z_][A-Za-z0-9_]*',k) and k not in d,'exact unique root parameter')
        if t=='i64':
            z=v.split();need(len(z)==2 and all(re.fullmatch('-?(0|[1-9][0-9]*)',a)for a in z),'i64 requires explicit min max')
            lo,hi=map(int,z);need(-(1<<63)<=lo<=hi<(1<<63),'explicit closed i64 interval');d[k]={'type':t,'min':lo,'max':hi}
        elif t=='bool':
            need(v in ('both','true','false'),'Bool domain: both/true/false');d[k]={'type':t,'allowed':[False,True]if v=='both'else[v=='true']}
        else:
            need(t=='text','only explicit i64, Bool, or fixed text domain');s=j(v.encode());need(type(s)is str and len(s.encode())<=256,'text must be a fixed JSON-quoted string');d[k]={'type':t,'value':s}
    need(1<=len(d)<=8,'bounded explicit root domain');return d
def main():
    a=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for k in ('bind','locator','local-pin','domain','output','predict','root-solver','path-solver'):a.add_argument('--'+k,type=Path,required=True)
    for k in ('definition','node','domain-sha256'):a.add_argument('--'+k,required=True)
    a.add_argument('--condition',choices=('true','false'),required=True);a.add_argument('--catalog',type=Path);a.add_argument('--checked-ir',type=Path);a.add_argument('--max-control-paths',type=int,choices=(4,8),default=4)
    x=a.parse_args();out=x.output;capture_map={};archive=None;query_identity=None
    try:
        def add(p,digest=None,limit=8*1024*1024):
            z=capture(p,digest,limit);capture_map[p]=(z,limit);return z[0]
        b=x.bind;loc=x.locator;pinfile=x.local_pin
        need(re.fullmatch('[A-Za-z_][A-Za-z0-9_.-]*@[A-Za-z0-9_.-]+::[A-Za-z_][A-Za-z0-9_.]*',x.definition)and re.fullmatch('[NB][1-9][0-9]*',x.node),'explicit stable DefID and NodeID')
        add(b,BIND_SHA);add(x.predict,PREDICT_SHA);add(x.root_solver,ROOT_SHA);add(x.path_solver,PATH_SHA);d=domains(add(x.domain,x.domain_sha256,16384))
        lc=j(add(loc));pin=j(add(pinfile));need(lc['schema']=='bind-local-source-development-locator-v1'and lc['store_id']==pin['store_id'],'exact original normal locator/current Pin','E_PIN')
        policy=loc.parent/'policy.json';db=loc.parent/'program.sqlite';wal=loc.parent/'program.sqlite-wal'
        add(policy,lc['policy_raw_sha256']);add(db,limit=64*1024*1024)
        if os.path.lexists(wal):add(wal,limit=64*1024*1024)
        for p in (x.catalog,x.checked_ir):
            if p is not None:need(p.is_absolute()and p.resolve()==p,'canonical prior evidence path')
        need(out.is_absolute()and out.parent.is_dir()and out.resolve()==out and not os.path.lexists(out) and not any(out.is_relative_to(p.parent)for p in (b,loc,pinfile,x.predict,x.root_solver,x.path_solver,*[p for p in (x.catalog,x.checked_ir)if p is not None])),'fresh external private output')
        out.mkdir(mode=0o700);out_id=out.stat().st_dev,out.stat().st_ino;archive=gzip.open(out/'commands.jsonl.gz','xb',compresslevel=9)
        def watch():
            need(out.resolve()==out and (out.stat().st_dev,out.stat().st_ino)==out_id and all(capture(p,limit=lim)==v for p,(v,lim)in capture_map.items())and (wal in capture_map or not os.path.lexists(wal)),'original tool, evidence, authority or input changed','E_STALE')
        def record(n,raw,err=b'',rc=0,argv=None):
            archive.write(canon({'name':n,'raw_b64':base64.b64encode(raw).decode(),'sha256':sha(raw),'stderr_b64':base64.b64encode(err).decode(),'rc':rc,'argv':list(map(str,argv))if argv else None})+b'\n');archive.flush()
        def run(n,args):
            watch();r=subprocess.run(list(map(str,args)),capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'});record(n,r.stdout,r.stderr,r.returncode,args);watch()
            need(len(r.stdout)<=4*1024*1024 and not r.stderr,'original command refused or invalid response')
            z=j(r.stdout)
            if r.returncode!=0 or z.get('ok')is not True:raise Refusal(z.get('code','E_ORIGINAL_REFUSED'),z.get('error',z.get('message','actual original command refused')))
            return z,r.stdout
        base=[sys.executable,'-B',b,'project','source-local'];flags=['--locator',loc,'--local-pin',pinfile]
        qfile=out/'query.request'
        def query(n,q):
            raw=canon(q);qfile.write_bytes(raw);record(n+'-request',raw)
            z,r=run(n,[*base,'query',*flags,'--request-file',qfile]);need(sha(qfile.read_bytes())==sha(raw)and z['program']==pin,'same actual accepted current Pin','E_STALE');return z,r
        # First consult actual original node lookup. Retired IDs/unknown IDs
        # receive the original error, not a guessed fingerprint or fallback.
        first,_=query('selected-node',{'relation':'node','node_id':x.node,'max_bytes':8192});n=first['node']
        need(n['definition_id']==x.definition and n['node_id']==x.node and n['kind']=='stmt','wrong root/statement identity','E_REFERENCE')
        query_identity={'definition_id':n['definition_id'],'node_id':n['node_id'],'node_sha256':n['node_sha']}
        need(x.catalog is not None and x.checked_ir is not None,'actual original current catalogue and checked IR evidence required')
        cat=j(add(x.catalog));irraw=add(x.checked_ir);ir=j(irraw);ih=sha(canon(ir));need(ih==sha(irraw),'exact canonical checked IR bytes')
        need(cat['ok']and cat['status']=='STATIC_CATALOG_ONLY'and cat['program']==cat['catalog']['program']==pin and cat['catalog']['checked_ir_sha256']==ih and cat['database_write']is False and cat['host_granted']is False and cat['native_admitted']is False,'same current original pure catalogue','E_PIN')
        root=ir['functions'][ir['entry']];need(root['id']==x.definition,'selected definition is actual checked root','E_REFERENCE')
        porttypes={p['id']:p['type']for p in root['ports']};need(set(porttypes)==set(d)and all(v['type']==porttypes[k]for k,v in d.items()),'complete exact root parameter domain')
        nodes,raw= query('current-node-list',{'relation':'node-list','definition_id':x.definition,'max_bytes':65536})
        need(nodes['next_cursor']is None,'full current local node view needed in bounded scope')
        live={a['node_id']:a for a in nodes['nodes']};need(x.node in live and live[x.node]['node_sha']==n['node_sha']and live[x.node]['path']==n['path'],'same selected live root branch','E_STALE')
        path=lambda p:'$/defs/'+x.definition+'/'+('/'.join(str(z).replace('~','~0').replace('/','~1')for z in p))
        # Every declared root call anchor must match real current stable
        # node-list, caller/PC/path/actual checked callee and APP boundary.
        # No historical unvalidated anchor is trusted for this root slice.
        ac=[a for a in cat['catalog']['anchors']if a['caller']==x.definition];fs=ir['functions'];alls=[i for i in root['code']if i['op']=='call']
        need(len(ac)==len(alls),'complete actual root static call anchor set','E_PIN')
        for z in alls:
            f=fs[z['a']]['id'];q=[k for k in ac if k['checked_pc']==z['pc']and k['callee']==f and k['source_path']==z['path']]
            need(len(q)==1,'exact checked root call edge','E_PIN');q=q[0];n0=live.get(q['node_id']);need(n0 is not None and n0['kind']=='expr'and n0['node_sha']==q['node_sha256']and path(n0['path'])==q['source_path']and q['boundary']==('APP'if f.split('::',1)[0]==x.definition.split('::',1)[0]else'LOCKED_LIBRARY'),'current stable call fingerprint/origin differs','E_PIN')
        actual,_=run('current-check',[*base,'check',*flags]);need(actual['program']==pin and actual['core']['checked_ir_sha256']==ih and actual['core']['revision']==pin['revision'],'original live head checked IR differs','E_PIN')
        # Original actual core detached independent check, no user code run.
        att=Path(lc['local_build_attestation']);ad=j(add(att,lc['local_build_attestation_sha256']));core=att.parent/'bind-core'
        add(core,lc['core_sha256'],64*1024*1024);need(ad['core_sha256']==lc['core_sha256']and ad['authority_granted']is False,'actual originally attested pure core','E_PIN')
        check,cr=run('independent-check-ir',[core,'check-ir',x.checked_ir,'--expect-ir-sha',ih,'--revision',pin['revision']]);need(check['checked_ir_sha256']==check['checked_ir_raw_sha256']==ih and check['source_kind']=='checked_ir_only'and check['independent_transport_verified']is True,'actual separate independent checker','E_PIN')
        inputs=out/'inputs';inputs.mkdir(mode=0o700);ns=inputs/'nodes.json';ns.write_bytes(raw);receipt=inputs/'check-ir.stdout';receipt.write_bytes(cr)
        def ref(p):return {'path':str(p),'sha256':sha(capture(p)[0])}
        request={'schema':'bind-root-prediction-v1','target':{'kind':'stable_graph_node',**query_identity,'condition':x.condition=='true'},'program':pin,'root_domain':d,'max_control_paths':x.max_control_paths,'strategy':'auto','evidence':{'ir':ref(x.checked_ir),'independent_receipt':ref(receipt),'catalog':ref(x.catalog),'nodes':ref(ns)},'solvers':{'unique_root_call':ref(x.root_solver),'bounded_paths':ref(x.path_solver)}}
        rf=out/'prediction.request.json';rf.write_bytes(canon(request));record('prediction-request',rf.read_bytes())
        watch();r=subprocess.run([sys.executable,'-B',str(x.predict),'--request',str(rf),'--request-sha256',sha(rf.read_bytes()),'--output',str(out/'prediction')],capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'});record('predict',r.stdout,r.stderr,r.returncode);watch()
        need(not r.stderr and r.returncode in (0,2),'unified predictor failed')
        z=j(r.stdout);need(z['target']['node_id']==query_identity['node_id']and z['target']['node_sha256']==query_identity['node_sha256']and z['program']==pin and z['checked_ir_sha256']==ih and z['approval_granted']is False and z['committed']is False,'predictor exact same current target','E_PIN')
        final,_=query('reconfirm-current-node',{'relation':'node','node_id':x.node,'max_bytes':8192});need(final==first,'original current node changed after prediction','E_STALE');watch()
        result={'ok':z['ok'],'status':z['status'],'schema':'bind-current-graph-prediction-v1','target':z['target'],'program':pin,'actual_current_node_reconfirmed':True,'fresh_independent_check':True,'prediction_report':'prediction/report.json','prediction_stdout_sha256':sha(r.stdout),'unknown_reasons':z['unknown_reasons'],'witnesses':z['witnesses'],'runtime_verified':False,'approval_granted':False,'database_write':False,'committed':False}
        print(canon(result).decode());return r.returncode
    except Exception as e:
        out0={'ok':False,'status':'UNKNOWN','schema':'bind-current-graph-prediction-v1','code':getattr(e,'code','E_INPUT'),'error':str(e),'target':query_identity,'runtime_verified':False,'approval_granted':False,'database_write':False,'committed':False}
        print(canon(out0).decode());return 2
    finally:
        if archive:archive.close()
if __name__=='__main__':raise SystemExit(main())
