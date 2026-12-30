"""Narrow existing Bind 0.1 fixed-width literal edit. No new runtime semantics."""
from __future__ import annotations
import copy,re
from pathlib import Path
from flat_profile import need,pin,sha,canon,at,file_sha
import standard_direct_large as base

PROFILE=base.PROFILE
OP='standard_replace_leaf_v1'
BASE_SHA='2cd8e8ccbeb450fc5507bad493c531cadbbaacde67ecbd85c42b8db574bb0d08'
def integer_literal(x):
    # Exact canonical existing width representation; do not infer a new
    # signedness, convert a host integer, truncate, or guess an alias.
    need(isinstance(x,dict) and set(x)=={'op','type','bits_hex'} and x['op']=='const_int','E_TYPE','exact existing typed integer literal required')
    t=x['type'];need(isinstance(t,dict) and set(t)=={'kind','bits','signed'} and t['kind']=='int' and type(t['bits'])is int and t['bits']in (8,16,32,64) and type(t['signed'])is bool,'E_TYPE','exact canonical existing integer width/signedness required')
    h=x['bits_hex'];need(isinstance(h,str)and len(h)==t['bits']//4 and re.fullmatch('[0-9a-f]+',h) is not None,'E_TYPE','integer literal exact lower-case bit width; no truncation or overflow')
    return t

def admits(source):
    """Fresh authoring selection only, from exact existing semantic nodes."""
    if source.get('role_scope')!=[] or source.get('types')!={} or b'"const_int"' not in canon(source):
        return False
    wire,_,_=base.wire_from_direct(source);orig,defs=base.up.views(wire)
    for (f,path),kind in base.up.locs(wire,orig,defs).items():
        if kind!='expr':continue
        x=at(defs[f],path)
        if x.get('op')=='const_int' and isinstance(x.get('type'),dict):
            integer_literal(x);return True
    return False

def exact_current(profile,config):
    """Only for explicit callers preserving an existing original engine route."""
    h=file_sha(Path(__file__).resolve())
    return type(profile)is Profile and type(profile.engine)is base.Engine and config.get('edit_profile')==PROFILE and config.get('typed_literal_editor_sha256')==h and profile.engine.pins.get('typed_literal_editor')==h and profile.engine.pins.get('direct_port_project')==BASE_SHA

def replace(s,req):
    base.bn.exact(req,('op','node_id','old_node_sha','value'));need(req['op']==OP,'E_EDIT','exact existing typed leaf operation')
    need(not s['source']['role_scope']and not s['source']['types'],'E_SCOPE','ordinary direct static fixed-width source only')
    r=s['relation_report']['identity_registry'];loc=base.tn.resolve(r,req['node_id']);f=loc['definition_id'];p=loc['path'];old=base.canon_node(s,req['node_id'])
    need(loc['kind']=='expr'and old.get('op')=='const_int'and sha(old)==req['old_node_sha'],'E_STALE','exact original typed literal identity and value fingerprint')
    t=integer_literal(old);x=req['value'];need(integer_literal(x)==t,'E_TYPE','typed literal edit preserves original exact width and signedness')
    need(x!=old,'E_EDIT','typed literal must actually change')
    new=copy.deepcopy(s['source']);fn=base.defs_raw(new)[f];at(fn,p[:-1])[p[-1]]=copy.deepcopy(x)
    inv=copy.deepcopy(new);at(base.defs_raw(inv)[f],p[:-1])[p[-1]]=copy.deepcopy(old)
    need(canon(inv)==canon(s['source']),'E_DIFF','exact inverse typed literal only')
    reg=copy.deepcopy(r);wire,_,_=base.wire_from_direct(new)
    need(not base.up.reindex(wire,reg)and canon(reg)==canon(r),'E_DIFF','all original stable NodeIDs/paths retained')
    return new,reg,{'operation':'replace_same_type_integer_literal','node_id':req['node_id'],'definition_id':f,'path':p,'type':copy.deepcopy(t),'old_bits_hex':old['bits_hex'],'new_bits_hex':x['bits_hex'],'preserved_node_identity':True,'allocated_node_ids':[],'all_original_port_and_call_edges_unchanged':True,'inverse_source_exact':True}

class Profile(base.DirectProfile):
    def __init__(self,policy,core=base.bn.CORE,core_sha=base.bn.CORE_SHA):
        super().__init__(policy,core,core_sha)
        p=Path(__file__).resolve();q=Path(base.__file__).resolve();need(file_sha(q)==BASE_SHA,'E_ENGINE','exact original ordinary direct editor required')
        # Keep the actual original Engine class and checker; add only the new
        # exact editor identity to its complete original component pin set.
        self.engine.components['typed_literal_editor']=p;self.engine.pins['typed_literal_editor']=file_sha(p);self.engine.verify_pins()
    def initialize(self,s):
        need(not s['role_scope']and not s['types'],'E_SCOPE','ordinary direct static fixed-width authoring only')
        return super().initialize(s)
    def plan(self,s,req):
        if req.get('op')!=OP:return super().plan(s,req)
        # Preserve the entire previous const/ref behaviour and exact errors.
        loc=base.tn.resolve(s['relation_report']['identity_registry'],req.get('node_id'));old=base.canon_node(s,req['node_id'])
        if loc['kind']!='expr' or not isinstance(old,dict) or old.get('op')!='const_int':return super().plan(s,req)
        b,r,c=replace(s,req);p=self.engine.prepare(b,s['revision']+1)
        tr=self.engine.call(self.engine.lower(b),s['revision']+1,'translate')
        need(tr['checked_ir_sha256']==sha(tr['ir'])==p['check']['checked_ir_sha256'],'E_PIN','actual independently checked typed literal candidate transport')
        need(c['definition_id']in {z['id']for z in tr['ir']['functions']},'E_PENDING','typed literal owner actually linked/checked')
        report={'schema':'bind-flat-preview-v1','editor_profile':PROFILE,'program':pin(s),'request':copy.deepcopy(req),'candidate_source_sha256':sha(b),'candidate_revision':s['revision']+1,'change':c,'approval_impact':p['impact'],'checked_receipt_sha256':sha(p['check']),'engine_pins':self.engine.pins,'approved_spec_sha256':self.policy.hash,'status':'checked_candidate_execution_pending','affected_constraints':[],'runtime_cases':'not_run_in_preview','identity_registry':r}
        report['preview_token']=sha(report);return b,p,report
