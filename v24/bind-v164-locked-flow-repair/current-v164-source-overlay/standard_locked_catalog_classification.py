"""Finite independently approved catalog local map/record classification
coverage. Static checked local pattern, independent CSV projection, frozen
catalog predictions and actual source/IR branch/goal verification. No new
input approval or global unreachability."""
from pathlib import Path
import csv,io,itertools,tempfile
from experiments.object_view import Error,need,sha,canon
from standard_goal_workflow import raw,save,prior
from goal_leaf_profile import selector
import standard_locked_typed_goal_review as typed
import standard_locked_workflow_goal_review as flow
import standard_locked_dual_guard_repair as repair
import standard_locked_dual_guard_alignment as render
import flow_diagram as graph
SCHEMA='bind.standard-locked-catalog-classification-v1'
PINS={'repair':'73c5583699c7d0739e050fe9489aa906e935b51f04717db07591c36b419177a8','render':'2db19e29c3fc083ac453fafcb82af68d8165018bda3e3b359590dc6f8cf252bd','graph':'4b36382cbb34f2b1baf659732d54c4e24b1ffad4f19c0483295ef3aba5651fa5','typed':repair.PINS['typed'],'flow':repair.PINS['flow']}
ORD=['po','sku','due','weight_kg','unit_price'];REC=['receipt','date','po','sku','weight_kg','unit_price','note']
def register(subs):
 p=subs.add_parser('standard-locked-catalog-classification',help='automatically plan missing bounded local map membership/record equality coverage in approved finite input catalogue; actual selected witnesses only')
 for k in ('workspace','pin','request','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--request-sha256',required=True);p.add_argument('--max-actual-witnesses',type=int,default=4);p.add_argument('--trace-limit',type=int,default=16384);p.add_argument('--budget',type=int,default=4000000)
def ref(n):return {'op':'ref','id':n}
def const(n):return {'op':'const','value':n}
def prim(n,*args):return {'op':'prim','name':n,'args':list(args)}
def bind(n,v):return {'op':'bind','target':n,'value':v}
def refid(x):return x.get('id')if type(x)is dict and set(x)=={'op','id'}and x['op']=='ref'and type(x['id'])is str else None
def args(x,n,count):
 return x['args']if type(x)is dict and x.get('op')=='prim'and x.get('name')==n and type(x.get('args'))is list and len(x['args'])==count else None
def local_shapes(fn):
 """Find supported nested classifier by structure, not supplied PC/NodeID.
 Names of business columns are an explicit CSV projection boundary."""
 for j,loop in enumerate(fn['body']):
  if not j or loop.get('op')!='activate'or loop.get('mode')!='keep'or loop.get('else')!=[]:continue
  q=args(loop.get('cond'),'lt',2)
  if not q or not refid(q[0]) or not args(q[1],'len',1):continue
  ix=refid(q[0]);listp=refid(args(q[1],'len',1)[0]);bb=loop['body']
  if not listp or not bb or fn['body'][j-1]!=bind(ix,const(0))or bb[-1]!=bind(ix,prim('add',ref(ix),const(1))):continue
  for h,outer in enumerate(bb[:-1]):
   if outer.get('op')!='activate'or outer.get('mode')!='once'or not outer.get('else')or len(outer['else'])!=2 or any(x.get('op')!='bind'for x in outer['body']):continue
   z=args(outer.get('cond'),'not',1);has=args(z[0],'has',2)if z else None
   if not has or not all(refid(x)for x in has):continue
   mapp,po=map(refid,has);ob,inner=outer['else']
   if ob.get('op')!='bind'or ob.get('value')!=prim('get',ref(mapp),ref(po))or inner.get('op')!='activate'or inner.get('mode')!='once'or any(x.get('op')!='bind'for x in inner['body']):continue
   order=ob['target'];ne=args(inner.get('cond'),'ne',2)
   if not ne or ne[0]!=prim('get',ref(order),const('sku'))or not refid(ne[1]):continue
   sku=refid(ne[1]);pre=bb[:h]
   if any(x.get('op')!='bind'for x in pre)or any(x.get('op')!='bind'for x in bb[h+1:]):continue
   line_b=[(i,x['target'])for i,x in enumerate(pre)if x.get('value')==prim('get',ref(listp),ref(ix))]
   if len(line_b)!=1:continue
   li,line=line_b[0];pos=[i for i,x in enumerate(pre)if x==bind(po,prim('get',ref(line),const('po')))];sk=[i for i,x in enumerate(pre)if x==bind(sku,prim('get',ref(line),const('sku')))]
   if not(len(pos)==len(sk)==1 and li<pos[0]<sk[0]<h):continue
   if len({ix,line,po,sku,order,listp,mapp})!=7:continue
   ports=fn['ports'];lt=ports.get(listp,{}).get('type',{});mt=ports.get(mapp,{}).get('type',{})
   if type(lt)is not dict or type(mt)is not dict:continue
   lr=lt.get('list',{});mr=mt.get('map',{})
   if type(lr)is not dict or type(mr)is not dict:continue
   lf=lr.get('record',{});mf=mr.get('record',{})
   if not all(lf.get(k)=='text'for k in ('po','sku','receipt'))or mf.get('sku')!='text':continue
   yield {'loop_index':j,'classification_index':h,'line_index':li,'po_index':pos[0],'sku_index':sk[0],'index':ix,'line':line,'po':po,'sku':sku,'order':order,'list_port':listp,'map_port':mapp,'tail_index':len(bb)-1}
