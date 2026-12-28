"""Actual independent ELF with generated native continuations, no VM decoder.
Compared on same checked graph/input with translated scheduler, plus frozen VR
for business values/time/status. A larger quantum is a different schedule.
"""
import json
import hashlib
import re
from pathlib import Path
import subprocess
import tempfile
import unittest
from test_aot import ROOT, BIN, REFERENCE, cli


def enc(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'))
def const(value):return {'op':'const','value':value}
def ref(name):return {'op':'ref','id':name}
def prim(name,*args):return {'op':'prim','name':name,'args':list(args)}
def bind(target,value):return {'op':'bind','target':target,'value':value}
def end(value):return {'op':'end','value':value}


class AsyncAOT(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='bind-async-aot-test-')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.directory=Path(cls.temp.name)
        cls.wave=REFERENCE/'examples'/'composite_tasks.json'
        if not cls.wave.is_file():raise unittest.SkipTest('frozen composite graph unavailable')
        cls.wave_elf=cls.directory/'wave'
        cls.compile(cls.wave,cls.wave_elf)
        # The independent graph computes a loop, then waits, emits and resumes
        # into a checked native arithmetic trap or a successful result.
        cls.wait=cls.directory/'wait.json';cls.wait_elf=cls.directory/'wait'
        graph={'schema':1,'entry':'main','defs':{
            'main':{'params':{'n':'i64','divisor':'i64'},'returns':'any','body':[
                bind('i',const(0)),bind('sum',const(0)),
                {'op':'activate','mode':'keep','cond':prim('lt',ref('i'),ref('n')),'body':[
                    bind('sum',prim('add',ref('sum'),ref('i'))),bind('i',prim('add',ref('i'),const(1)))], 'else':[]},
                {'op':'wait','event':'incoming','target':'received','timeout':const(3)},
                {'op':'emit','event':'out','value':ref('received')},
                end({'op':'record','fields':{'received':ref('received'),'result':prim('div',ref('sum'),ref('divisor'))}})
            ]},
            'MultiExit':{'params':{'flag':'bool'},'returns':'i64','exits':['ok','no'],'body':[
                {'op':'activate','mode':'once','cond':ref('flag'),'body':[{'op':'end','value':const(5),'reason':'ok'}],
                 'else':[{'op':'end','value':const(6),'reason':'no'}]}]},
            'Unportable':{'params':{},'returns':'any','body':[end(prim('alloc',const(1)))]},
            # A single transaction touches two objects; subsequent trap must
            # not silently commit either. Successful path commits both.
            'Transfer':{'params':{'bad':'bool'},'returns':'i64','body':[
                {'op':'atomic','body':[
                    bind('source',prim('cell_read',const('from'))),
                    bind('dest',prim('cell_read',const('to'))),
                    bind('w1',prim('cell_write',const('from'),prim('sub',ref('source'),const(1)))),
                    bind('w2',prim('cell_write',const('to'),prim('add',ref('dest'),const(1)))),
                    {'op':'activate','mode':'once','cond':ref('bad'),'body':[bind('fail',prim('div',const(1),const(0)))],'else':[]}
                ]},end(const(1))]}
        }}
        cls.wait.write_text(enc(graph));cls.compile(cls.wait,cls.wait_elf)

    @classmethod
    def compile(cls,source,output):
        r=cli([BIN,'compile',source,output,'--scheduler','--source-root',ROOT],timeout=240)
        if not r['ok']:raise AssertionError(r)
        assert r['mode']=='native_async_aot' and r['format']=='ELF',r
        assert r['trusted_c_provider_sha256']==hashlib.sha256((ROOT/'build'/'c_provider.o').read_bytes()).hexdigest(),r

    def compare(self,graph,elf,args,*,cells=None,posts=None,cancel=None,quantum=1,revision=1,budget=None,entry=None):
        common=['--args',enc(args),'--cells',enc(cells or {}),'--post',enc(posts or []),'--quantum',quantum,'--revision',revision]
        if budget is not None:common+=['--budget',budget]
        if entry:common+=['--entry',entry]
        if cancel:common+=['--cancel',enc(cancel)]
        vm=cli([BIN,'run',graph,'--scheduler','--max-frames','256',*common]);aot=cli([elf,*common]);
        self.assertEqual(aot['mode'],'native_async_aot')
        for field in ('ok','value','code','outcome','events','late_events','commits','cells'):
            self.assertEqual(aot.get(field),vm.get(field),(field,aot.get(field),vm.get(field)))
        # Scheduler counters attributable only to compiler method differ;
        # schedule-visible counters and exact native instruction accounting do not.
        unrelated={'native_regions','max_native_region_ticks','quantum'}
        self.assertEqual({k:v for k,v in aot['execution'].items() if k not in unrelated},
                         {k:v for k,v in vm['execution'].items() if k not in unrelated})
        ev=aot['compiled_evidence'];self.assertGreater(ev['entries'],0)
        self.assertEqual(ev['ticks'],aot['execution']['steps'])
        self.assertLessEqual(ev['max_region_steps'],quantum)
        return aot

    def test_elf_contains_native_continuations_not_interpreter(self):
        header=subprocess.check_output(['readelf','-h',self.wave_elf],text=True)
        self.assertIn('ELF64',header)
        symbols=subprocess.check_output(['nm','-C',self.wave_elf],text=True)
        self.assertIn('bind_resume_fn_',symbols)
        self.assertNotIn('VM::Impl::step()',symbols)
        self.assertNotIn('bind::lower(',symbols)
        disassembly=subprocess.check_output(['objdump','-d',self.wave_elf],text=True)
        self.assertIn('bind_resume_fn_',disassembly)
        # No runtime bytes containing checked IR op decoder. Native symbols
        # include the shared frame kernel; this is expected, not VM fallback.

    def test_wait_timeout_priority_emit_and_trap(self):
        for posts,expected in [([],{'status':'timeout','value':None}),
                ([{'event':'incoming','value':41,'delay':2}],{'status':'event','value':41}),
                ([{'event':'incoming','value':42,'delay':3,'priority':5}],{'status':'event','value':42}),
                ([{'event':'incoming','value':43,'delay':3,'priority':15}],{'status':'timeout','value':None})]:
            with self.subTest(posts=posts):
                r=self.compare(self.wait,self.wait_elf,{'n':100,'divisor':1},posts=posts)
                self.assertEqual(r['value'],{'received':expected,'result':4950})
                self.assertEqual(r['events'][0]['value'],expected)
        bad=self.compare(self.wait,self.wait_elf,{'n':10,'divisor':0})
        self.assertEqual(bad['code'],'E_DIV_ZERO')
        restricted=self.compare(self.wait,self.wait_elf,{'n':100,'divisor':1},budget=30)
        self.assertEqual(restricted['code'],'E_BUDGET')

    def test_multiple_instructions_per_generated_region(self):
        args={'n':80,'divisor':2};post=[{'event':'incoming','value':1,'delay':1}]
        fine=self.compare(self.wait,self.wait_elf,args,posts=post)
        wide=self.compare(self.wait,self.wait_elf,args,posts=post,quantum=128)
        self.assertEqual(fine['value'],wide['value']);self.assertEqual(fine['execution']['steps'],wide['execution']['steps'])
        self.assertEqual(fine['compiled_evidence']['max_region_steps'],1)
        self.assertGreaterEqual(wide['compiled_evidence']['max_region_steps'],100)
        self.assertLess(wide['compiled_evidence']['entries'],fine['compiled_evidence']['entries']//8)

    def test_shared_cross_cell_atomic_rollback_and_commit(self):
        for bad in (False,True):
            with self.subTest(bad=bad):
                r=self.compare(self.wait,self.wait_elf,{'bad':bad},cells={'from':4,'to':8},entry='Transfer')
                self.assertEqual(r['ok'],not bad)
                self.assertEqual(r['cells'],{'from':4,'to':8} if bad else {'from':3,'to':9})
                self.assertEqual(len(r['commits']),0 if bad else 1)
                if bad:self.assertEqual(r['code'],'E_DIV_ZERO')
                else:self.assertEqual(r['commits'][0]['writes'],{'from':1,'to':1})

    def test_dynamic_registration_cancel_and_pinned_revision(self):
        args={'ids':list(range(1,8)),'initial':10,'counter':'count','workers':3,'pending':12,'cancel_mod':3,'append_event':True}
        r=self.compare(self.wave,self.wave_elf,args,cells={'count':0},posts=[{'event':'append','value':[8,9],'delay':1}],revision=77)
        self.assertTrue(r['ok']);self.assertEqual(len(r['value']),9)
        self.assertEqual(r['outcome']['version'],77)
        self.assertEqual([x['status'] for x in r['value']],['cancelled' if i%3==0 else 'returned' for i in range(1,10)])
        self.assertEqual(r['cells'],{'count':6})
        self.assertEqual(len(r['commits']),6)
        self.assertTrue(all(x['version']==77 for x in r['commits']+r['value']))
        self.assertEqual(sorted(x['writes']['count'] for x in r['commits']),list(range(1,7)))
        # A wider explicit schedule creates real overlapping transaction
        # read sets; native continuation checkpoint restore must re-enter
        # checked native blocks, not replay a VM decoder.
        wide=self.compare(self.wave,self.wave_elf,args,cells={'count':0},posts=[{'event':'append','value':[8,9],'delay':1}],revision=77,quantum=128)
        self.assertEqual(wide['cells'],{'count':6})
        self.assertGreater(max(c['attempts'] for c in wide['commits']),1)
        self.assertEqual([(x['status'],x['value']) for x in wide['value']],[(x['status'],x['value']) for x in r['value']])
        # Original Python graph confirms business result (opaque context ids
        # and AST instruction counts are not compared to native IR).
        from test_scheduler_differential import python_ref
        py=python_ref(self.wave,args,{'count':0},[{'event':'append','value':[8,9],'delay':1}])
        self.assertEqual(py['cells'],r['cells'])
        self.assertEqual([(x['status'],x['value']) for x in py['outcome']['value']],[(x['status'],x['value']) for x in r['value']])

    def test_args_file_transport_and_duplicate_rejection(self):
        # Large JSON transports need not fit the OS argument-string size.
        source=self.directory/'arguments.json';source.write_text(enc({'n':10,'divisor':1}))
        result=cli([self.wait_elf,'--args-file',source]);self.assertEqual(result['value']['result'],45)
        bad=cli([self.wait_elf,'--args-file',source,'--args','{}']);self.assertEqual(bad['code'],'E_INPUT')

    def test_transport_multiexit_and_unportable_ref(self):
        for flag,reason,value in [(True,'ok',5),(False,'no',6)]:
            r=self.compare(self.wait,self.wait_elf,{'flag':flag},entry='MultiExit')
            self.assertEqual(r['outcome']['value'],value)
            self.assertEqual(r['value'],{'reason':reason,'value':value})
        # The runtime can return a local reference internally. The portable
        # JSON boundary must reject, after attempting the final transport,
        # without emitting any prefix of an otherwise successful receipt.
        bad=cli([self.wait_elf,'--entry','Unportable'])
        self.assertEqual(bad['code'],'E_TYPE');self.assertFalse(bad['ok'])
        self.assertNotIn('outcome',bad)

    def test_cancel_root_and_late_event(self):
        r=self.compare(self.wait,self.wait_elf,{'n':4,'divisor':1},cancel=[{'delay':1}],posts=[{'event':'incoming','value':8,'delay':2}])
        self.assertFalse(r['ok']);self.assertEqual(r['code'],'E_CANCELLED')
        self.assertEqual(r['outcome']['status'],'cancelled');self.assertEqual(r['events'],[])
        self.assertEqual(len(r['late_events']),1)

class ForeignAsyncAOT(unittest.TestCase):
    def test_actual_c_provider_grant_and_capability_boundaries(self):
        source=ROOT/'examples'/'bindc_demo.json'
        self.assertTrue(source.is_file(),'actual C provider graph required')
        with tempfile.TemporaryDirectory(prefix='bind-async-foreign-') as directory:
            executable=Path(directory)/'ffi'
            AsyncAOT.compile(source,executable)
            denied=cli([executable]);self.assertFalse(denied['ok'])
            vm_denied=cli([BIN,'run',source,'--scheduler','--max-frames',256]);self.assertFalse(vm_denied['ok'])
            self.assertEqual(denied['code'],vm_denied['code'])
            # The new callback-only grant cannot accidentally authorize an
            # unrelated synchronous C function capability.
            callback_only=cli([executable,'--allow-callback','builtin-c.i64'])
            self.assertEqual(callback_only['code'],'E_FFI_DENIED')
            granted=cli([executable,'--allow-host','builtin-c']);translated=cli([BIN,'run',source,'--scheduler','--max-frames',256,'--allow-host','builtin-c'])
            expected={'sum':42,'pair':{'x':12,'y':5,'enabled':True},'reversed':[128,17,255,0],'counter':15}
            self.assertEqual(granted['value'],expected);self.assertEqual(translated['value'],expected)
            self.assertEqual(granted['outcome'],translated['outcome'])
            self.assertEqual(granted['compiled_evidence']['ticks'],translated['execution']['steps'])
            digest=hashlib.sha256((ROOT/'build'/'c_provider.o').read_bytes()).hexdigest()
            self.assertEqual(granted['provider'],{'package':'BindC','version':'1','abi':'bind-c-v1','object_sha256':digest,'granted':True})
            self.assertEqual(denied['provider']['object_sha256'],digest)
            self.assertFalse(denied['provider']['granted'])
            symbols=subprocess.check_output(['nm','-C',executable],text=True)
            self.assertIn('bind_builtin_c_v1',symbols)
            # This small checked i64 adapter has only function-local
            # control and no external relocation. Its instruction bytes can
            # be compared directly, independent of the ELF load address.
            def adapter_bytes(path):
                assembly=subprocess.check_output(['objdump','-d','--disassemble=add_adapter',path],text=True)
                data=b''.join(bytes.fromhex(m.group(1)) for line in assembly.splitlines()
                              if (m:=re.match(r'\s*[0-9a-f]+:\s*((?:[0-9a-f]{2}\s+)+)',line)))
                self.assertGreater(len(data),16)
                return data
            machine=adapter_bytes(ROOT/'build'/'c_provider.o')
            self.assertEqual(adapter_bytes(BIN),machine)
            self.assertEqual(adapter_bytes(executable),machine)
            self.assertIn('bind_resume_fn_',symbols);self.assertNotIn('VM::Impl::step()',symbols)

    def test_missing_or_altered_provider_object_fails_closed(self):
        source=ROOT/'examples'/'bindc_demo.json'
        trusted=(ROOT/'build'/'c_provider.o').read_bytes()
        with tempfile.TemporaryDirectory(prefix='bind-unpinned-provider-') as directory:
            other=Path(directory);(other/'build').mkdir();(other/'src').mkdir();(other/'include').mkdir()
            for payload in (None,trusted+b'\0'):
                if payload is not None:(other/'build'/'c_provider.o').write_bytes(payload)
                output=other/'untrusted'
                r=cli([BIN,'compile',source,output,'--scheduler','--source-root',other])
                self.assertEqual(r['code'],'E_BUILD');self.assertFalse(output.exists())


if __name__=='__main__':unittest.main()
