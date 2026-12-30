"""Recheck routing for every approved root in adjacent authenticated ordinary multi-root history.

Reads the original accepted index only; does not transfer an independent
goal approval, execute a program, derive a business obligation or commit.
"""
from collections import deque
from pathlib import Path
import argparse, json
import graph_index_v34 as gi
from query_object_view import need, canon, sha, Error
import statement_history_index as st
import multi_entry_history_index as multi

def compare(cache,base,current,cap=65536):
    base=gi.pincheck(base);current=gi.pincheck(current)
    need(base['store_id'] is not None and base['store_id']==current['store_id'] and base['source_schema']==current['source_schema'] and current['revision']==base['revision']+1,'E_STALE','exact adjacent accepted same-store ProgramPins required')
    need(type(cap)is int and 4096<=cap<=65536,'E_RESOURCE','bounded report')
    root=gi.cache_root(cache,False);key=gi.keyfile(root,False)
    metrics={'authenticated_records':0,'authenticated_payload_bytes':0,'source_bytes_read':0,'semantic_full_scans':0,'cache_files_opened':0,'chain_depth':0,'direct_record_reads':0,'inherited_record_reads':0}
    readers=[]
    try:
        b=gi.IndexReader(root,key,base,metrics);readers.append(b)
        a=gi.IndexReader(root,key,current,metrics);readers.append(a)
        p,q=st.proof(b),st.proof(a)
        need(p['profile']==q['profile'] and q['accepted_parent_snapshot_sha256']==base['snapshot_sha256'] and p['approved_spec_sha256']==q['approved_spec_sha256'] and p['original_engine_pins_sha256']==q['original_engine_pins_sha256'],'E_PIN','exact approved adjacent origin/policy/engine required')
        facts=multi.transition(b,a,ordinary=True)
        bf,af=p['definition_fingerprints'],q['definition_fingerprints']
        need(set(bf)==b.ids and set(af)==a.ids,'E_CACHE','exact original definition directory required')
        changed=sorted(f for f in bf.keys()|af.keys() if bf.get(f)!=af.get(f))
        need(len(changed)<=32,'E_RESOURCE','bounded changed definitions; use smaller accepted transition')
        budget={'incoming_records_read':0,'incoming_reference_rows_examined':0,'max_incoming_records':256,'max_incoming_reference_rows':10000}
        memo={}
        def incoming(rd,f):
            k=(rd.pin['snapshot_sha256'],f)
            if k in memo:return memo[k]
            if budget['incoming_records_read']>=budget['max_incoming_records']:return None
            rows=rd.get('in',f);budget['incoming_records_read']+=1
            need(isinstance(rows,list) and all(x['target']==f and x['target_status']=='present_source' and x['owner']in rd.ids for x in rows),'E_CACHE','exact incoming directory mismatch')
            if budget['incoming_reference_rows_examined']+len(rows)>budget['max_incoming_reference_rows']:return None
            budget['incoming_reference_rows_examined']+=len(rows);memo[k]=rows;return rows
        root_ids={x['root_definition_id'] for x in facts['roots']}
        def all_paths(rd,f):
            if f not in rd.ids:return {r:{'status':'definition_absent_at_exact_pin','path':[]}for r in root_ids}
            visit={f:[]};work=deque([f]);complete=True;excluded=0
            while work and not root_ids<=visit.keys():
                t=work.popleft();rows=incoming(rd,t)
                if rows is None:complete=False;break
                for row in rows:
                    if row['relation']!='call':excluded+=1;continue
                    owner=row['owner']
                    if owner in visit:continue
                    witness={'caller':owner,'callee':t,'reference_node_id':row['reference_node_id'],'node_fingerprint':row['node_fingerprint'],'original_reference_sha256':sha(row)}
                    visit[owner]=[witness]+visit[t];work.append(owner)
            return {r:{'status':'selected_owner_itself'if r==f else 'observed_explicit_static_call_path'if r in visit else 'no_explicit_static_path_not_runtime_absence'if complete else 'UNKNOWN_bounded_read_limit','path':visit.get(r,[]),'visited_definitions':len(visit),'excluded_noncall_reference_count':excluded}for r in root_ids}
        routes={r:[]for r in root_ids}
        for f in changed:
            before=all_paths(b,f);after=all_paths(a,f)
            for r in root_ids:routes[r].append({'changed_definition_id':f,'before_definition_sha256':bf.get(f),'after_definition_sha256':af.get(f),'before':before[r],'after':after[r]})
        rows=[]
        for x in facts['roots']:
            r=x['root_definition_id'];paths=routes[r];states={z[k]['status']for z in paths for k in ('before','after')}
            same=x['before']['checked_ir_sha256']==x['after']['checked_ir_sha256']
            recheck='RECHECK_REQUIRED_STATIC_PATH' if states&{'selected_owner_itself','observed_explicit_static_call_path'} else 'UNKNOWN_BUDGET' if 'UNKNOWN_bounded_read_limit'in states else 'NO_EXPLICIT_STATIC_PATH_SAME_CHECKED_ROOT_IR' if same else 'UNKNOWN_CHECKED_ROOT_IR_CHANGED_WITHOUT_STATIC_PATH'
            if p['declared_project_envelope_sha256']!=q['declared_project_envelope_sha256']and recheck.startswith('NO_'):recheck='UNKNOWN_PROJECT_DECLARATIONS_CHANGED'
            rows.append({**x,'risk':recheck,'changed_definition_routes':paths,'checked_root_ir_unchanged':same,'approved_target_status':'NOT_REVALIDATED_OR_TRANSFERRED'})
        result={'ok':True,'schema':'bind-authenticated-all-root-impact-v1','base_program':base,'current_program':current,'changed_definition_ids':changed,'roots':rows,'original_root_gate_scope':facts['scope'],'approved_spec_sha256':facts['approved_spec_sha256'],'original_root_abi_and_case_scope_unchanged':True,'metrics':metrics,'read_budget':budget,'behavior_status':'UNKNOWN_REQUIRES_INDEPENDENT_OBSERVATION','freshness':'exact_adjacent_cached_pins_only_current_head_not_checked','authorization_granted':False,'committed':False}
        need(len(canon(result))+1<=cap,'E_BUDGET','bounded all-root report; no partial authorization')
        return result
    finally:
        for rd in reversed(readers):rd.close()

def main():
    p=argparse.ArgumentParser();p.add_argument('--cache-dir',required=True,type=Path);p.add_argument('--base-pin',required=True,type=Path);p.add_argument('--pin',required=True,type=Path);p.add_argument('--max-bytes',type=int,default=65536);a=p.parse_args()
    try:x=compare(a.cache_dir,gi.read_small(a.base_pin),gi.read_small(a.pin),a.max_bytes)
    except Error as e:x={'ok':False,'code':e.code,'error':str(e)}
    print(canon(x).decode());return 0 if x['ok']else 1
if __name__=='__main__':raise SystemExit(main())
