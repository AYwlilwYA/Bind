"""Real native artifact tests, using the same checked Bind JSON as the VM.

If the frozen Python reference is available, independently run its unchanged
CLI as a third oracle. Step counts are compared only within the shared native
IR, since Python AST dispatch has different accounting.
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/'build'/'bind'
GRAPH=ROOT/'examples'/'aot_sync.json'
REFERENCE=ROOT.parent/'bind-vr-frozen-1241'


def cli(command,*,cwd=None,timeout=180):
    p=subprocess.run([str(x) for x in command],cwd=cwd,capture_output=True,text=True,timeout=timeout)
    try: outcome=json.loads(p.stdout)
    except ValueError as exc: raise AssertionError((p.returncode,p.stdout,p.stderr)) from exc
    assert p.returncode==(0 if outcome['ok'] else 1),(p.returncode,outcome,p.stderr)
    return outcome


def arguments(mode,a=0,b=0):return json.dumps({'mode':mode,'a':a,'b':b,'label':'😀é'},ensure_ascii=False)


class NativeAOT(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='bind-aot-test-');cls.addClassCleanup(cls.temp.cleanup)
        cls.artifact=Path(cls.temp.name)/'native'
        assert BIN.exists(),'run make before AOT tests'
        compiled=cli([BIN,'compile',GRAPH,cls.artifact,'--source-root',ROOT])
        assert compiled['ok'] and compiled['format']=='ELF',compiled

    def compare(self, mode,a=0,b=0,*,budget=None,frames=None,python=True):
        args=arguments(mode,a,b)
        vm_command=[BIN,'run',GRAPH,'--args',args]
        native_command=[self.artifact,args]
        if budget is not None:
            vm_command+=['--budget',budget];native_command+=[budget]
        if frames is not None: vm_command+=['--max-frames',frames]
        vm=cli(vm_command);native=cli(native_command)
        self.assertEqual(native['ok'],vm['ok'])
        self.assertEqual(native['steps'],vm['steps'])
        if vm['ok']:
            self.assertEqual(native['value'],vm['value'])
            self.assertIs(type(native['value']),type(vm['value']))
            self.assertEqual(native['peak_frames'],vm['peak_frames'])
            self.assertEqual(native['mode'],'native_aot')
            self.assertGreaterEqual(native['timing_ns']['load_args'],0)
            self.assertGreaterEqual(native['timing_ns']['execute'],0)
        else:
            self.assertEqual((native['code'],native['path']),(vm['code'],vm['path']))
        if python and budget is None and frames is None and REFERENCE.is_dir():
            reference=cli([sys.executable,'-m','runtime.cli','run',GRAPH,'--args',args],cwd=REFERENCE)
            self.assertEqual(reference['ok'],vm['ok'])
            if vm['ok']:
                self.assertEqual(vm['value'],reference['outcome']['value'])
            else:
                self.assertEqual(vm['code'],reference['outcome']['error']['code'])
        return native

    def test_three_backends_common_sync_graph(self):
        fixtures=[
            (0,-7,3,-2),(1,10,0,3628800),
            (2,7,9,{'flag':True,'items':[7,3,9],'label':'😀é 世界','length':2,'null':None}),
            (3,6,4,[10,13]),(4,100,0,{'rebuilt':True,'total':4950}),
            (6,50,0,0),(7,0,0,False),(8,6,11,11),(9,7,2,5),
            (10,0,0,{'reason':'ok','value':5}),(10,1,0,{'reason':'no','value':6}),(99,0,0,None),
        ]
        for mode,a,b,expected in fixtures:
            with self.subTest(mode=mode,a=a,b=b):self.assertEqual(self.compare(mode,a,b)['value'],expected)
        for mode,a,b,code in [(0,1,0,'E_DIV_ZERO'),(0,-2**63,-1,'E_OVERFLOW'),
                              (1,21,0,'E_OVERFLOW'),(5,2**63-1,1,'E_OVERFLOW')]:
            with self.subTest(mode=mode,a=a,b=b):self.assertEqual(self.compare(mode,a,b)['code'],code)

    def test_same_budget_and_explicit_native_stack_limit(self):
        full=self.compare(3,6,4,python=False)
        for budget in (1,7,full['steps']-1):
            self.assertEqual(self.compare(3,6,4,budget=budget,python=False)['code'],'E_BUDGET')
        self.assertEqual(self.compare(3,6,4,budget=full['steps'],python=False)['value'],[10,13])
        # Root plus countdown frames: n=254 fits 256; n=255 does not.
        self.assertEqual(self.compare(6,254,frames=256,python=False)['value'],0)
        self.assertEqual(self.compare(6,255,frames=256,python=False)['code'],'E_DEPTH')
        # The explicit-stack VM may allow greater depths than native C++ stack.
        self.assertEqual(cli([BIN,'run',GRAPH,'--args',arguments(6,255)])['value'],0)

    def test_actual_machine_code_not_vm_and_no_overwrite(self):
        header=subprocess.check_output(['readelf','-h',self.artifact],text=True)
        self.assertIn('ELF64',header)
        symbols=subprocess.check_output(['nm','-C',self.artifact],text=True)
        self.assertIn('bind_aot_fn_',symbols)
        self.assertNotIn('bind::VM::',symbols)
        self.assertNotIn('bind::lower(',symbols)
        disassembly=subprocess.check_output(['objdump','-d','-C',self.artifact],text=True)
        self.assertIn('bind_aot_fn_',disassembly)
        self.assertIn('call',disassembly)
        before=self.artifact.stat().st_size
        rejected=cli([BIN,'compile',GRAPH,self.artifact,'--source-root',ROOT])
        self.assertFalse(rejected['ok']);self.assertEqual(self.artifact.stat().st_size,before)
        # Synthetic bad compiler receipts, derived from the real ELF above.
        # A mock compiler can return 0 while emitting a wrong architecture or
        # an ET_DYN object with no entry. Neither may be installed as native.
        raw=self.artifact.read_bytes();endian='little' if raw[5]==1 else 'big'
        wrong=bytearray(raw);wrong[18:20]=(0).to_bytes(2,endian)
        no_entry=bytearray(raw);no_entry[24:24+(8 if raw[4]==2 else 4)]=b'\0'*(8 if raw[4]==2 else 4)
        for label,data in (('wrong-machine',wrong),('zero-entry',no_entry)):
            blob=Path(self.temp.name)/f'{label}.elf';blob.write_bytes(data)
            mock=Path(self.temp.name)/f'{label}.compiler'
            mock.write_text('#!/usr/bin/env python3\nimport sys,shutil,os\n'
                            f'out=sys.argv[sys.argv.index("-o")+1]\nshutil.copyfile({str(blob)!r},out)\nos.chmod(out,0o755)\n')
            mock.chmod(0o755)
            dest=Path(self.temp.name)/f'{label}.out'
            result=cli([BIN,'compile',GRAPH,dest,'--source-root',ROOT,'--cc',mock])
            self.assertFalse(result['ok']);self.assertEqual(result['code'],'E_BUILD');self.assertFalse(dest.exists())

    def test_scheduler_source_is_explicitly_unsupported(self):
        graph={'schema':1,'entry':'m','defs':{'m':{'params':{},'returns':'any','body':[
            {'op':'wait','event':'e','target':'r','timeout':{'op':'const','value':1}},
            {'op':'end','value':{'op':'ref','id':'r'}},
        ]}}}
        p=Path(self.temp.name)/'async.json';p.write_text(json.dumps(graph))
        result=cli([BIN,'compile',p,Path(self.temp.name)/'not-built','--source-root',ROOT])
        self.assertFalse(result['ok']); self.assertEqual(result['code'],'E_UNSUPPORTED')
        self.assertFalse((Path(self.temp.name)/'not-built').exists())
        self.assertIn('/body/0',result['path'])

    def test_wrong_external_type_rejected_even_though_native(self):
        args=json.dumps({'mode':9,'a':True,'b':2,'label':'x'})
        native=cli([self.artifact,args]);vm=cli([BIN,'run',GRAPH,'--args',args])
        self.assertFalse(native['ok']);self.assertEqual(native['code'],'E_TYPE')
        self.assertEqual((native['code'],native['path'],native['steps']),(vm['code'],vm['path'],vm['steps']))

    def test_generic_entry_runtime_type_bindings_and_rejection(self):
        g={'schema':1,'entry':'pair','defs':{'pair':{'params':{'a':'T','b':'T'},'type_params':['T'],
            'returns':'T','body':[{'op':'end','value':{'op':'ref','id':'a'}}]}}}
        path=Path(self.temp.name)/'generic-entry.json';path.write_text(json.dumps(g))
        elf=Path(self.temp.name)/'generic-entry';self.assertTrue(cli([BIN,'compile',path,elf,'--source-root',ROOT])['ok'])
        for args,expected in (({'a':7,'b':3},7),({'a':'hello','b':'world'},'hello'),({'a':1,'b':True},None)):
            encoded=json.dumps(args);vm=cli([BIN,'run',path,'--args',encoded]);native=cli([elf,encoded])
            self.assertEqual(vm['ok'],native['ok']);self.assertEqual(vm['steps'],native['steps'])
            if expected is not None:self.assertEqual(native['value'],expected);self.assertEqual(vm['value'],expected)
            else:self.assertEqual((native['code'],native['path']),(vm['code'],vm['path']));self.assertEqual(native['code'],'E_TYPE')

    def test_actual_frozen_legacy_closures(self):
        graph=REFERENCE/'examples'/'legacy_closures.json'
        if not graph.is_file():self.skipTest('frozen VR source not available')
        # This is the unchanged frozen graph, not a rewritten closure fixture.
        elf=Path(self.temp.name)/'legacy-closures';self.assertTrue(cli([BIN,'compile',graph,elf,'--source-root',ROOT])['ok'])
        native=cli([elf,'{}']);vm=cli([BIN,'run',graph,'--args','{}'])
        reference=cli([sys.executable,'-m','runtime.cli','run',graph,'--args','{}'],cwd=REFERENCE)
        self.assertEqual(native['value'],{'before':16,'after':26})
        self.assertEqual(native['value'],vm['value']);self.assertEqual(native['value'],reference['outcome']['value'])
        self.assertEqual(native['steps'],vm['steps'])


if __name__=='__main__': unittest.main()