def shape(t,snap,owner):
 import standard_direct_large as direct
 ds=direct.defs_raw(snap['source']);reg=snap['relation_report']['identity_registry'];app=snap['relation_report']['library_lock_provenance']['app']
 need(owner in ds and owner.split('::')[0]==app['id']+'@'+app['version'],'E_SCOPE','owned linked definition required')
 f=ds[owner];sh=list(local_shapes(f));need(len(sh)==1,'E_SCOPE','no unique simple map membership then nested record equality classifier')
 z=sh[0];j=z['loop_index'];h=z['classification_index'];lp=['body',j];outer=lp+['body',h];inner=outer+['else',1]
 ff=[q for q in t['ir']['functions']if q['id']==owner];need(len(ff)==1,'E_SCOPE','exact checked owner linked');ff=ff[0];code=ff['code'];names=ff['locals']
 pp=f['ports'];mp=pp[z['map_port']];rp=pp[z['list_port']]
 def slot(name):
  need(names.count(name)==1,'E_SCOPE','exact unique checked slot');return names.index(name)
 def form(p):
  q=[x for x in ff['ports']if x['id']==p['abi_name']];need(len(q)==1 and q[0]['type']==p['type']and q[0]['slot']==slot(p['abi_name']),'E_EVIDENCE','exact formal port/type/slot');return q[0]['slot']
 m=form(mp);l=form(rp);ix,line,po,sku,order=[slot(z[k])for k in ('index','line','po','sku','order')]
 def path(p):return prior.path_text(owner,p)
 def ins(p,op):
  q=[i for i in code if i['path']==path(p)and i['op']==op];need(len(q)==1,'E_SCOPE','unique checked instruction path');return q[0]
 def exact(end,patterns):
  c=code[end['pc']-len(patterns)+1:end['pc']+1];need(len(c)==len(patterns)and all(all(x.get(k)==v for k,v in pat.items())for x,pat in zip(c,patterns)),'E_SCOPE','checked classifier prefix differs from source')
  need(not any(i['op'] not in ('load','const','prim','bind','jump_false','jump')for i in c),'E_SCOPE','unsupported prefix opcode');return c
 def ld(n):return {'op':'load','a':n}
 def co(v):return {'op':'const','literal':v}
 def pr(n,b):return {'op':'prim','primitive':n,'b':b}
 def bd(n):return {'op':'bind','a':n}
 loop=ins(lp,'jump_false');start=ins(['body',j-1],'bind');tail=ins(lp+['body',z['tail_index']],'bind');back=ins(lp,'jump')
 lbind=ins(lp+['body',z['line_index']],'bind');pbind=ins(lp+['body',z['po_index']],'bind');sbind=ins(lp+['body',z['sku_index']],'bind')
 b1=ins(outer,'jump_false');ob=ins(outer+['else',0],'bind');b2=ins(inner,'jump_false')
 slices=[exact(start,[co(0),bd(ix)]),exact(loop,[ld(ix),ld(l),pr('len',1),pr('lt',2),{'op':'jump_false'}]),exact(lbind,[ld(l),ld(ix),pr('get',2),bd(line)]),exact(pbind,[ld(line),co('po'),pr('get',2),bd(po)]),exact(sbind,[ld(line),co('sku'),pr('get',2),bd(sku)]),exact(b1,[ld(m),ld(po),pr('has',2),pr('not',1),{'op':'jump_false'}]),exact(ob,[ld(m),ld(po),pr('get',2),bd(order)]),exact(b2,[ld(order),co('sku'),pr('get',2),ld(sku),pr('ne',2),{'op':'jump_false'}]),exact(tail,[ld(ix),co(1),pr('add',2),bd(ix)])]
 need(start['pc']+1==slices[1][0]['pc']and back['a']==slices[1][0]['pc']and back['pc']==tail['pc']+1 and loop['a']==back['pc']+1 and loop['pc']+1<=slices[2][0]['pc']and b1['a']==slices[6][0]['pc']and ob['pc']+1==slices[7][0]['pc'],'E_SCOPE','checked loop/else dispatch differs')
 writes={ix:[start['pc'],tail['pc']],line:[lbind['pc']],po:[pbind['pc']],sku:[sbind['pc']],order:[ob['pc']],m:[],l:[]}
 need(all([i['pc']for i in code if i['op']in ('bind','unbind')and i['a']==k]==sorted(v)for k,v in writes.items())and not any(a.get('bind_slot')in writes for i in code if i['op']=='match'for a in i['arms']),'E_SCOPE','checked formal/local producer may be rebound')
 # Within each selected prefix only its normal first instruction may be
 # externally entered. The false successor of membership is exact order bind.
 for c in slices:
  inside={x['pc']for x in c[1:]}
  for x in code:
   targets=[x['a']]if x['op']in ('jump','jump_false')else [a['target_pc']for a in x['arms']]if x['op']=='match'else[]
   need(not inside.intersection(targets),'E_SCOPE','alternate checked entry into local predicate prefix')
 def stable(p,kind):
  q=[i for i,r in reg['live'].items()if r['definition_id']==owner and r['path']==p and r['kind']==kind];need(len(q)==1,'E_SCOPE','stable classifier node identity ambiguous');return q[0]
 def site(p,i,role):return {'kind':role,'node_id':stable(p,'stmt'),'condition_node_id':stable(p+['cond'],'expr'),'path':i['path'],'pc':i['pc'],'true_successor_pc':i['pc']+1,'false_successor_pc':i['a']}
 return {'owner':owner,'loop':site(lp,loop,'loop_guard'),'membership':site(outer,b1,'missing_map_key'),'equality':site(inner,b2,'field_mismatch'),'map_port_id':z['map_port'],'map_port_abi':mp['abi_name'],'list_port_id':z['list_port'],'list_port_abi':rp['abi_name'],'checked_owner_pc_count':len(code),'checked_prefix_sha256':sha(slices),'scope':'checked local one-pass formal map/list classifier; independent CSV projection, normal complete actual traversal required, no whole root symbolic proof'}
