"""Logical heap and version transaction tests. Real tables, no gc.collect()."""
import unittest
import copy
import threading
import tracemalloc
from unittest.mock import patch
from runtime.heap import Heap,HeapError
from runtime.versioning import VersionStore,VersionError,content_hash


def graph():
    return {'schema':1,'entry':'add','defs':{
        'add':{'params':{'x':'i64'},'returns':'i64','body':[{'op':'return','value':1}]},
        'other':{'params':{},'returns':'i64','body':[{'op':'return','value':99}]},
    }}


class HeapTests(unittest.TestCase):
    def test_internal_view_cow_cached_edges_and_old_snapshot_version_lease(self):
        versions=VersionStore(graph());h=Heap()
        first=versions.pin()
        old=h.allocate('closure',{'definition':'add'},version=first)
        first.close()
        versions.bind(['defs','add','body',0,'value'],2,expected_version=1)
        new=h.allocate('cell',10)
        input_value=[{'edges':[old,old]}]
        cell,cell_root=h.allocate_rooted('cell',input_value)
        input_value[0]['edges'].clear()
        # O(1) private read does neither copy nor reference traversal.
        with patch('runtime.heap._copy_value',side_effect=AssertionError('view copied value')), \
             patch('runtime.heap.references',side_effect=AssertionError('view rescanned value')):
            view,cached=h._view(cell)
            same_view,same_cache=h._view(cell)
            self.assertIs(view,same_view)
            self.assertIs(cached,same_cache)
        self.assertEqual(cached,(old,))
        self.assertEqual(view,[{'edges':[old,old]}])
        external=h.get(cell);external[0]['edges'].clear()
        self.assertEqual(h._view(cell)[0],[{'edges':[old,old]}])
        # Retaining a borrowed snapshot requires holding that snapshot's
        # cached target edges, not merely the mutable cell storing it.
        keep_view=h.add_root(cached)
        new_value=[new];h.write(cell,new_value);new_value.clear()
        current,new_refs=h._view(cell)
        self.assertEqual(current,[new])
        self.assertEqual(new_refs,(new,))
        self.assertEqual(view,[{'edges':[old,old]}])
        self.assertEqual(cached,(old,))
        self.assertIsNot(view,current)
        self.assertEqual(h.collect()['reclaimed'],0)
        self.assertEqual(versions.collect()['reclaimed'],0)
        keep_view.close()
        self.assertEqual(h.collect()['reclaimed'],1)
        self.assertFalse(h.alive(old))
        self.assertEqual(versions.collect()['removed'],[1])
        self.assertTrue(h.alive(new))
        cell_root.close();self.assertEqual(h.collect()['live'],0)

    def test_cached_data_and_explicit_edges_update_transactionally(self):
        h=Heap()
        a=h.allocate('object',{});b=h.allocate('object',{})
        holder,root=h.allocate_rooted('cell',{'item':a},refs=[b])
        self.assertEqual(h._view(holder)[1],(a,))
        foreign=Heap().allocate('cell',0)
        with self.assertRaises(HeapError):h.write(holder,{'bad':foreign},refs=[])
        self.assertEqual(h._view(holder)[1],(a,))
        self.assertEqual(h.collect()['reclaimed'],0)
        h.write(holder,{'item':None})
        self.assertEqual(h._view(holder)[1],())
        self.assertEqual(h.collect()['reclaimed'],1)
        self.assertFalse(h.alive(a));self.assertTrue(h.alive(b))
        h.write(holder,{},refs=[])
        self.assertEqual(h.collect()['reclaimed'],1)
        root.close();self.assertEqual(h.collect()['live'],0)

    def test_two_and_three_cycles_rooted_negative_control_then_reclaimed(self):
        heap=Heap()
        a=heap.allocate('object',{});b=heap.allocate('object',{'prev':a})
        heap.write(a,{'next':b})
        c=heap.allocate('cell',{});d=heap.allocate('cell',{'next':c});e=heap.allocate('cell',{'next':d})
        heap.write(c,{'next':e})
        guard=heap.add_root(a)
        # Python variables a,b,c,d,e all remain live, but unrooted
        # language cycle disappears from the actual logical table.
        self.assertEqual(heap.collect()['reclaimed'],3)
        self.assertTrue(heap.alive(a) and heap.alive(b))
        self.assertFalse(heap.alive(c))
        guard.close()
        self.assertEqual(heap.collect()['reclaimed'],2)
        self.assertEqual(heap.live,0)
        with self.assertRaises(HeapError):heap.get(a)
        self.assertGreater(heap.allocate('cell',10).id,e.id)

    def test_self_callback_and_shared_closure_capture_hold_version(self):
        versions=VersionStore(graph())
        h=Heap()
        parent=versions.pin()
        cell=h.allocate('cell',{'n':0})
        a=h.allocate('closure',{'def':'add','captured':{'shared':cell}},version=parent)
        b=h.allocate('closure',{'def':'add','captured':{'shared':cell}},version=parent)
        obj=h.allocate('object',{'callback':a})
        h.write(a,{'def':'add','captured':{'shared':cell,'self':obj}})
        keep_b=h.add_root(b)
        keep_obj=h.add_root(obj)
        parent.close()
        versions.bind(['defs','add','body',0,'value'],2,expected_version=1)
        # Both closures hold the exact old version independently.
        self.assertEqual(versions.collect()['reclaimed'],0)
        self.assertEqual(h.version(a),1);self.assertEqual(h.version(b),1)
        keep_obj.close()
        self.assertEqual(h.collect()['reclaimed'],2) # a and obj are an unreachable cycle
        self.assertTrue(h.alive(cell) and h.alive(b))
        with h.pin_version(b) as execution:
            self.assertEqual(execution.get('add')['body'][0]['value'],1)
        self.assertEqual(versions.collect()['reclaimed'],0)
        keep_b.close()
        self.assertEqual(h.collect()['reclaimed'],2)
        self.assertEqual(versions.collect()['removed'],[1])
        self.assertEqual(h.live,0)

    def test_partial_context_roots_release_and_local_resource_cleanup(self):
        h=Heap();released=[]
        frame=h.allocate('context',{'local':'root'})
        child=h.allocate('context',{'parent':frame})
        resource=h.allocate('resource',{'token':'r'},cleanup=lambda token: released.append(token['token']))
        cancelled=h.allocate('context',{'parent':frame,'resource':resource})
        # Active descendant holds the parent; cancellation drops just its root.
        first=h.add_root(child);second=h.add_root(cancelled)
        second.close()
        result=h.collect()
        self.assertEqual(result['reclaimed'],2)
        self.assertEqual(released,['r'])
        self.assertTrue(h.alive(child) and h.alive(frame))
        first.close();self.assertEqual(h.collect()['reclaimed'],2)
        self.assertEqual(released,['r'])

    def test_mutation_detached_foreign_refs_fail_before_sweep(self):
        a,b=Heap(),Heap()
        x=a.allocate('cell',{'n':1});y=b.allocate('cell',{'n':99})
        view=a.get(x);view['n']=7
        self.assertEqual(a.get(x),{'n':1})
        with self.assertRaises(HeapError):a.write(x,{'other':y})
        with self.assertRaises(HeapError):a.collect([y])
        self.assertTrue(a.alive(x))
        self.assertEqual(a.collect({x})['live'],1)

    def test_repeated_cycles_do_not_accumulate_logical_objects(self):
        h=Heap()
        tracemalloc.start()
        try:
            for batch in range(8):
                for _ in range(500):
                    a=h.allocate('cell',{});b=h.allocate('cell',{'a':a})
                    h.write(a,{'b':b})
                self.assertEqual(h.live,1000)
                self.assertEqual(h.collect()['reclaimed'],1000)
                self.assertEqual(h.live,0)
            current,peak=tracemalloc.get_traced_memory()
        finally:tracemalloc.stop()
        self.assertEqual(h.stats()['allocated'],8000)
        self.assertEqual(h.stats()['reclaimed'],8000)
        # Report actual allocation metrics without claiming a process RSS bound.
        print(f'heap repeated cycles: logical allocated/reclaimed 8000/8000; tracemalloc current={current},peak={peak}')


