#!/usr/bin/env python3
"""Independent typed-exit source build: distinct payloads, exhaustiveness, loader refusal."""
import argparse,copy,hashlib,json,subprocess,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent;B=R/'bind-public-cli-release-v24-next/bind';F=R/'v31-tests/typed-exits'
def invoke(a,fail=None):
    p=subprocess.run(list(map(str,a)),capture_output=True,text=True,timeout=120);x=json.loads(p.stdout)
    if fail:assert p.returncode and not x['ok'] and x['code']==fail,x
    else:assert not p.returncode and x['ok'],x
    return x
def main():
    p=argparse.ArgumentParser();p.add_argument('--typed-core',type=Path,required=True);p.add_argument('--old-collections-core',type=Path);a=p.parse_args()
    c=a.typed_core.resolve();digest=hashlib.sha256(c.read_bytes()).hexdigest();flags=['--core',c,'--core-sha256',digest]
    def run(f,inputs):return invoke([B,'run','--source',F/f,*flags,'--args',json.dumps(inputs)])['core']
    base={'A':5,'B':2};inputs=[({'stock':base,'sku':'A','qty':3},{'case':'Reserved','value':{'sku':'A','remaining':2}}),({'stock':base,'sku':'A','qty':6},{'case':'Insufficient','value':{'sku':'A','requested':6,'available':5}}),({'stock':base,'sku':'X','qty':1},{'case':'Missing','value':'X'}),({'stock':base,'sku':'B','qty':0},{'case':'Invalid','value':0})]
    for x,expect in inputs:
        v=run('decide.json',x);assert v['value']==expect and v['reason']==expect['case'] and v['independent_transport_verified']
    bi={'stock':base,'requests':[{'sku':'A','qty':3},{'sku':'A','qty':3},{'sku':'X','qty':1},{'sku':'B','qty':0}]}
    bv=run('batch.json',bi);expect={'stock':{'type':{'map':'i64'},'entries':{'A':2,'B':2}},'results':[{'reason':'Reserved','sku':'A','qty':2},{'reason':'Insufficient','sku':'A','qty':2},{'reason':'Missing','sku':'X','qty':0},{'reason':'Invalid','sku':'B','qty':0}]}
    assert bv['value']==expect
    for n,err in [('missing-case.json','E_MATCH'),('added-exit-unhandled.json','E_MATCH'),('bad-payload.json','E_TYPE'),('rebound-unknown.json','E_TYPE')]:invoke([B,'check','--source',F/n,*flags],fail=err)
    # Corrupt real checked wire to mismatch a known selected payload with another case.
    tr=invoke([c,'translate',F/'batch.json']);ir=tr['ir'];assert ir['schema']==5
    f=next(x for x in ir['functions'] if x['id']=='decide')
    e=next(x for x in f['code'] if x['op']=='end' and f['exits'][x['a']]=='Reserved');e['a']=f['exits'].index('Missing')
    with tempfile.TemporaryDirectory(prefix='bind-v31-wire-') as t:
        wire=Path(t)/'bad.json';wire.write_text(json.dumps(ir,sort_keys=True,separators=(',',':'),ensure_ascii=False))
        invoke([c,'check-ir',wire],fail='E_IR')
    if a.old_collections_core:
        old=a.old_collections_core.resolve()
        for n in ('legacy-exit.json','legacy-root.json'):
            x=invoke([old,'translate',F/n]);y=invoke([c,'translate',F/n]);assert x['ir']==y['ir']
            for ok in (True,False):
                o=invoke([old,'run',F/n,'--args',json.dumps({'ok':ok})]);v=run(n,{'ok':ok});assert o['value']==v['value'] and o['steps']==v['steps']
    print(json.dumps({'ok':True,'source_core_sha256':digest,'distinct_payload_cases':4,'batch_value':bv['value'],'batch_steps':bv['steps'],'native_not_claimed_by_source_build':True,'static_negatives':['E_MATCH','E_MATCH','E_TYPE','E_TYPE'],'forged_wire':'E_IR','legacy_parity':bool(a.old_collections_core)},sort_keys=True))
if __name__=='__main__':main()