def csvrows(x,header):
 need(type(x)is list and all(type(v)is int and 0<=v<=255 for v in x) and len(x)<=32768,'E_SCOPE','bounded concrete CSV bytes')
 try:r=list(csv.reader(io.StringIO(bytes(x).decode('utf-8'),newline=''),strict=True))
 except (UnicodeError,csv.Error)as e:raise Error('E_SCOPE','independent CSV parser unsupported')from e
 need(r and r[0]==header and all(len(row)==len(header)for row in r[1:]),'E_SCOPE','exact independent CSV header/row widths')
 return [dict(zip(header,row))for row in r[1:]]
def prediction(c,loc,root):
 x=c['args'];need(set(x)=={'year','month','orders','receipt_batches'}and type(x['receipt_batches'])is list and 1<=len(x['receipt_batches'])<=4 and c['entry']==root and c['expected'].get('case')=='Ok','E_SCOPE','approved successful exact CSV root input only')
 orders=csvrows(x['orders'],ORD);receipts=[v for b in x['receipt_batches']for v in csvrows(b,REC)]
 need(len(orders)<=32 and len(receipts)<=64 and len({r['po']for r in orders})==len(orders)and len({r['receipt']for r in receipts})==len(receipts),'E_SCOPE','bounded independent unique complete order/receipt rows')
 om={r['po']:r['sku']for r in orders};rp=[{'po':r['po'],'sku':r['sku'],'receipt':r['receipt']}for r in receipts]
 events=[];classify=[];cov=set()
 def add(s,v):events.append({'node_id':s['node_id'],'pc':s['pc'],'path':s['path'],'condition':v,'successor_pc':s['true_successor_pc']if v else s['false_successor_pc']})
 for r in rp:
  add(loc['loop'],True);m=r['po']not in om;add(loc['membership'],m);cov.add(loc['membership']['node_id']+':'+str(m).lower())
  if m:code='UNKNOWN_PO'
  else:
   s=om[r['po']]!=r['sku'];add(loc['equality'],s);cov.add(loc['equality']['node_id']+':'+str(s).lower());code='SKU_MISMATCH'if s else'MATCHED_FOR_CLASSIFICATION'
  classify.append({**r,'predicted_classification':code})
 add(loc['loop'],False)
 ev=c['expected']['value'];issues={q['receipt']:q['code']for q in ev['issues']if q['code']in ('UNKNOWN_PO','SKU_MISMATCH')};predissues={q['receipt']:q['predicted_classification']for q in classify if q['predicted_classification']!='MATCHED_FOR_CLASSIFICATION'}
 need(predissues==issues and ev['unmatched_count']==len(predissues) and ev['matched_count']==len(rp)-len(predissues),'E_SCOPE','local predicted classifications disagree with independent approved full business result; no coverage plan')
 return {'case_id':c['id'],'input_sha256':sha(x),'receipt_count':len(rp),'projected_order_skus':om,'projected_receipts':rp,'classifications':classify,'predicted_events':events,'predicted_coverage':sorted(cov),'independent_policy_output_sha256':sha(c['expected']),'independent_classification_crosscheck':'MATCH'}
