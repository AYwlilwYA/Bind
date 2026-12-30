"""Detached bounded ordinary batch planning, not a registered editor.
No history, merge, approval, execution permission or Store mutation."""
import copy
from flat_profile import need,sha,canon,pin,at
import standard_direct_large as base
import standard_locked_import as lock
OP='standard_replace_leaves_v1'
def candidate(s,request):
 base.bn.exact(request,('op','program','edits'))
 need(request['op']==OP and request['program']==pin(s),'E_STALE','same exact original accepted ProgramPin')
 edits=request['edits'];need(type(edits)is list and 2<=len(edits)<=8,'E_BUDGET','2..8 explicit edits')
 need(s['source']['types']=={} and s['source']['role_scope']==[],'E_SCOPE','ordinary role-free locked source only')
 reg=s['relation_report']['identity_registry'];provenance=s['relation_report']['library_lock_provenance'];app=provenance['app'];owner=app['id']+'@'+app['version']
 ds=base.canonical_defs(s);src=s['source'];ports=base.wire_from_direct(src)[1];out=copy.deepcopy(src);ods=base.defs_raw(out);selected={}
 for q in edits:
  base.bn.exact(q,('node_id','old_node_sha','value'));i=q['node_id']
  need(i not in selected,'E_CONFLICT','duplicate target identity')
  row=base.tn.resolve(reg,i);f=row['definition_id'];path=tuple(row['path']);need(f.split('::',1)[0]==owner,'E_SCOPE','app-owned leaf only')
  old=base.canon_node(s,i);new=q['value']
  need(row['kind']=='expr' and sha(old)==q['old_node_sha'],'E_STALE','same original expression')
  # Minimal safe leaf family in existing ordinary editor, never a structural edit.
  literal=lambda x:type(x)is dict and set(x)=={'op','value'} and x['op']=='const' and type(x['value'])is int and -2**63<=x['value']<2**63
  need(literal(old) and literal(new) and old!=new,'E_TYPE','explicit changed bounded i64 literal only')
  for x in selected.values():
   a=tuple(x['path'])
   need(f!=x['owner'] or (path[:len(a)]!=a and a[:len(path)]!=path),'E_CONFLICT','overlapping selected paths')
  # Reuse the original leaf transform and require exact canonical source delta.
  single,r,ch=base.replace(s,{'op':'standard_replace_leaf_v1',**q})
  expected=copy.deepcopy(src);at(base.defs_raw(expected)[f],path[:-1])[path[-1]]=copy.deepcopy(new)
  need(canon(single)==canon(expected) and r==reg and ch['preserved_node_identity'] and not ch['allocated_node_ids'],'E_DIFF','original single exact leaf transform, no new ids')
  at(ods[f],path[:-1])[path[-1]]=copy.deepcopy(new)
  selected[i]={'node_id':i,'owner':f,'path':list(path),'old':copy.deepcopy(old),'new':copy.deepcopy(new)}
 inverse=copy.deepcopy(out);ids=base.defs_raw(inverse)
 for z in selected.values():p=z['path'];at(ids[z['owner']],p[:-1])[p[-1]]=z['old']
 need(canon(inverse)==canon(src) and base.wire_from_direct(out)[1]==ports,'E_DIFF','whole original inverse and stable ports exact')
 lock.validate(out,provenance,base)
 return out,copy.deepcopy(reg),list(selected.values())
