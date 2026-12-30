"""Internal compatible implementation version for explicitly locked new
Bind 0.1 projects. Original V53/V54/V55 adapters remain byte-identical.
One existing Project/snapshot/CAS/source; imported package pins are
peripheral relation metadata in the same snapshot, never executable source.
"""
import copy
from pathlib import Path
import standard_direct_large as base
import standard_locked_import as locks
import library_lock
from flat_profile import sha,file_sha
PROFILE='standard-0.1-workbench-direct-large-locked'
SCHEMA=base.SCHEMA
ENC=base.ENC
INV=base.INV
wire_from_direct=base.wire_from_direct

class Engine(base.Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        extras={'locked_direct_project':Path(__file__).resolve(),'locked_ordinary_import':Path(locks.__file__).resolve(),'locked_library_loader':Path(library_lock.__file__).resolve()}
        self.components.update(extras)
        self.pins.update({k:file_sha(v)for k,v in extras.items()})
        self.verify_pins()

class LockedDirectProfile(base.DirectProfile):
    def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):
        self.policy=policy;self.engine=Engine(policy,core,core_sha)
        self.initial_lock_provenance=None
    def initialize(self,s):
        # Public locked init provides exact original assembly, not arbitrary
        # predeclared hash after execution. Old Profile cannot open this
        # snapshot because exact engine component pins include this adapter.
        locks.need(self.initial_lock_provenance is not None,'explicit original locked package formation required')
        proof=copy.deepcopy(self.initial_lock_provenance)
        locks.validate(s,proof,base,initial=True)
        g,rep=super().initialize(s)
        return g,{**rep,'library_lock_provenance':proof}
    def verify_snapshot(self,s):
        # Keep the same actual base direct validator; it checks canonical
        # source, Gate, stable nodes/ports and exact new engine pins.
        super().verify_snapshot(s)
        proof=s['relation_report'].get('library_lock_provenance')
        locks.validate(s['source'],proof,base,initial=s['revision']==1)
    def plan(self,s,req):
        proof=s['relation_report'].get('library_lock_provenance')
        locks.validate(s['source'],proof,base)
        b,p,report=super().plan(s,req)
        locks.validate(b,proof,base)
        # Pin unchanged provenance inside the actual candidate preview and
        # eventual immutable snapshot; existing Project.CAS handles publish.
        report=dict(report);report.pop('preview_token',None)
        report['library_lock_provenance']=copy.deepcopy(proof)
        report['preview_token']=sha(report)
        return b,p,report

def query(s,req):
    # Real existing standard query path, source authority untouched.
    out=base.query(s,req)
    if req.get('relation')=='standard-project':
        out['library_lock_provenance']=copy.deepcopy(s['relation_report']['library_lock_provenance'])
    base.need(len(base.canon(out))+1<=req.get('max_bytes',65536),'E_BUDGET','bounded locked standard projection')
    return out