def choose(rows,seed,objectives,maxactual):
 missing=set(objectives)-set(seed['predicted_coverage']);candidates=[r for r in rows if r['case_id']!=seed['case_id']]
 if not missing:return {'status':'NO_PREDICTED_GAPS_IN_SELECTED_CLASSIFIER','missing_after_predicted_seed':[],'selected_case_ids':[],'minimum_case_count':0}
 for n in range(1,min(len(candidates),maxactual)+1):
  good=[q for q in itertools.combinations(candidates,n)if missing<=set().union(*(set(x['predicted_coverage'])for x in q))]
  if good:
   best=min(good,key=lambda a:(sum(r['receipt_count']for r in a),tuple(sorted(r['case_id']for r in a))))
   return {'status':'MINIMUM_IN_COMPLETE_DECLARED_PREDICTED_CATALOG','missing_after_predicted_seed':sorted(missing),'selected_case_ids':[r['case_id']for r in best],'minimum_case_count':n,'minimum_count_alternatives':len(good),'tie_break':'smallest total receipt rows then lex case ids','scope':'exact enumerated declared finite known input catalogue only'}
 if not missing:return {'status':'NO_PREDICTED_GAPS_IN_SELECTED_CLASSIFIER','missing_after_predicted_seed':[],'selected_case_ids':[],'minimum_case_count':0}
 return {'status':'UNKNOWN','missing_after_predicted_seed':sorted(missing),'selected_case_ids':[],'reason':'no complete witness set in selected finite input/budget; no global unreachability'}
def projection(a,loc):
 def scalar(r,k):
  q=r.get('fields',{}).get(k);need(type(q)is dict and set(q)=={'kind','value'}and q['kind']=='text'and type(q['value'])is str,'E_SCOPE','actual projected record field omitted');return q['value']
 m=a['inputs'].get(loc['map_port_abi']);l=a['inputs'].get(loc['list_port_abi'])
 need(type(m)is dict and m.get('kind')=='map'and type(m.get('entry_count'))is int and type(m.get('entries_prefix'))is dict and m['entry_count']==len(m['entries_prefix']),'E_SCOPE','actual map key prefix incomplete')
 need(type(l)is dict and l.get('kind')=='list'and type(l.get('length'))is int and type(l.get('prefix'))is list and l['length']==len(l['prefix']),'E_SCOPE','actual receipt prefix incomplete')
 return {'order_skus':{k:scalar(v,'sku')for k,v in m['entries_prefix'].items()},'receipts':[{k:scalar(v,k)for k in ('po','sku','receipt')}for v in l['prefix']],'scope':'complete retained selected scalar fields/key count only; map witness and unrelated nested values omitted, not full typed equality'}
