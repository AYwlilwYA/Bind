"""Current read-only file-project metadata through the unchanged original reader.

Exactly one original current Project.head/Workspace.read. No replacement
Profile, engine, source checker, policy, Gate, or historical authority. The
metadata projection uses only this already verified in-memory direct graph.
No cache across requests, snapshots, revisions or processes.
"""
import copy
from pathlib import Path
ENTRY_SHA='d8c62ad44b26c80829e3d526c08f23df3b23addef375effb17969a5f1400c19f'
def dispatch(args,*,Workspace,exact_config,read_json,sha,need,rawsha,entry):
    if args.command!='project' or getattr(args,'project_action',None)!='standard' or getattr(args,'historical',False):
        return None
    c=exact_config(args.workspace)
    if c.get('frozen_head_sha256'):
        return None # unchanged original frozen/historical path
    import standard_file_entry as old
    from standard_file_project import PROFILE,CORE_SHA
    import standard_file_source as fs
    from standard_capabilities import current,pack
    pth=Path(entry).parent/'standard_file_entry.py'
    need(pth.is_file() and pth.resolve()==pth and Path(old.__file__).absolute()==pth and rawsha(pth)==ENTRY_SHA,
         'E_ENGINE','exact original file entry required for current metadata')
    need(c.get('kind')=='flat'and c.get('edit_profile')==PROFILE and c.get('core_sha256')==CORE_SHA and getattr(args,'pin',None)is not None,
         'E_PIN','exact accepted file standard core and ProgramPin')
    need(not getattr(args,'core_explicit',False)and not getattr(args,'core_sha256',None)and not getattr(args,'language_profile',None),
         'E_INPUT','no core/profile override')
    # This original constructor option already serves ordinary current local
    # queries. The following read still executes the entire unchanged original
    # Project.head -> require_policy -> verify_engine -> verify_snapshot,
    # plus exact supplied Pin equality. It avoids only the duplicate head
    # previously performed in the constructor immediately before this read.
    w=Workspace(c,write=False,local_query_current=True)
    try:
        p=read_json(args.pin);s=w.read(p,False);g=s['gate'];eng=w.impl.engine
        need(s['engine_pins']==eng.pins==g['pins'] and g['program_sha']==p['source_sha256']==sha(s['source'])
             and g['status']=='tested' and g['spec_sha']==eng.policy.hash and g['checked']['revision']==p['revision']
             and g['transport_source_sha256']==g['checked']['source_sha256'],
             'E_PIN','exact original verified current source and Gate required')
        # Original file verify_snapshot has already proved a full direct
        # canonical inverse, locked dependency bytes, node registry, and
        # sha(fs.lower(source)) == gate transport == actual checked source.
        # Do NOT rederive whole wire merely to count declarations/ports.
        # The original inverse reads exactly these declaration owners and
        # port IDs and proves a single global live registry. Count them
        # directly on the same already-verified direct graph.
        src=s['source'];orig=fs.locate(fs.bundle(src));ports=set();defs=imp=0
        for o in orig.values():
            if o['section']=='defs':defs+=1
            elif o['section']=='imports':imp+=1
            else:need(False,'E_STORE','exact verified declaration ownership')
            fn=fs.at(src,o['path']);ps=fn.get('ports')
            need(type(ps)is dict and not ports.intersection(ps),'E_STORE','exact verified unique declaration ports')
            ports.update(ps)
        q={'ok':True,'program':p,'transport_source_sha256':g['transport_source_sha256'],
           'definition_count':defs,'import_count':imp,'port_count':len(ports),
           'stable_node_count':len(s['relation_report']['identity_registry']['live']),
           'library_lock_provenance':copy.deepcopy(s['relation_report']['library_lock_provenance']),
           'file_execution_scope_sha256':g['file_execution_scope_sha256']}
        # The existing capability logic, including its original query callback
        # for all non-summary probes, remains unchanged.
        cap=current(args,w,s,p,q,old.query,sha,need)
        return pack(args,{'ok':True,'program':p,'standard':old.metadata(),'project':q,'capabilities':cap,
            'implementation':{'internal_adapter':PROFILE,'core_sha256':eng.core_sha,'approved_spec_sha256':eng.policy.hash,
             'checked_ir_sha256':g['checked']['checked_ir_sha256'],'finite_case_count':len(g['cases']),'fresh_execution':False}}),0
    finally:w.close()
