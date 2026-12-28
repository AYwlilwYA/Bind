"""Incremental v1.1 compiled execution: exact VM/AOT differential.

The native SDK transaction savepoint API is distinct from language atomic
syntax. Verify that a checked helper shares the enclosing transaction and
that invalid nested language atomic is rejected before either backend runs.
"""
import copy
import hashlib
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from test_aot import ROOT, BIN, cli
import test_async_aot as old_aot
from test_async_aot import enc, const, ref, prim, bind, end


def call(target,**args):return {'op':'call','target':target,'args':[{'port':port,'value':value} for port,value in args.items()]}
def fn(params,result,body):return {'params':params,'returns':result,'body':body}


def helper_definitions():
    return {
        'transfer_helper':fn({'delta':'i64'},'i64',[
            bind('source',prim('cell_read',const('from'))),
            bind('dest',prim('cell_read',const('to'))),
            bind('w1',prim('cell_write',const('from'),prim('sub',ref('source'),ref('delta')))),
            bind('w2',prim('cell_write',const('to'),prim('add',ref('dest'),ref('delta')))),
            end(prim('add',prim('cell_read',const('from')),prim('cell_read',const('to'))))]),
        'outer':fn({'bad':'bool'},'i64',[
            {'op':'atomic','body':[
                bind('first',call('transfer_helper',delta=const(2))),
                bind('second',call('transfer_helper',delta=const(3))),
                {'op':'activate','mode':'once','cond':ref('bad'),'body':[bind('trap',prim('div',const(1),const(0)))],'else':[]},
            ]},end(ref('second'))]),
    }


class V11AtomicAOT(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='bind-v11-atomic-aot-');cls.addClassCleanup(cls.tmp.cleanup)
        cls.dir=Path(cls.tmp.name);cls.source=cls.dir/'tx.json';cls.elf=cls.dir/'tx'
        cls.graph={'schema':1,'entry':'outer','defs':helper_definitions()}
        cls.source.write_text(enc(cls.graph));old_aot.AsyncAOT.compile(cls.source,cls.elf)

    def compare(self,**kwargs):return old_aot.AsyncAOT().compare(self.source,self.elf,**kwargs)

    def test_helper_writes_are_outer_transaction_only(self):
        initial={'from':9,'to':1}
        good=self.compare(args={'bad':False},cells=initial,revision=71,quantum=128)
        self.assertEqual(good['value'],10)
        self.assertEqual(good['cells'],{'from':4,'to':6})
        self.assertEqual(len(good['commits']),1)
        self.assertEqual(good['commits'][0]['writes'],{'from':1,'to':1})
        self.assertEqual(good['commits'][0]['reads'],{'from':0,'to':0})
        self.assertEqual(good['commits'][0]['version'],71)
        bad=self.compare(args={'bad':True},cells=initial,revision=71,quantum=128)
        self.assertEqual(bad['code'],'E_DIV_ZERO')
        self.assertEqual(bad['cells'],initial);self.assertEqual(bad['commits'],[])
        # Helper cannot initiate shared write outside the transaction.
        options=['--entry','transfer_helper','--args','{"delta":1}','--cells',enc(initial)]
        direct_vm=cli([BIN,'run',self.source,'--scheduler',*options])
        direct_aot=cli([self.elf,*options])
        self.assertEqual((direct_vm.get('code'),direct_vm.get('path'),direct_vm.get('steps')),
                         (direct_aot.get('code'),direct_aot.get('path'),direct_aot.get('steps')))
        self.assertEqual(direct_aot['code'],'E_ATOMIC')
        self.assertEqual(direct_aot['steps'],0)

    def test_nested_language_atomic_is_checked_not_implicitly_published(self):
        graph=copy.deepcopy(self.graph)
        outer=graph['defs']['outer']['body'][0]
        outer['body']=[{'op':'atomic','body':outer['body']}]
        source=self.dir/'nested-invalid.json';source.write_text(enc(graph))
        elf=self.dir/'nested-invalid'
        for command in ([BIN,'check',source],[BIN,'run',source,'--scheduler','--args','{"bad":false}'],
                        [BIN,'compile',source,elf,'--scheduler']):
            result=cli(command)
            self.assertEqual(result['code'],'E_ATOMIC');self.assertFalse(elf.exists())

    def test_compiled_helper_uses_native_continuation(self):
        syms=subprocess.check_output(['nm','-C',self.elf],text=True)
        self.assertIn('bind_resume_fn_',syms);self.assertNotIn('VM::Impl::step()',syms)
        self.assertNotIn('bind::lower(',syms)