def goal_result(doc,g,typ,value):
 q=[x for x in doc['cases']if x['input_sha256']==sha(g['args'])];need(len(q)==1,'E_PIN','unique approved independent final case')
 obs=q[0]['observations'];tags={}
 for ch in doc['channels']:
  p=tuple(selector(ch)['value_path']);w=obs[ch['id']][0]['value']
  if p[-1]=='case':tags[p]=w
 rows=[]
 for ch in doc['channels']:
  p=selector(ch)['value_path'];w=obs[ch['id']][0]['value'];st,x,proof,why=typed.resolve_path(typ,value,p,tags)
  rows.append({'channel':ch['id'],'path':p,'expected':w,'actual':x,'status':'MATCH'if st=='VALUE'and type(w)is type(x)and w==x else'CONFLICT'if st in ('VALUE','BLOCKED_BY_CASE_CONFLICT','ABSENT')else'UNKNOWN','reason':why})
 return {'case_id':q[0]['id'],'status':'UNKNOWN'if any(x['status']=='UNKNOWN'for x in rows)else'CONFLICT'if any(x['status']=='CONFLICT'for x in rows)else'MATCH','observations':rows}
def actual(t,loc,c,pred,g,doc,p,a):
 p.mkdir();ap=save(p/'args.json',c['args']);xs=[]
 for n,file,key,d in [('source',t['sp'],'--expect-source-sha',t['s']),('ir',t['ip'],'--expect-ir-sha',t['h'])]:
  v,rc=prior.command(None,n,[t['core'],'run'if n=='source'else'run-ir',file,key,d,'--args-file',ap,'--revision',t['rev'],'--budget',a.budget,'--trace-limit',a.trace_limit])
  if rc or not v or not v.get('ok')or v.get('status')!='returned':return {'case_id':c['id'],'status':'UNKNOWN','reason':'actual normal return unavailable'}
  need(v['entry']==t['root']and v['revision']==t['rev']and v['checked_ir_sha256']==t['h']and v['input_raw_sha256']==raw(file)and v['trace']['program'].get('source_sha256'if n=='source'else'checked_ir_sha256')==d,'E_PIN','actual exact source/IR transport')
  xs.append(v)
 x,y=xs;need(prior.outcome(x)==prior.outcome(y)and x['value']==y['value']and {k:v for k,v in x['trace'].items()if k!='program'}=={k:v for k,v in y['trace'].items()if k!='program'},'E_EVIDENCE','actual source/IR disagrees')
 root=t['ir']['functions'][t['ir']['entry']];need(typed.check_type(root['returns'])and typed.validate_value(root['returns'],x['value']),'E_EVIDENCE','actual closed typed root')
 independent=goal_result(doc,g,root['returns'],x['value']);policy='MATCH'if x['value']==c['expected']else'CONFLICT'
 life=[flow.lifecycle(t,z,a.trace_limit)for z in xs];tr=x['trace'];res={'case_id':c['id'],'input_sha256':pred['input_sha256'],'status':'UNKNOWN','actual_source_ir_agreement':True,'actual_policy_full_result_status':policy,'actual_independent_final_goal':independent,'actual_result_sha256':sha(x['value']),'actual_source_trace_sha256':sha(x['trace']),'actual_ir_trace_sha256':sha(y['trace']),'actual_retained_events':len(tr['events']),'actual_total_events':tr['total_events'],'actual_branch_events':[],'actual_coverage':[]}
 if None not in life:
  acts,returns=life[0];own=[v for v in acts.values()if v['definition']==loc['owner']]
  if len(own)==1:
   act=own[0];lookup={(s['pc'],s['path']):s for s in (loc['loop'],loc['membership'],loc['equality'])};events=[]
   for e in tr['events']:
    if e['kind']!='branch'or e['context']!=act['context']or (e['pc'],e['path'])not in lookup:continue
    s=lookup[(e['pc'],e['path'])];events.append({'node_id':s['node_id'],'pc':e['pc'],'path':e['path'],'condition':e['condition'],'successor_pc':e['successor_pc'],'seq':e['seq'],'context':e['context']})
   got=[{k:v for k,v in e.items()if k not in ('seq','context')}for e in events];res['actual_branch_events']=events;res['actual_owner_context']=act['context'];res['actual_owner_activation_seq']=act['seq'];res['actual_owner_return_seq']=returns[act['context']]['seq']
   try:
    v=projection(act,loc);res['actual_selected_carrier_projection']=v;carrier=v['order_skus']==pred['projected_order_skus']and v['receipts']==pred['projected_receipts']
   except Error as e:
    if e.code!='E_SCOPE':raise
    carrier=False;res['carrier_unknown_reason']=str(e)
   res['carrier_selected_projection_status']='MATCH'if carrier else'UNKNOWN_OR_CONFLICT'
   if got==pred['predicted_events']and carrier:
    res['actual_coverage']=sorted({e['node_id']+':'+str(e['condition']).lower()for e in got if e['node_id']!=loc['loop']['node_id']});res['status']='MATCH'if policy==independent['status']=='MATCH'else'CONFLICT'
   elif got!=pred['predicted_events']:res['status']='CONFLICT';res['reason']='actual complete selected path differs from frozen local prediction'
 if res['status']=='UNKNOWN'and 'reason'not in res:res['reason']='complete actual selected branch lifecycle and carrier projection not available'
 save(p/'actual-branch-witness.json',res);return res
