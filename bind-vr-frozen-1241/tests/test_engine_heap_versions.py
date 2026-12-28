"""Integration: real unified Engine runs the heap/version scenarios."""
import unittest
from time import perf_counter
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from runtime.engine import Engine
from runtime.checker import check
from runtime.heap import Ref,HeapError
from runtime.versioning import VersionStore,VersionError

def c(value):return {'op':'const','value':value}
def r(name):return {'op':'ref','id':name}
def prim(name,*args):return {'op':'prim','name':name,'args':list(args)}
def call(target,**args):return {'op':'call','target':target,'args':[{'port':k,'value':v} for k,v in args.items()]}
def closure(target,**captures):return {'op':'closure','target':target,'captures':[{'port':k,'value':v} for k,v in captures.items()]}
def bind(name,value):return {'op':'bind','target':name,'value':value}
def end(value):return {'op':'end','value':value}
def D(params,returns,*body):return {'params':params,'returns':returns,'body':list(body)}
def graph(entry,defs):return {'schema':1,'entry':entry,'defs':defs}


class IntegratedHeapVersionTests(unittest.TestCase):
    def test_host_and_public_result_cannot_mutate_lexical_snapshot(self):
        source=graph('main',{'main':D({},'any',
            bind('data',c([{'n':1}])),
            bind('done',prim('host_mutate',r('data'))),
            end(r('data')))})
        seen=[]
        def mutate_host(engine,ctx,args):
            args[0][0]['n']=999
            args[0].append({'n':2})
            seen.extend(args[0])
            return True
        custom={'host_mutate':{'arity':1,'params':['any'],'returns':'bool','effect':'external'}}
        e=Engine(source,primitives=custom,hosts={'host_mutate':mutate_host})
        returned=e.call('main',{})
        self.assertEqual(seen,[{'n':999},{'n':2}]) # host really did mutate its copy
        self.assertEqual(returned,[{'n':1}]) # borrowed lexical snapshot unaffected
        returned[0]['n']=123
        self.assertEqual(e.result(e.last_context)['value'],[{'n':1}])
        e.release_result(e.last_context)
        self.assertEqual(e.collect()['live'],0)

    def test_5000_prior_roots_and_children_plus_5000_new_version_roots(self):
        # Old roots call a shared helper *after* version update as well as
        # before; that explicitly exercises inheritance, not just new roots.
        source=graph('root',{
            'root':D({'x':'i64'},'i64',end(call('add',x=r('x')))),
            'add':D({'x':'i64'},'i64',end(prim('add',r('x'),c(1))))})
        s=VersionStore(source,validator=check)
        e=Engine(s,budget=2_000_000)
        start=perf_counter()
        old=[e.submit('root',{'x':0}) for _ in range(5000)]
        e.run(max_steps=5000)
        self.assertTrue(e.contexts)
        self.assertEqual(s.current,1)
        new_version=s.bind(['defs','add','body',0,'value','args',1,'value'],2,expected_version=1)
        new=[e.submit('root',{'x':0}) for _ in range(5000)]
        self.assertEqual(s.collect()['reclaimed'],0)
        e.run()
        one=[e.result(cid) for cid in old];two=[e.result(cid) for cid in new]
        for rows,version,val in ((one,1,1),(two,new_version,2)):
            self.assertEqual(len(rows),5000)
            self.assertTrue(all(row['status']=='returned' and row['version']==version and row['value']==val for row in rows))
        self.assertEqual(sum(row['value'] for row in one+two),15000)
        # Both root and child activations must obey acquired versions.
        self.assertEqual(e.metrics['calls'],20000)
        # Child activations need not retain a user-facing receipt after their
        # value is delivered. The real admission count plus every root output
        # establishes nested execution without requiring leaked child rows.
        self.assertFalse(e.contexts)
        for cid in list(e.outcomes):e.release_result(cid)
        swept=e.collect()
        self.assertEqual(swept['live'],0)
        self.assertEqual(swept['versions']['removed'],[1])
        print(f'actual unified Engine 5k+5k: sum=15000, activations=20000, elapsed={perf_counter()-start:.3f}s, heap/version reclaimed={swept}')

    def test_returned_self_callback_survives_creator_and_holds_old_version(self):
        source=graph('make', {
            'alloc':D({'initial':'any'},{'cell':'any'},end(prim('alloc',r('initial')))),
            'make':D({},'any',
                bind('box',call('alloc',initial=c(None))),
                bind('cb',closure('callback',box=r('box'))),
                bind('writeResult',prim('write',r('box'),r('cb'))),
                end(r('cb'))),
            'callback':D({'box':{'cell':'any'}},'any',end(prim('read',r('box')))),
        })
        s=VersionStore(source,validator=check);e=Engine(s)
        made=e.submit('make',{});e.run()
        row=e.result(made);self.assertEqual(row['status'],'returned')
        ref=row['value'];self.assertIs(type(ref),Ref)
        # Actual runtime-created closure captures a cell containing itself.
        self.assertEqual(e.call(ref,{}),ref)
        old_result=e.last_context
        new=s.bind(['defs','callback','body',0,'value'],c('new'),expected_version=1)
        self.assertEqual(e.call(ref,{}),ref)
        old_again=e.last_context
        self.assertEqual(e.result(old_again)['version'],1)
        self.assertEqual(e.collect()['versions']['reclaimed'],0)
        self.assertEqual(e.heap.version(ref),1)
        fresh=e.call('make',{});fresh_id=e.last_context
        self.assertEqual(e.call(fresh,{}),'new')
        self.assertEqual(e.result(e.last_context)['version'],new)
        for cid in list(e.outcomes):e.release_result(cid)
        gc=e.collect();self.assertEqual(gc['live'],0);self.assertEqual(gc['versions']['removed'],[1])
        self.assertFalse(e.heap.alive(ref))

    def test_engine_cancellation_drops_recursive_contexts_not_independent_root(self):
        recursive_result=prim('add',c(1),call('recur',n=prim('sub',r('n'),c(1))))
        source=graph('recur',{'recur':D({'n':'i64'},'i64',{
            'op':'activate','mode':'once','cond':prim('lt',r('n'),c(1)),
            'body':[end(c(0))],
            'else':[end(recursive_result)]})})
        e=Engine(source,budget=100_000)
        first=e.submit('recur',{'n':25});other=e.submit('recur',{'n':7})
        for _ in range(1000):
            e.run(max_steps=1)
            descendants=[ctx.id for ctx in e.contexts.values() if ctx.root==first and ctx.parent is not None]
            if descendants:break
        self.assertTrue(descendants)
        self.assertTrue(e.cancel(descendants[-1]))
        e.run()
        self.assertNotEqual(e.result(first)['status'],'returned')
        self.assertEqual(e.result(other)['value'],7)
        self.assertEqual(e.result(other)['status'],'returned')
        for cid in list(e.outcomes):e.release_result(cid)
        self.assertEqual(e.collect()['live'],0)

    def test_engine_shared_capture_one_closure_reclaimed_other_survives(self):
        source=graph('make',{
            'make':D({},'any',bind('shared',c(10)),end({'op':'record','fields':{
                'read':closure('get',shared=r('shared')),
                'write':closure('set',shared=r('shared'))}})),
            'get':D({'shared':'i64'},'i64',end(r('shared'))),
            'set':D({'shared':'i64','value':'i64'},'i64',bind('shared',r('value')),end(r('shared'))),
        })
        e=Engine(source)
        result=e.call('make',{});creator=e.last_context
        reader,writer=result['read'],result['write']
        self.assertEqual(e.heap.get(reader)['captures']['shared'],e.heap.get(writer)['captures']['shared'])
        shared=e.heap.get(reader)['captures']['shared']
        self.assertEqual(e.call(reader,{}),10)
        self.assertEqual(e.call(writer,{'value':20}),20)
        self.assertEqual(e.call(reader,{}),20)
        guard=e.heap.add_root(reader)
        # The original creator result owned both closures. Only the reader
        # is exported as a remaining host root; Python still holds writer.
        for cid in list(e.outcomes):e.release_result(cid)
        e.collect()
        self.assertTrue(e.heap.alive(reader) and e.heap.alive(shared))
        self.assertFalse(e.heap.alive(writer))
        self.assertEqual(e.call(reader,{}),20)
        guard.close()
        for cid in list(e.outcomes):e.release_result(cid)
        self.assertEqual(e.collect()['live'],0)

    def test_explicit_layout_migration_uses_ordinary_checked_graph(self):
        old_type={'record':{'x':'i64'}}
        new_type={'record':{'x':'i64','y':'i64'}}
        source=graph('main',{
            'main':D({'state':old_type},'i64',end(prim('get',r('state'),c('x')))),
            'upgrade':D({'old':old_type},new_type,end({'op':'record','fields':{
                'x':prim('get',r('old'),c('x')),'y':c(2)}}))
        })
        s=VersionStore(source,validator=check);e=Engine(s)
        old_data={'x':3}
        # The adapter is an ordinary checked Bind structure (no special
        # migration opcode/runtime business transform).
        converted=e.call('upgrade',{'old':old_data})
        self.assertEqual(converted,{'x':3,'y':2})
        old=e.submit('main',{'state':old_data})
        replacement=D({'state':new_type},'i64',end(prim('add',prim('get',r('state'),c('x')),prim('get',r('state'),c('y')))))
        from runtime.versioning import VersionError
        with self.assertRaises(VersionError):
            s.bind(['defs','main'],replacement,expected_version=1)
        self.assertEqual(s.current,1)
        approvals=[]
        def approved(old_graph,new_graph,issues):
            # Explicit admission, detached data produced by the checked
            # adapter. No old live data cell is modified or rebound.
            approvals.extend(issues)
            return converted=={'x':3,'y':2}
        v=s.bind(['defs','main'],replacement,expected_version=1,migration=approved)
        self.assertEqual(approvals,['defs/main/params'])
        new=e.submit('main',{'state':converted});e.run()
        self.assertEqual(e.result(old)['value'],3); self.assertEqual(e.result(old)['version'],1)
        self.assertEqual(e.result(new)['value'],5); self.assertEqual(e.result(new)['version'],v)
        self.assertEqual(old_data,{'x':3})
        for cid in list(e.outcomes):e.release_result(cid)
        self.assertEqual(e.collect()['live'],0)

    def test_stable_cli_and_engine_error_codes(self):
        source=graph('main',{'main':D({'x':'i64'},'any',end(r('x')))})
        e=Engine(source)
        with self.assertRaises(VersionError) as failure:
            e.submit('main',{'x':1},version=99999)
        self.assertEqual(failure.exception.code,'E_VERSION')
        stale=e.heap.allocate('closure',{})
        e.heap.collect()
        with self.assertRaises(HeapError) as failure:
            e.call(stale,{})
        self.assertEqual(failure.exception.code,'E_HEAP')
        with tempfile.TemporaryDirectory() as temp:
            inp=Path(temp)/'graph.json';out=Path(temp)/'new.json'
            inp.write_text(json.dumps(source))
            result=subprocess.run([sys.executable,'-m','runtime.cli','bind',str(inp),
                '--path',json.dumps(['defs','main','params','x']),
                '--value',json.dumps('any'),'--output',str(out)],
                cwd=Path(__file__).resolve().parents[1],capture_output=True,text=True,timeout=20)
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(json.loads(result.stderr)['code'],'E_VERSION')
            self.assertFalse(out.exists())


if __name__=='__main__':unittest.main()
