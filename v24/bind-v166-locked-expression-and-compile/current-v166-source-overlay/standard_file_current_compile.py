"""Proposed current nonfrozen accepted file compile adapter.
No change to original compile/Gate/publication implementation or engine pins.
"""
from pathlib import Path
ENTRY_SHA='d8c62ad44b26c80829e3d526c08f23df3b23addef375effb17969a5f1400c19f'
def dispatch(args,*,Workspace,exact_config,read_json,parse,publish_files,need,rawsha,entry):
    if args.command!='compile' or getattr(args,'historical',False):
        return None
    import standard_file_entry as old
    from standard_file_project import PROFILE
    pth=Path(entry).parent/'standard_file_entry.py'
    need(pth.is_file() and pth.resolve()==pth and Path(old.__file__).absolute()==pth and rawsha(pth)==ENTRY_SHA,
         'E_ENGINE','exact original file compile adapter required')
    state={'workspace':None,'single_current_read':False,'pin_reads':0}
    def open_workspace(c,*pos,**kw):
        # Existing dispatch never supplies constructor flags for compile.
        # Do not silently optimize any future call shape or other scope.
        if pos or kw or state['workspace'] is not None or c.get('kind')!='flat' or c.get('edit_profile')!=PROFILE or c.get('frozen_head_sha256'):
            w=Workspace(c,*pos,**kw)
        else:
            # No transaction, authority write, head or gate cache.
            # The next original w.read verifies the actual current head.
            w=Workspace(c,write=False,local_query_current=True)
            state['single_current_read']=True
        state['workspace']=w
        return w
    def original_pin_read(path):
        # Preserve original initial-head error priority when the supplied Pin
        # file itself cannot be parsed/read, since the optimized constructor
        # did not perform a pre-read. This is not a successful-read cache.
        try:return read_json(path)
        except Exception:
            if state['single_current_read'] and state['pin_reads']==0:
                w=state['workspace']
                if w is not None:w.impl.head(w.c['store_id'])
            raise
        finally:state['pin_reads']+=1
    # Old dispatch controls every error, initial w.read, prepare, complete
    # independent source/IR/native Gate, final w.read == original, output
    # path handling, exclusive publication and result/manifest schema.
    # No reinterpretation of Pin or cached data is returned by either helper.
    return old.dispatch(args,Workspace=open_workspace,exact_config=exact_config,read_json=original_pin_read,parse=parse,publish_files=publish_files)