def diagram(loc,seed,selection,actuals,predictions,unexecuted):
 a=graph.attr;lines=['digraph BindCatalogue {','graph '+a(rankdir='TB',labelloc='t',label='有限已批准输入 · 自动分支覆盖规划\n蓝色预测 / 绿色实测 / 灰色未证明',bgcolor='white',fontname='sans-serif',fontsize=15,ranksep=.34,nodesep=.24,pad=.16)+';','node '+a(shape='box',style='rounded,filled',fontname='sans-serif',fontsize=11,margin='.12,.08')+';']
 def node(n,label,color,fill,shape='box'):lines.append(n+' '+a(label=label,color=color,fillcolor=fill,shape=shape)+';')
 def edge(x,y,label='',style='solid',**kw):lines.append(x+' -> '+y+' '+a(label=label,style=style,fontname='sans-serif',fontsize=9,**kw)+';')
 def same(*x):lines.append('{rank=same;'+';'.join(x)+';}')
 node('owner','当前 checked IR 局部条件结构\n'+loc['owner'].split('::')[-1]+' · '+loc['loop']['node_id']+' 循环','#64748B','#F1F5F9')
 node('has','PO 未找到？\n'+loc['membership']['node_id']+' PC '+str(loc['membership']['pc']),'#2563EB','#EFF6FF')
 node('sku','SKU 不一致？\n'+loc['equality']['node_id']+' PC '+str(loc['equality']['pc']),'#2563EB','#EFF6FF')
 for n,label in [('unknown','独立分类 UNKNOWN_PO'),('wrongsku','独立分类 SKU_MISMATCH'),('matched','独立匹配分类')]:node(n,label,'#64748B','#F1F5F9')
 edge('owner','has','局部静态');edge('has','unknown','true');edge('has','sku','false');same('unknown','sku');edge('sku','wrongsku','true');edge('sku','matched','false');same('wrongsku','matched')
 names={loc['membership']['node_id']:'PO 未找到',loc['equality']['node_id']:'SKU 不一致'}
 def cov(z):
  return '；'.join(names.get(x.split(':')[0],x.split(':')[0])+'='+x.split(':')[1]for x in z)
 node('separate','以下是独立已批准有限输入的覆盖规划\n局部预测，不是上述结构的运行轨迹','#64748B','#F1F5F9',shape='note')
 edge('wrongsku','separate',style='invis');edge('matched','separate',style='invis')
 node('seed','预测基线 '+seed['case_id']+'\n预计未覆盖：'+cov(selection['missing_after_predicted_seed']),'#2563EB','#EFF6FF')
 edge('separate','seed',style='invis')
 selected=', '.join(selection['selected_case_ids'])or'无已选见证'
 if selection.get('minimum_case_count')is not None:
  memo='最少 '+str(selection['minimum_case_count'])+' 个；'+str(selection.get('minimum_count_alternatives',0))+' 个最小组合\n按收货行数、case ID 选，不是唯一可行输入'
 else:memo='未知：有限目录或预算不足'
 node('plan','预测新增见证 '+selected+'\n'+memo,'#2563EB','#EFF6FF');edge('seed','plan','冻结计划，不是实际','dashed')
 labels=[]
 for i,x in enumerate(actuals):
  st=x['status'];ok=st=='MATCH';n='actual'+str(i);labels.append(n)
  node(n,'实际 '+x['case_id']+' · '+st+'\n'+(cov(x.get('actual_coverage',[]))or'控制证据 UNKNOWN')+'\n完整事件 '+str(x.get('actual_retained_events','?'))+'/'+str(x.get('actual_total_events','?'))+'；独立结果 '+x.get('actual_policy_full_result_status','UNKNOWN'), '#14804A'if ok else'#64748B','#ECFDF3'if ok else'#F1F5F9')
  edge('plan',n,'source / IR 核对','dashed')
 if labels:same(*labels)
 node('unexecuted','未执行候选（实际覆盖 UNKNOWN）\n'+('\n'.join(unexecuted)or'无'),'#64748B','#F1F5F9',shape='note')
 for n in labels:edge(n,'unexecuted',style='invis')
 if not labels:edge('plan','unexecuted',style='invis')
 node('note','范围：已批准有限目录 + 局部分类。\n相对已实测基线新增覆盖；不是全局可达性证明。\n未重跑完整原25 Gate，也不声称 Gate 漏测。','#64748B','#F1F5F9',shape='note')
 edge('unexecuted','note',style='invis');lines.append('}');return ('\n'.join(lines)+'\n').encode()