class V11CallbackAOT(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='bind-v11-callback-aot-');cls.addClassCleanup(cls.tmp.cleanup)
        cls.dir=Path(cls.tmp.name);cls.source=ROOT/'examples'/'native_callback.json';cls.elf=cls.dir/'callback'
        assert cls.source.is_file(),'shared actual C callback graph required'
        result=cli([BIN,'compile',cls.source,cls.elf,'--scheduler','--source-root',ROOT],timeout=240)
        assert result['ok'] and result['mode']=='native_async_aot' and result['format']=='ELF',result
        cls.event_digest=hashlib.sha256((ROOT/'build'/'event_provider.o').read_bytes()).hexdigest()
        cls.c_digest=hashlib.sha256((ROOT/'build'/'c_provider.o').read_bytes()).hexdigest()
        assert result['trusted_event_provider_sha256']==cls.event_digest,result
        assert result['trusted_c_provider_sha256']==cls.c_digest,result

    def pair(self,args,*,grant=True,opts=(),entry=None):
        options=['--args',enc(args),'--revision',73,*opts]
        if entry:options+=['--entry',entry]
        if grant:options+=['--allow-callback','builtin-c.i64']
        vm=cli([BIN,'run',self.source,'--scheduler','--max-frames',256,*options])
        native=cli([self.elf,*options])
        for field in ('ok','code','path','value','outcome','events','late_events','commits','cells','callback'):
            self.assertEqual(native.get(field),vm.get(field),(field,native.get(field),vm.get(field)))
        if 'execution' in native:
            excluded={'native_regions','max_native_region_ticks','quantum'}
            self.assertEqual({k:v for k,v in native['execution'].items() if k not in excluded},
                             {k:v for k,v in vm['execution'].items() if k not in excluded})
            self.assertGreater(native['execution']['native_regions'],0)
            self.assertEqual(native['compiled_evidence']['ticks'],native['execution']['steps'])
            self.assertEqual(native['callback_provider']['object_sha256'],self.event_digest)
            self.assertEqual(native['callback_provider']['granted'],grant)
        else:
            self.assertEqual(native.get('steps'),vm.get('steps'))
        return native

    def test_untrusted_or_ordinary_c_grant_cannot_activate_callback(self):
        args={'input':7,'timeout':8}
        for extras in ([],['--allow-host','builtin-c']):
            r=self.pair(args,grant=False,opts=extras)
            self.assertEqual(r['code'],'E_FFI_DENIED');self.assertNotIn('value',r)
            self.assertEqual(r.get('events',[]),[])
            failure=r['callback']['last_failure'];self.assertEqual(failure['code'],'E_FFI_DENIED')
            self.assertEqual(failure['import'],'event.request');self.assertEqual(failure['revision'],73)
            self.assertTrue(failure['path'].startswith('$/defs/main/'));self.assertGreater(failure['steps'],0)

    def test_actual_c_callback_native_resumption(self):
        r=self.pair({'input':7,'timeout':8})
        self.assertEqual(r['value'],{'status':'event','value':21})
        self.assertEqual(r['outcome']['version'],73)
        self.assertEqual(r['outcome']['time'],4)
        self.assertEqual(r['callback']['issued'],1);self.assertEqual(r['callback']['accepted'],1)
        self.assertEqual(r['callback']['delivered'],1)
        self.assertEqual(r['callback']['live'],0);self.assertEqual(r['callback']['pending'],0)
        for x in (-13,0,3074457345618258602):
            actual=self.pair({'input':x,'timeout':8})
            self.assertEqual(actual['value'],{'status':'event','value':x*3})
            self.assertEqual(actual['callback']['delivered'],1)
        syms=subprocess.check_output(['nm','-C',self.elf],text=True)
        self.assertIn('bind_resume_fn_',syms);self.assertNotIn('VM::Impl::step()',syms)
        self.assertNotIn('bind::lower(',syms)
        header=subprocess.check_output(['readelf','-h',self.elf],text=True)
        self.assertIn('ELF64',header)
        for path in (ROOT/'build'/'event_provider.o',BIN,self.elf):
            machine_symbols=subprocess.check_output(['nm','-C',path],text=True)
            self.assertIn('bind_builtin_event_request_i64',machine_symbols)
            self.assertIn('thrd_create',machine_symbols);self.assertIn('thrd_join',machine_symbols)
        # The C provider's thread entry calls the typed sink indirectly;
        # it has no external linker relocation. Compare its actual emitted
        # instructions across the exact object, translated CLI and native ELF.
        def entry_bytes(path):
            assembly=subprocess.check_output(['objdump','-d','--disassemble=publish_work',path],text=True)
            code=b''.join(bytes.fromhex(m.group(1))for line in assembly.splitlines()
                          if (m:=re.match(r'\s*[0-9a-f]+:\s*((?:[0-9a-f]{2}\s+)+)',line)))
            self.assertGreater(len(code),16);return code
        self.assertEqual(entry_bytes(ROOT/'build'/'event_provider.o'),entry_bytes(BIN))
        self.assertEqual(entry_bytes(ROOT/'build'/'event_provider.o'),entry_bytes(self.elf))

    def test_callback_is_bound_to_inner_context_not_outer_wait(self):
        r=self.pair({'input':7,'timeout':8},entry='cross')
        self.assertEqual(r['value'],{'inner':{'status':'event','value':21},'outer':{'status':'timeout','value':None}})
        self.assertEqual(r['outcome']['time'],5)
        self.assertEqual(r['callback']['delivered'],1)
        self.assertEqual(r['callback']['live'],0);self.assertEqual(r['callback']['pending'],0)

    def test_reserved_event_host_post_forgery_rejected(self):
        fake=enc([{'event':'@callback/builtin-c.i64','value':999,'delay':0}])
        r=self.pair({'input':7,'timeout':8},opts=['--post',fake])
        self.assertFalse(r['ok']);self.assertEqual(r['code'],'E_CAPABILITY')
        self.assertNotIn('value',r)

    def test_deadline_cancel_and_invalid_input(self):
        expired=self.pair({'input':7,'timeout':1})
        self.assertEqual(expired['value'],{'status':'timeout','value':None})
        self.assertEqual(expired['outcome']['time'],1)
        self.assertEqual(expired['callback']['accepted'],1);self.assertEqual(expired['callback']['delivered'],0)
        self.assertEqual(expired['callback']['dropped'],1);self.assertEqual(expired['callback']['live'],0)
        self.assertEqual(expired['callback']['revocations'],1)
        cancelled=self.pair({'input':7,'timeout':8},opts=['--cancel',enc([{'delay':2}])])
        self.assertEqual(cancelled['code'],'E_CANCELLED')
        self.assertEqual(cancelled['outcome']['status'],'cancelled')
        self.assertNotIn('value',cancelled)
        self.assertEqual(cancelled['callback']['accepted'],1);self.assertEqual(cancelled['callback']['delivered'],0)
        self.assertEqual(cancelled['callback']['dropped'],1);self.assertEqual(cancelled['callback']['live'],0)
        self.assertEqual(cancelled['callback']['revocations'],1)
        malformed=self.pair({'input':True,'timeout':8})
        self.assertEqual(malformed['code'],'E_TYPE')
        self.assertEqual(malformed.get('steps'),0)
        overflow=self.pair({'input':2**63-1,'timeout':8})
        self.assertFalse(overflow['ok']);self.assertEqual(overflow['code'],'E_OVERFLOW');self.assertNotIn('value',overflow)
        self.assertEqual(overflow['callback']['delivered'],0)
        failure=overflow['callback']['last_failure'];self.assertEqual(failure['code'],'E_OVERFLOW')
        self.assertEqual(failure['import'],'event.request');self.assertTrue(failure['path'].startswith('$/defs/main/'))

    def test_callback_effect_and_origin_cannot_be_forged_in_graph(self):
        original=json.loads(self.source.read_text())
        import_id=next(key for key,value in original['imports'].items() if value['package']=='BindEvent')
        for label,body,expected in (
            ('atomic',[{'op':'atomic','body':[bind('issued',call(import_id,input=const(7)))]},end(const(1))],'E_ATOMIC'),
            ('origin',[{'op':'emit','event':'@callback/builtin-c.i64','value':const(999)},end(const(1))],'E_CAPABILITY')):
            graph={'schema':1,'entry':'main','imports':original['imports'],'defs':{'main':fn({},'i64',body)}}
            source=self.dir/(label+'.json');source.write_text(enc(graph));elf=self.dir/(label+'.elf')
            checked=cli([BIN,'check',source]);compiled=cli([BIN,'compile',source,elf,'--scheduler'])
            self.assertEqual(checked['code'],expected);self.assertEqual(compiled['code'],expected)
            self.assertEqual(checked['path'],compiled['path']);self.assertFalse(elf.exists())

    def test_event_provider_missing_or_tampered_fails_closed(self):
        with tempfile.TemporaryDirectory(prefix='bind-v11-event-unpinned-') as d:
            root=Path(d);(root/'build').mkdir();(root/'src').mkdir();(root/'include').mkdir()
            (root/'build'/'c_provider.o').write_bytes((ROOT/'build'/'c_provider.o').read_bytes())
            original=(ROOT/'build'/'event_provider.o').read_bytes()
            for data in (None,original+b'\0'):
                if data is not None:(root/'build'/'event_provider.o').write_bytes(data)
                elf=root/'bad'
                r=cli([BIN,'compile',self.source,elf,'--scheduler','--source-root',root])
                self.assertEqual(r['code'],'E_BUILD');self.assertFalse(elf.exists())
                self.assertIn('event_provider.o',r['message'])


if __name__=='__main__':unittest.main()
