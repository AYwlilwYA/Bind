"""Explicit compatibility adapter around exact existing Bind 0.1 standard CLI.
This command does not approve a policy, create a Store, or execute source C.
"""
import argparse,hashlib,json,os,sys,subprocess
from pathlib import Path

PINS={'clang_meta.py':'48e73315a01c91d9784a01d1e4214d7207b354f3157f8e45c3052858d41a4697',
      'structured_switch.py':'05a27f2ac2a901489449ab6cb0cef4463b44adf2bfe81eb0390eafa91e375e57',
      'direct_translation_candidate.py':'1378c7c0149a4f1781533c9b468ab185611653cff2f4728b3a9b7745dd8dc769'}
def sha(b):return hashlib.sha256(b).hexdigest()
def can(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def regular(p,maxbytes):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<=maxbytes,'exact bounded regular input')
    return p.read_bytes()
def readjson(b):
    def pairs(xs):
        d={}
        for k,v in xs:
            need(k not in d,'duplicate JSON key');d[k]=v
        return d
    return json.loads(b,object_pairs_hook=pairs)
def check(cli,path,value):
    r=subprocess.run([cli,'check','--standard','bind-0.1','--source',path],capture_output=True,timeout=60)
    x=readjson(r.stdout)
    need(r.returncode==0 and x.get('ok') is True and x.get('status')=='standard_source_checked_not_business_accepted'
         and x.get('program',{}).get('source_sha256')==sha(can(value)) and x.get('business_accepted') is False
         and x.get('workspace_created') is False and x.get('core',{}).get('independent_transport_verified') is True,
         'actual ordinary standard preflight refused')
    return x
def publish(out, files):
    need(out.parent.is_dir() and not os.path.lexists(out),'new output directory required')
    out.mkdir()
    made=[]
    try:
        for name,b in files.items():
            f=out/name
            with f.open('xb') as handle:made.append(f);handle.write(b)
    except BaseException:
        for f in made:f.unlink()
        out.rmdir();raise
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('direction',choices=['import','export'])
    for x in ('kit','cli','source','output'):p.add_argument('--'+x,type=Path,required=True)
    for x in ('contract','origin','base'):p.add_argument('--'+x,type=Path)
    for x in ('package','version','expect-origin-sha'):p.add_argument('--'+x)
    return run(p.parse_args())
def run(a):
    root=a.kit.resolve();cli=a.cli.resolve();need(cli.parent.parent==root and cli.name=='bind' and cli.is_file(),'actual selected kit CLI')
    frontend=root/'bind-c-structured-control-project-v113'
    for name,hash_ in PINS.items():
        f=(cli.parent if name=='direct_translation_candidate.py' else frontend)/name
        need(sha(regular(f,256*1024))==hash_,'exact existing semantic frontend/helper differs: '+name)
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(frontend),str(cli.parent)]
    import byte_transform as B
    import direct_translation_candidate as D
    from tempfile import TemporaryDirectory
    out=a.output.absolute();need(out.parent.is_dir() and not os.path.lexists(out),'new output directory')
    if a.direction=='import':
        need(a.contract and a.package and a.version and not any((a.origin,a.base,a.expect_origin_sha)),'explicit source contract and fixed package identity')
        before=B.contract(a.source,a.contract)
        wire,i=B.import_source(a.source,a.contract,a.package,a.version)
        s,reg,w2,aliases=D.initial(wire);need(wire==w2 and not aliases,'exact actual constructor inverse')
        w2,rr,labels=D.decode(s);need(w2==wire and rr==reg,'exact stable port registry inverse')
        D.restore_with_registry(wire,reg,labels,s['retired_fields'],s)
        with TemporaryDirectory(prefix='bind-byte-transform-source-check-') as td:
            path=Path(td)/'source.json';path.write_bytes(can(s));receipt=check(cli,path,s)
        need(B.contract(a.source,a.contract)==before,'inputs changed')
        o={'schema':'bind-c-byte-transform-standard-origin-v1','identity':i,'canonical_source_sha256':sha(can(s)),
           'wire_sha256':sha(can(wire)),'registry_sha256':sha(can(reg)),'labels_sha256':sha(can(labels)),
           'original_c_sha256':sha(before[0]),'original_contract_sha256':sha(before[1]),
           'checked_ir_sha256':receipt['core']['checked_ir_sha256']}
        files={'source.json':can(s),'origin.json':can(o),'check.json':can(receipt)}
    else:
        need(a.origin and a.base and a.expect_origin_sha and not any((a.contract,a.package,a.version)),'explicit pinned original identity/source')
        raw=regular(a.source,512*1024);old=regular(a.base,512*1024);origin=regular(a.origin,32*1024)
        o=readjson(origin);s=readjson(raw);base=readjson(old)
        need(sha(can(o))==a.expect_origin_sha and o['schema']=='bind-c-byte-transform-standard-origin-v1'
             and sha(can(base))==o['canonical_source_sha256'],'exact source origin lock')
        prev,pr,pl=D.decode(base);wire,reg,labels=D.decode(s)
        need(sha(can(prev))==o['wire_sha256'] and sha(can(pr))==o['registry_sha256'] and sha(can(pl))==o['labels_sha256']
             and reg==pr and labels==pl and s['retired_fields']==base['retired_fields'],'exact stable original registry/authority')
        receipt=check(cli,a.source,s)
        c,w=B.emit_and_reimport(wire,o['identity'])
        D.restore_with_registry(wire,reg,labels,s['retired_fields'],s)
        need(regular(a.source,512*1024)==raw and regular(a.base,512*1024)==old and regular(a.origin,32*1024)==origin,'input changed')
        files={'generated.c':c,'contract.json':w,'check.json':can(receipt),'receipt.json':can({
            'ok':True,'source_sha256':sha(can(s)),'actual_independent_AST_reimport_exact':True,
            'actual_stable_PortID_reimport_exact':True,'business_accepted':False,'foreign_source_executed':False})}
    publish(out,files)
    return {'ok':True,'business_accepted':False,'workspace_created':False,'foreign_source_executed':False,
            'files':{n:sha(b) for n,b in files.items()}}
if __name__=='__main__':
    try:print(can(main()).decode())
    except Exception as e:
        print(can({'ok':False,'code':getattr(e,'code','E_C_SCOPE'),'error':str(e),'published':False}).decode())
        raise SystemExit(1)
