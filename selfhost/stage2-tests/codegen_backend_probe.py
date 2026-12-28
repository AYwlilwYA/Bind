"""Probe real generated Bind-codegen ELF, not a Python compiler.

Input public IR fixture is a checked describe(Program) descriptor. The separate
trusted loader is the admission gate; this script deliberately also feeds
malformed IR directly to the generator to verify its own structural defenses.
It never lowers source or emits a target: target C++ comes from the native
Bind compiler graph, and only the generic C++ compiler links its output.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--elf',required=True,type=Path)
    p.add_argument('--verify',required=True,type=Path)
    p.add_argument('--public-ir',required=True,type=Path)
    p.add_argument('--runtime-object-dir',required=True,type=Path)
    args=p.parse_args();elf=args.elf.resolve();verify=args.verify.resolve()
    good=json.loads(args.public_ir.read_text());failures=0
    (ROOT/'.codegen-tmp').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='backend-probe-',dir=ROOT/'.codegen-tmp') as d:
        temp=Path(d);irfile=temp/'ir.json';argfile=temp/'args.json'
        def execute(ir):
            irfile.write_text(json.dumps(ir,ensure_ascii=False,separators=(',',':')))
            argfile.write_text(json.dumps({'ir':ir},ensure_ascii=False,separators=(',',':')))
            result=subprocess.run([str(elf),'--args-file',str(argfile),'100000000'],capture_output=True,text=True,timeout=120)
            r=json.loads(result.stdout);assert result.returncode==0 and r['ok'],(result.returncode,r)
            return r['value'],r['steps']
        def gate(ir):
            irfile.write_text(json.dumps(ir,ensure_ascii=False,separators=(',',':')))
            result=subprocess.run([str(verify),str(irfile)],capture_output=True,text=True,timeout=30)
            out=json.loads(result.stdout);assert result.returncode==int(not out['ok'])
            return out
        def mutate(label,expected,change,*,generator=True):
            nonlocal failures
            ir=copy.deepcopy(good);change(ir)
            checked=gate(ir);result={} if not generator else execute(ir)[0]
            passed=(not checked['ok'])and (not generator or (result.get('ok') is False and result.get('code')==expected))
            failures+=not passed
            print(json.dumps({'case':label,'passed':passed,'trusted_loader':checked,'codegen':result if generator else 'not admitted by trusted loader'}),flush=True)
        def first(ir):return ir['functions'][0]['code']
        def call(ir):return next(row for f in ir['functions']for row in f['code']if row['op']=='call')
        mutate('unknown-schema','E_IR',lambda ir:ir.update(schema=2))
        mutate('foreign-import','E_UNSUPPORTED',lambda ir:ir.update(imports=[{}]))
        mutate('effect-mask','E_UNSUPPORTED',lambda ir:ir['functions'][0].update(effect_mask=1))
        mutate('generic','E_UNSUPPORTED',lambda ir:ir['functions'][0].update(type_params=['T']))
        mutate('unknown-op','E_IR',lambda ir:first(ir)[0].update(op='discard_everything'))
        mutate('scheduler-op','E_UNSUPPORTED',lambda ir:first(ir)[0].update(op='wait'))
        mutate('unknown-primitive','E_IR',lambda ir:next(x for x in first(ir)if x['op']=='prim').update(primitive='unknown'))
        mutate('primitive-ordinal','E_IR',lambda ir:next(x for x in first(ir)if x['op']=='prim').update(a=1))
        mutate('stable-call-edge','E_IR',lambda ir:call(ir).update(edges=[99]))
        mutate('invalid-branch','E_IR',lambda ir:first(ir)[0].update(op='jump',a=999999,b=0))
        mutate('reachable-underflow','E_IR',lambda ir:first(ir)[0].update(op='pop',a=0,b=0))
        def residue(ir):
            body=first(ir);body.insert(-1,{'a':0,'b':0,'op':'const','path':'$/extra','pc':0,'literal':123})
            for j,x in enumerate(body):x['pc']=j
        mutate('end-residual-stack','E_IR',residue)
        def incompatible_join(ir):
            def row(pc,op,a=0,**more):return {'pc':pc,'op':op,'a':a,'b':0,'path':f'$/merge/{pc}',**more}
            ir['functions'][0]['code']=[row(0,'const',literal=True),row(1,'jump_false',4),row(2,'const',literal=1),row(3,'jump',5),row(4,'jump',5),row(5,'end')]
        mutate('incompatible-control-stack','E_IR',incompatible_join)
        def unbound(ir):ir['functions'][0]['locals'].append('never-bound');first(ir)[0]['a']=1
        mutate('definite-local-admission','E_IR',unbound,generator=False)
        mutate('typed-IR-admission','E_TYPE',lambda ir:first(ir)[1].update(literal=True),generator=False)
        # Strings containing C++ syntax, control chars and UTF8 are data only.
        literal='\"); static_assert(false); //\\u0000\n\x00\x7f\t你好😀??/'
        weird={'schema':1,'entry':0,'imports':[],'functions':[{'id':'odd"name','index':0,'ports':[],'locals':[],'returns':'text','exits':['value'],'type_params':[],'effect_mask':0,'requires_atomic':False,'may_pause':False,'code':[{'pc':0,'op':'const','a':0,'b':0,'path':'$/odd\n"path','literal':literal},{'pc':1,'op':'end','a':0,'b':0,'path':'$/end'}]}]}
        checked=gate(weird);product,steps=execute(weird)
        assert checked['ok'] and product['ok'],(checked,product)
        out=temp/'generated.cpp';out.write_text(product['source']);binary=temp/'generated.elf'
        env={**os.environ,'TMPDIR':str(temp)}
        subprocess.run(['g++','-std=c++20','-O0','-pipe','-pthread','-I'+str(ROOT/'include'),str(out),*[str(args.runtime_object_dir.resolve()/(n+'.o'))for n in ('json','heap','value_ops')],'-o',str(binary)],env=env,check=True,timeout=110)
        receipt=json.loads(subprocess.check_output([str(binary),'{}'],text=True));symbols=subprocess.check_output(['nm','-C',str(binary)],text=True)
        passed=receipt['ok'] and receipt['value']==literal and 'bind_selfhost_fn_' in symbols and 'bind::VM::' not in symbols and 'bind::lower(' not in symbols
        failures+=not passed
        print(json.dumps({'case':'data-only-C++-literal','passed':passed,'loader':checked,'generator_steps':steps,'native_receipt':receipt,'source_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'elf_sha256':hashlib.sha256(binary.read_bytes()).hexdigest()}),flush=True)
    return int(failures!=0)

if __name__=='__main__':raise SystemExit(main())