class VersionTests(unittest.TestCase):
    def test_exact_local_override_unbind_shared_original_and_restore(self):
        base=graph();s=VersionStore(base)
        old=s.pin()
        a=s.bind(['defs','add','body',0,'value'],2,expected_version=1)
        with s.pin(a) as new:
            self.assertEqual(old.get('add')['body'][0]['value'],1)
            self.assertEqual(new.get('add')['body'][0]['value'],2)
            self.assertTrue(s.shares(1,a,['defs','other']))
            view=new.graph;view['defs']['add']['body'][0]['value']=8
            self.assertEqual(new.get('add')['body'][0]['value'],2)
            snapshot=s.export(a)
        recovered=VersionStore.restore(snapshot)
        self.assertEqual(recovered.current,a)
        changed=recovered.bind(['defs','add','body',0,'value'],None,expected_version=a)
        self.assertEqual(recovered.graph(changed),base)
        self.assertEqual(recovered.hash(changed),s.hash(1))
        # Preserve bound parent's inherited value after child overlay unbind.
        p=s.bind(['defs','add','body'],[{'op':'return','value':3}])
        s.bind(['defs','add','body',0,'value'],4)
        restored=s.bind(['defs','add','body',0,'value'],None)
        self.assertEqual(s.graph(restored)['defs']['add']['body'][0]['value'],3)
        self.assertEqual(s.graph(p)['defs']['add']['body'][0]['value'],3)
        self.assertEqual(s.graph(s.bind(['defs','add','body'],None)),base)
        old.close()
        self.assertGreater(s.collect()['reclaimed'],0)

    def test_created_binding_unbind_removes_local_not_other_keys(self):
        s=VersionStore(graph())
        s.bind(['defs','new'],{'params':{},'returns':'i64','body':[]})
        self.assertIn('new',s.graph()['defs'])
        s.bind(['defs','new'],None)
        self.assertNotIn('new',s.graph()['defs'])
        # Create missing intermediate map; removing last local child removes
        # the implicit map entirely, not an empty ghost.
        s.bind(['extra','nested','x'],7)
        s.bind(['extra','nested','x'],None)
        self.assertNotIn('extra',s.graph())

    def test_fresh_revision_cas_incompatible_approval_rollback_and_reclamation(self):
        s=VersionStore(graph())
        with s.pin() as root:
            a=s.bind(['defs','add','body',0,'value'],2,expected_version=1)
            child=root.child()
            self.assertEqual(child.version,1)
            self.assertEqual(child.graph,root.graph)
            with self.assertRaises(VersionError):s.bind(['defs','other','body',0,'value'],8,expected_version=1)
            with self.assertRaises(VersionError):s.bind(['defs','add','params','x'],'text')
            self.assertEqual(s.current,a)
            changes=[]
            b=s.bind(['defs','add','params','x'],'text',migration=lambda old,new,issues: changes.extend(issues) is None)
            self.assertIn('defs/add/params',changes)
            self.assertEqual(root.graph['defs']['add']['params'],{'x':'i64'})
            rolled=s.rollback(1,expected_version=b,migration=lambda *_:True)
            self.assertGreater(rolled,b);self.assertEqual(s.hash(rolled),s.hash(1))
            self.assertEqual(s.collect()['removed'],[a,b])
            child.close()
        self.assertEqual(s.collect()['removed'],[1])

    def test_transport_hash_binds_unbind_semantics_not_only_current_result(self):
        s=VersionStore(graph());s.bind(['defs','add','body',0,'value'],2)
        envelope=s.export()
        corrupt=copy.deepcopy(envelope)
        # Current resolved graph stays exactly the same. An altered original
        # base would produce a different future when the local override unbinds.
        corrupt['base']['defs']['add']['body'][0]['value']=999
        self.assertEqual(content_hash(corrupt['graph']),envelope['content_hash'])
        with self.assertRaises(VersionError):VersionStore.restore(corrupt)

    def test_validator_cannot_mutate_or_publish_rejected_graph(self):
        def validate(g):
            return g['defs']['add']['body'][0]['value']!=9
        s=VersionStore(graph(),validator=validate)
        with self.assertRaises(VersionError):s.bind(['defs','add','body',0,'value'],9)
        self.assertEqual(s.current,1)
        def mutating(g):g['entry']='other'
        with self.assertRaises(VersionError):VersionStore(graph(),validator=mutating)

    def test_two_threads_cas_one_wins(self):
        s=VersionStore(graph());barrier=threading.Barrier(2);out=[];lock=threading.Lock()
        def edit(n):
            barrier.wait()
            try:r=s.bind(['defs','add','body',0,'value'],n,expected_version=1)
            except VersionError:r='stale'
            with lock:out.append(r)
        threads=[threading.Thread(target=edit,args=(n,)) for n in (2,3)]
        for t in threads:t.start()
        for t in threads:t.join()
        self.assertCountEqual(out,[2,'stale'])


if __name__=='__main__':unittest.main()