def invoke(a,Workspace,exact_config,read_json,cli):
 need(all(raw(m.__file__)==PINS[k]for k,m in [('repair',repair),('render',render),('graph',graph),('typed',typed),('flow',flow)]),'E_ENGINE','exact existing actual transport/goal/renderer')
 cfg=exact_config(a.workspace);need(cfg['kind']=='flat'and cfg.get('edit_profile')==typed.PROFILE,'E_SCOPE','exact locked ordinary pure current authority')
 need(1<=a.max_actual_witnesses<=4 and 1<=a.trace_limit<=16384 and 1<=a.budget<=5000000,'E_RESOURCE','bounded actual resources')
 r=read_json(a.request);rh=raw(a.request);need(type(r)is dict and set(r)=={'schema','owner_definition','seed_case_id','catalog_case_ids','independent_final_goals'}and r['schema']==SCHEMA and rh==a.request_sha256,'E_INPUT','exact explicit catalog and source owner, no trace or branch NodeID')
 ids=r['catalog_case_ids'];gs=r['independent_final_goals'];need(type(ids)is list and 1<=len(ids)<=8 and all(type(x)is str for x in ids)and len(set(ids))==len(ids) and r['seed_case_id']in ids and type(gs)is list and 1<=len(gs)<=16,'E_SCOPE','bounded approved exact case catalog')
 need(not a.output.exists(),'E_OUTPUT','new private evidence directory');repair.disk_guard(a.output.parent);out=a.output;out.mkdir();ws=Workspace(cfg,write=False)
 try:
  pin=read_json(a.pin);snap=ws.read(pin);scope=typed.scope(ws,snap);gate=snap['gate'];policy={c['id']:c for c in ws.impl.policy.doc['cases']};need(len(policy)==len(ws.impl.policy.doc['cases']) and all(i in policy for i in ids),'E_SCOPE','only original independently approved concrete policy cases')
  views,pins=typed.previous.goal_views(cli,gs);by={sha(g['args']):g for g in gs};need(len(by)==len(gs) and all(sha(policy[i]['args'])in by and (views[by[sha(policy[i]['args'])]['id']]['root_def_id']==policy[i]['entry'])for i in ids),'E_SCOPE','each bounded catalog case must also be in full supplied independent final-goal catalogue')
  loc=None;pred=[];seed=None;sel=None;acts=[];why=None;receipt=None
  with tempfile.TemporaryDirectory(prefix='checked-catalog-',dir=out)as td:
   t=repair.compact_transport(ws,snap['source'],pin['revision'],{'standard_source_sha256':sha(snap['source']),'transport_source_sha256':gate['transport_source_sha256'],'checked_ir_sha256':gate['checked']['checked_ir_sha256']},Path(td)/'transport');receipt=t['receipt']
   try:
    loc=shape(t,snap,r['owner_definition']);pred=[prediction(policy[i],loc,t['root'])for i in ids];seed=next(x for x in pred if x['case_id']==r['seed_case_id']);objectives=[s['node_id']+':'+str(v).lower()for s in (loc['membership'],loc['equality'])for v in (False,True)];sel=choose(pred,seed,objectives,a.max_actual_witnesses)
   except Error as e:
    if e.code!='E_SCOPE':raise
    why=str(e)
   plan={'program':pin,'request_sha256':rh,'original_policy_sha256':scope['approved_policy_sha256'],'independent_goal_pins':pins,'checked_classifier':loc,'declared_catalog_ids':ids,'predictions':pred,'selection':sel,'reason':why,'no_current_actual_execution_yet':True}
   pp=save(out/'frozen-predictions-before-actual.json',plan);ph=raw(pp)
   if seed is not None and sel is not None:
    for i in [seed['case_id']]+(sel['selected_case_ids']if sel['status']=='MINIMUM_IN_COMPLETE_DECLARED_PREDICTED_CATALOG'else[]):
     if acts and acts[0]['status']!='MATCH':break
     repair.disk_guard(out);need(raw(pp)==ph,'E_PIN','frozen plan changed')
     pr=next(x for x in pred if x['case_id']==i);g=by[pr['input_sha256']];acts.append(actual(t,loc,policy[i],pr,g,views[g['id']],out/('actual-'+str(len(acts))),a))
  need(ws.read(pin)==snap and typed.scope(ws,snap)==scope and typed.previous.goal_views(cli,gs)[1]==pins and raw(a.request)==rh and raw(pp)==ph,'E_STALE','original authority, goal or plan changed')
  actual_seed=acts[0]['actual_coverage']if acts and acts[0]['status']=='MATCH'else[];gained=sorted(set().union(*(set(x['actual_coverage'])for x in acts[1:]if x['status']=='MATCH'))-set(actual_seed)) if acts else []
  complete=bool(sel and sel['status']=='MINIMUM_IN_COMPLETE_DECLARED_PREDICTED_CATALOG' and len(acts)==1+len(sel['selected_case_ids'])and all(x['status']=='MATCH'for x in acts)and set(sel['missing_after_predicted_seed'])<=set(gained))
  view={'program':pin,'checked_classifier':loc,'selection':sel,'predictions':pred,'actuals':acts,'actual_new_coverage':gained,'unexecuted_catalog_cases':[i for i in ids if i not in {x['case_id']for x in acts}],'reason':why}
  vp=save(out/'alignment-view.json',view);files={'view_sha256':raw(vp)}
  if loc and seed and sel:
   dot=out/'coverage.dot';svg=out/'coverage.svg';dot.write_bytes(diagram(loc,seed,sel,acts,pred,view['unexecuted_catalog_cases']));svg.write_bytes(render.safe_svg(dot.read_bytes()));files.update(dot_sha256=raw(dot),svg_sha256=raw(svg))
  z={'ok':True,'schema':'bind.standard-locked-catalog-classification-report-v1','program':pin,'status':'VERIFIED_NEW_LOCAL_CATALOG_COVERAGE'if complete else'UNKNOWN','original_policy_sha256':scope['approved_policy_sha256'],'independent_goal_pins':pins,'actual_transport':receipt,'plan':plan,'prediction_sha256':ph,'actuals':acts,'actual_new_coverage':gained,'alignment':files,'unexecuted_catalog_cases':view['unexecuted_catalog_cases'],'approval_granted':False,'publication':'NOT_PUBLISHED','scope':'local classifier and selected finite already-approved concrete input catalogue; missing relative to actually verified seed, not all-Gate coverage or arbitrary global reachability'}
  save(out/'standard-locked-catalog-classification.json',z);return z,0
 finally:ws.close()
