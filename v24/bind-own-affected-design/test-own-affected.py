#!/usr/bin/env python3
"""Pure graph-layout fixtures for the published own-affected design. No Project/engine/Store."""
import argparse, copy, hashlib, json, re, sys
from pathlib import Path
sys.dont_write_bytecode=True
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(path,digest):
    need=path.is_absolute() and path.resolve()==path and path.is_file()
    assert need and path.stat().st_nlink==1
    b=path.read_bytes();assert sha(b)==digest,(path,sha(b));return b
def first_file_patch(base,raw):
    # Strict in-memory one-file hunk application; the full public patch SHA
    # already fixes all three source design files.
    ls=raw.splitlines(keepends=True);assert ls[:2]==[b'--- a/source_local_dependency.py\n',b'+++ b/source_local_dependency.py\n']
    a=base.splitlines(keepends=True);out=[];cursor=0;i=2
    while i<len(ls) and ls[i].startswith(b'@@ '):
        m=re.match(rb'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@',ls[i]);assert m
        start=int(m[1])-1;count=int(m[2] or 1);addcount=int(m[4] or 1)
        assert start>=cursor;out+=a[cursor:start];cursor=start;i+=1;nold=nnew=0
        while i<len(ls) and not ls[i].startswith((b'@@ ',b'--- a/')):
            mark=ls[i][:1];line=ls[i][1:];assert mark in (b' ',b'-',b'+')
            if mark!=b'+':assert a[cursor]==line;cursor+=1;nold+=1
            if mark!=b'-':out.append(line);nnew+=1
            i+=1
        assert nold==count and nnew==addcount
    out+=a[cursor:]
    return b''.join(out)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-root',type=Path,required=True);p.add_argument('--patch',type=Path,required=True);a=p.parse_args()
    r=a.source_root;d=r/'bind-public-cli-release-v169-next'
    src=exact(d/'source_local_dependency.py','a1e7aa58b3078b6477b0cadc2a4beeed5afcd909f208062677cb305007548b9f')
    patch=exact(a.patch,'3228b51e681be81858fc4a273a96bba94b1689871e99ca9a5a8977a97a32cb51')
    new=first_file_patch(src,patch);assert sha(new)=='2cb1e3cf408850116b3f1b91f51e64ac9e79119b0ab1f82db32c89922fe46421'
    pins={d/'standard_direct_large.py':'2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08',
          d/'standard_large_project.py':'8313dd3fe0b03535e23ed60cfecf8d9e7e023bb624f6d8be8a1fe4fd667644ae',
          d/'standard_bundle_nodes.py':'64d4dac83c8a11438666f7174a74e1655f1946e088c3319b3ccf0e2e06dde9f9',
          r/'bind-flat-authority-next/src/flat_profile.py':'ac79f4650d95bccec609c90bd89d10d7b4afe37db6f7bbc3277c443273e65137'}
    for x,h in pins.items():exact(x,h)
    sys.path[:0]=list(map(str,[r/'bind-flat-authority-next/src',r/'bind-object-model-v30-next',r/'bind-object-model-unify',d]))
    old={};candidate={};exec(compile(src,str(d/'source_local_dependency.py'),'exec'),old);exec(compile(new,'synthetic_own_affected_design.py','exec'),candidate)
    direct=old['direct'];assert candidate['direct'] is direct
    assert Path(direct.__file__)==d/'standard_direct_large.py'
    assert Path(direct.up.__file__)==d/'standard_large_project.py'
    assert Path(direct.bn.__file__)==d/'standard_bundle_nodes.py'
    assert Path(sys.modules['flat_profile'].__file__)==r/'bind-flat-authority-next/src/flat_profile.py'
    U=direct.up;shaobj=candidate['sha'];canon=candidate['canon'];pin=candidate['pin']
    A='App.Fixture@1::';B='Peer.Fixture@1::'
    con=lambda n:{'op':'const','value':n}
    arg=lambda k,v:{'port':k,'value':v}
    def call(target,args=()):
        pkg,name=target.split('::');package,version=pkg.split('@')
        return {'op':'call','target':{'package':package,'version':version,'def':name},'args':list(args)}
    def function(params,value,pre=()):
        return {'params':params,'returns':'i64','body':[*pre,{'op':'end','value':value}]}
    add=lambda x,y:{'op':'prim','name':'add','args':[x,y]}
    def wire(dynamic=False):
        v=call(B+'target',[arg('b',con(2)),arg('a',con(1))])
        app={'run':function({},add(call(A+'left'),call(B+'right'))),
             'left':function({},v,({'op':'bind','target':'ignored','value':copy.deepcopy(v)},)),
             'unrelated':function({},con(0))}
        peer={'target':function({'a':'i64','b':'i64'},add({'op':'ref','id':'a'},{'op':'ref','id':'b'})),
              'right':function({},call(B+'target',[arg('a',con(3)),arg('b',con(4))]))}
        if dynamic:
            # Function value as otherwise-unused local; original lower may
            # reject it; if admitted, candidate must refuse complete static index.
            app['unrelated']['body'].insert(0,{'op':'bind','target':'closure_value','value':
                {'op':'closure','target':{'package':'Peer.Fixture','version':'1','def':'target'},'captures':[]}})
        return {'schema':direct.SCHEMA,'entry':{'package':'App.Fixture','version':'1','def':'run'},'types':{},'role_scope':[],
                'packages':[{'id':'App.Fixture','version':'1','exports':list(app),'defs':app},
                            {'id':'Peer.Fixture','version':'1','exports':list(peer),'defs':peer}]}
    def synthetic(dynamic=False):
        w=wire(dynamic);orig,defs=U.views(w);pr=U.tp.initial(U.bn.port_view(defs));src=direct.direct_from_wire(w,pr)
        w2,pr2,labels=direct.wire_from_direct(src);assert canon(direct.direct_from_wire(w2,pr2,labels))==canon(src) and canon(pr2)==canon(pr)
        # Same-package qualified wire calls normalize to local names; use
        # the actual canonical inverse, not the pre-normalized fixture.
        orig,defs=U.views(w2);registry=U.initial(w2,orig,defs)
        origin={'schema':'bind-local-source-own-graph-origin-v1','initial_source_sha256':shaobj(src),
                'entry':A+'run','owned_coordinates':['App.Fixture@1','Peer.Fixture@1']}
        # These are MOCK policy/snapshot envelopes. No accepted identity,
        # Gate evaluation, Profile, real DB, or engine is created.
        snap={'store_id':'PURE_FIXTURE_NOT_A_REAL_STORE','revision':1,'source':src,
              'relation_report':{'identity_registry':registry,'local_graph_origin':origin},
              'gate':{'cases':[{'id':'fixture_run','entry':A+'run'},{'id':'fixture_unrelated','entry':A+'unrelated'}]}}
        direct.up.state(direct.compat(snap)[0])
        return snap
    def req(*targets,b=8192):
        return {'relation':'standard-affected-definitions','targets':list(targets),'max_bytes':b}
    def di(f):return {'definition_id':f}
    results=[]
    def report(n,**data):
        results.append({'fixture':n,**data});print(json.dumps(results[-1],sort_keys=True),flush=True)
    def check(s,q):
        before=canon(s);res=candidate['query'](s,q,own_origin=s['relation_report']['local_graph_origin'])
        assert canon(s)==before and res['program']==pin(s) and not res['approval_granted'] and not res['database_write'] and not res['checker_executed'] and not res['all_inputs_proved'] and res['gate_cases_to_skip']==[]
        return res
    Error=direct.Error
    def refused(name,s,q,code,**kw):
        before=canon(s)
        try:
            candidate['query'](s,q,own_origin=kw.get('origin',s['relation_report']['local_graph_origin']))
        except Error as e:
            assert e.code==code,(name,e.code,str(e));assert canon(s)==before
            report(name,refused=e.code,error=str(e))
        else:raise AssertionError('should refuse '+name)
    s=synthetic();q=req(di(B+'target'));res=check(s,q)
    dist={x['definition_id']:x['minimum_caller_hops']for x in res['affected_definitions']}
    assert dist=={B+'target':0,A+'left':1,B+'right':1,A+'run':2}
    assert res['potential_gate_case_ids']==['fixture_run'] and res['entry_statically_affected'] is True and len(res['call_sites'])==5
    # Verify each candidate call edge against the actual original refs
    # implementation on the same synthetic layout. Independent expected
    # graph above fixes both reachable and absent definitions and hop counts.
    expected={}
    for f in dist:
        v=direct.query(s,{'relation':'standard-refs','definition_id':f,'max_bytes':65536})
        for z in v['calls']:expected[z['call_node_id']]={'caller':z['owner'],'callee':f,'call_node_id':z['call_node_id'],'call_node_sha256':z['old_node_sha'],'evaluation_edges':z['evaluation_edges']}
    assert {z['call_node_id']:z for z in res['call_sites']}==expected
    left=[z for z in res['call_sites']if z['caller']==A+'left'];assert len(left)==2
    assert all([a['name']for a in z['evaluation_edges']]==['b','a']and [a['evaluation_index']for a in z['evaluation_edges']]==[0,1]for z in left)
    assert res['owned_coordinates']==['App.Fixture@1','Peer.Fixture@1']and all(z['app_owned']for z in res['affected_definitions'])
    report('diamond_cross_package_repeated_actual_refs',hops=dist,edge_count=len(expected),output_bytes=len(canon(res))+1,first_left_eval=left[0]['evaluation_edges'],static_only=True)
    node=left[0]['call_node_id']; rn=check(s,req({'node_id':node}));assert rn['targets'][0]['node_sha256']==left[0]['call_node_sha256']
    assert {x['definition_id']:x['minimum_caller_hops']for x in rn['affected_definitions']}=={A+'left':0,A+'run':1}
    report('stable_node_seed',node=node,owner=A+'left')
    unrelated=check(s,req(di(A+'unrelated')));assert unrelated['call_sites']==[] and not unrelated['entry_statically_affected'] and unrelated['potential_gate_case_ids']==['fixture_unrelated']
    report('unrelated_scope',affected=unrelated['affected_definitions'])
    multi=check(s,req(di(B+'target'),di(A+'unrelated')));assert len(multi['affected_definitions'])==5 and multi['potential_gate_case_ids']==['fixture_run','fixture_unrelated'];report('multi_seed',affected_count=5)
    refused('duplicate',s,req(di(B+'target'),di(B+'target')),'E_INPUT')
    refused('unknown_def',s,req(di(B+'missing')),'E_REFERENCE')
    refused('unknown_node',s,req({'node_id':'N999999'}),'E_REFERENCE')
    refused('17_targets',s,req(*([di(B+'target')]*17)),'E_INPUT')
    refused('output_budget',s,req(di(B+'target'),b=512),'E_BUDGET')
    refused('origin_object_mismatch',s,q,'E_PIN',origin=copy.deepcopy(s['relation_report']['local_graph_origin']))
    broken=copy.deepcopy(s);broken['relation_report']['local_graph_origin']['owned_coordinates']=['App.Fixture@1']
    refused('origin_coordinate_mismatch',broken,q,'E_PIN')
    ordinary=copy.deepcopy(s);ordinary['relation_report'].pop('local_graph_origin')
    ordinary['relation_report']['library_lock_provenance']={'app':{'id':'App.Fixture','version':'1'}}
    old_r=old['query'](ordinary,q);new_r=candidate['query'](ordinary,q)
    assert canon(old_r)==canon(new_r) and not next(x for x in new_r['affected_definitions']if x['definition_id']==B+'target')['app_owned']
    report('ordinary_fixture_byte_identical',sha256=shaobj(old_r),output_bytes=len(canon(old_r))+1)
    try:dyn=synthetic(True)
    except Error as e:
        report('dynamic_original_lower_refusal',refused=e.code,error=str(e),candidate_executed=False)
    else:refused('dynamic_unresolved',dyn,q,'E_SCOPE')
    for x,h in pins.items():exact(x,h)
    exact(d/'source_local_dependency.py',sha(src));exact(a.patch,sha(patch))
    print(json.dumps({'fixture_only':True,'real_project':False,'engine_registered':False,'original_gate_executed':False,'cases':len(results),'candidate_sha256':sha(new)}),flush=True)
if __name__=='__main__':main()
