"use strict";
// Actual immutable bundle symbolic solver. Fixed input shape, exact i64 text,
// source-linked visit selection, no arbitrary JSON editing or business grant.
let syState=null,syEpoch=0;
function syEnabled(){return !ui.session?.historical&&((ui.session?.symbolic_bundle_enabled===true&&ui.session?.symbolic_bundle_mode===true)||(typeof acEnabled==='function'&&acEnabled()));}
function sySame(p){return JSON.stringify(p)===JSON.stringify(ui.pin);}
function syCurrent(s){return s&&syState===s&&sySame(s.pin)&&syEnabled();}
function syClear(){syEpoch++;for(const id of ['sy-witness','sy-predicted','sy-actual','sy-goal'])$(id).replaceChildren();}
function resetTypedSymbolic(){if(typeof resetApprovedCatalog==='function')resetApprovedCatalog();syState=null;syClear();show('sy-open',syEnabled());text('sy-open',typeof acEnabled==='function'&&acEnabled()?'独立批准输入目录覆盖':'独立只读 bundle 符号搜索');show('sy-panel',false);for(const id of ['sy-input-tree','sy-visits','sy-constraints'])$(id).replaceChildren();text('sy-status','');}
function syInvalidate(){if(typeof invalidateApprovedCatalog==='function')invalidateApprovedCatalog();if(!syState)return;syClear();text('sy-status','形状、范围、访问或预算已变化；旧证据不再适用。');}
function syInput(role,kind='text',v=''){let input=element('input');input.type=kind;input.value=v;input.dataset.syRole=role;input.addEventListener('input',syInvalidate);input.addEventListener('change',syInvalidate);return input;}
function syLabel(s,e){const d=element('label',s);d.append(e);return d;}
function syOption(s,v){const o=element('option',s);o.value=String(v);return o;}
function sySelect(role,options){const s=element('select');s.dataset.syRole=role;for(const [t,v]of options)s.append(syOption(t,v));s.value=String(options[0][1]);s.addEventListener('change',syInvalidate);return s;}
function syNode(t,label,depth=0){const s=syState;if(depth>8||++s.nodes>512)throw Error('输入表单结构超出明确预算。');const row=element('div',null,'sy-node');row.dataset.syField=label;row.append(element('strong',label));const n={type:t,row,children:[],items:[]};
 if(typeof t==='string'){
  if(t==='i64'){
   n.base=syInput('base','text','0');n.range=syInput('range','checkbox');n.min=syInput('min','text','0');n.max=syInput('max','text','0');
   row.append(syLabel('起始整数',n.base),syLabel('使用符号范围',n.range),syLabel('整数下界',n.min),syLabel('整数上界',n.max));n.min.disabled=true;n.max.disabled=true;
   n.range.addEventListener('change',()=>{n.min.disabled=!n.range.checked;n.max.disabled=!n.range.checked;syInvalidate();});
  }else if(t==='text'){n.base=syInput('text','text','');row.append(syLabel('固定文本',n.base));}
  else if(t==='bool'){n.base=sySelect('bool',[['false','false'],['true','true']]);row.append(syLabel('固定真假',n.base));}
  else if(t==='unit')row.append(element('p','固定空值 null'));
  else throw Error('不支持的输入类型。');
  return n;
 }
 if(t.record){for(const [k,v]of Object.entries(t.record)){const child=syNode(v,k,depth+1);n.children.push({k,child});row.append(child.row);}return n;}
 const kind=t.list?'list':t.map?'map':null;if(!kind)throw Error('不支持的外部结构输入。');n.kind=kind;
 n.box=element('div',null,'sy-children');n.box.dataset.syContainer=kind;row.append(n.box);
 const addItem=()=>{
  if(n.items.length>=8)throw Error('每个结构最多8个明确元素。');
  const item=element('div',null,'sy-item'),child=syNode(t[kind],kind==='map'?'值':'元素',depth+1);item.dataset.syItem=kind;
  const q={item,child};if(kind==='map'){q.key=syInput('key','text','');item.append(syLabel('固定键文本',q.key));}
  item.append(child.row,button('移除',()=>{n.items=n.items.filter(v=>v!==q);syItems(n);syInvalidate();},'secondary'));n.items.push(q);syItems(n);syInvalidate();
 };n.addItem=addItem;const add=button(kind==='map'?'+ 固定Map键':'+ 固定列表元素',addItem,'secondary');add.dataset.syAdd=kind;row.append(add);return n;
}
function syItems(n){n.box.replaceChildren(...n.items.map((q,i)=>{q.item.dataset.syIndex=String(i);return q.item;}));}
function syInteger(v){if(!/^-?(?:0|[1-9][0-9]*)$/.test(v)||v.length>20)throw Error('请填写精确 i64 整数。');const x=BigInt(v);if(x<-(1n<<63n)||x>((1n<<63n)-1n))throw Error('i64 超出范围。');return v;}
function syEncode(n,path,axes,count){if(++count.n>256)throw Error('固定输入结构超过256节点。');const t=n.type;
 if(typeof t==='string'){
  if(t==='i64'){const v=syInteger(n.base.value);if(n.range.checked){const lo=syInteger(n.min.value),hi=syInteger(n.max.value);if(BigInt(lo)>BigInt(v)||BigInt(v)>BigInt(hi))throw Error('起始整数必须位于明确范围内。');axes.push('{"path":'+JSON.stringify(path)+',"min":'+lo+',"max":'+hi+'}');}return v;}
  if(t==='text')return JSON.stringify(n.base.value);if(t==='bool')return n.base.value==='true'?'true':'false';return 'null';
 }
 if(t.record)return '{'+n.children.map(({k,child})=>JSON.stringify(k)+':'+syEncode(child,path.concat(k),axes,count)).join(',')+'}';
 if(n.kind==='list')return '['+n.items.map((q,i)=>syEncode(q.child,path.concat(i),axes,count)).join(',')+']';
 const seen=new Set();return '{'+n.items.map(q=>{const k=q.key.value;if(seen.has(k))throw Error('Map键不得重复。');seen.add(k);return JSON.stringify(k)+':'+syEncode(q.child,path.concat(k),axes,count);}).join(',')+'}';
}
function syRenderVisits(){if(syState)$('sy-visits').replaceChildren(...syState.visits.map(x=>x.row));}
function syVisitValues(q){const c=syState.info.control_sites[Number(q.site.value)];q.val.replaceChildren();for(let i=0;i<c.values.length;i++)q.val.append(syOption(c.kind==='branch'?'条件 '+String(c.values[i]):c.values[i],i));q.val.value='0';}
function syAddVisit(){const s=syState;if(!syCurrent(s)||s.visits.length>=64)throw Error('最多64次明确受选访问。');const row=element('div',null,'tp-domain-row'),site=element('select'),val=element('select');site.dataset.syVisit='site';val.dataset.syVisit='value';
 for(let i=0;i<s.info.control_sites.length;i++){const v=s.info.control_sites[i];site.append(syOption(v.def_id+' · PC '+v.pc+' · '+v.kind+' · '+v.source_path,i));}
 site.value='0';const q={row,site,val};syVisitValues(q);
 site.addEventListener('change',()=>{syVisitValues(q);syInvalidate();});val.addEventListener('change',syInvalidate);
 const move=delta=>{const i=s.visits.indexOf(q),j=i+delta;if(i<0||j<0||j>=s.visits.length)return;[s.visits[i],s.visits[j]]=[s.visits[j],s.visits[i]];syRenderVisits();syInvalidate();};
 row.append(syLabel('真实 linked 位置',site),syLabel('期望访问',val),button('上移',()=>move(-1),'secondary'),button('下移',()=>move(1),'secondary'),button('移除',()=>{s.visits=s.visits.filter(v=>v!==q);syRenderVisits();syInvalidate();},'secondary'));s.visits.push(q);syRenderVisits();syInvalidate();
}
function syRenderConstraints(){if(syState)$('sy-constraints').replaceChildren(...syState.constraints.map(x=>x.row));}
function syTemplateText(t){return t.length?t.map(x=>typeof x==='string'?'.'+x:x.kind==='map_key'?'[Map键]':'[列表索引]').join(''):'返回值';}
function syConstraintFields(q){const t=syState.info.result_i64_paths[Number(q.path.value)];q.dynamic=[];q.box.replaceChildren();for(const x of t)if(typeof x!=='string'){const e=syInput(x.kind,'text',x.kind==='list_index'?'0':'');q.dynamic.push(e);q.box.append(syLabel(x.kind==='map_key'?'明确返回Map键':'明确返回列表索引',e));}}
function syAddConstraint(){const s=syState;if(!syCurrent(s)||!s.info.result_i64_paths.length||s.constraints.length>=16)throw Error('没有可选整数结果路径或超过16项。');const row=element('div',null,'tp-domain-row'),path=element('select');path.dataset.syConstraint='path';
 for(let i=0;i<s.info.result_i64_paths.length;i++)path.append(syOption(syTemplateText(s.info.result_i64_paths[i]),i));path.value='0';
 const op=sySelect('result-op',[['等于','='],['≥','ge'],['≤','le'],['>','gt'],['<','lt']]);const val=syInput('result-value','text','0'),box=element('div');const q={row,path,op,val,box};syConstraintFields(q);path.addEventListener('change',()=>{syConstraintFields(q);syInvalidate();});
 row.append(syLabel('真实返回整数叶路径',path),box,syLabel('搜索比较',op),syLabel('整数目标值',val),button('移除',()=>{s.constraints=s.constraints.filter(x=>x!==q);syRenderConstraints();syInvalidate();},'secondary'));s.constraints.push(q);syRenderConstraints();syInvalidate();
}
function syPacket(returnParts=false){const s=syState;if(!syCurrent(s)||(!returnParts&&!s.visits.length))throw Error('打开真实当前bundle并选择明确控制访问。');const axes=[],count={n:0};
 const baseline='{'+s.ports.map(({id,node})=>JSON.stringify(id)+':'+syEncode(node,[id],axes,count)).join(',')+'}';if(!axes.length||axes.length>16)throw Error('明确1至16个整数符号范围。');
 const visits=s.visits.map(q=>{const site=s.info.control_sites[Number(q.site.value)],i=Number(q.val.value);if(!site||!Number.isInteger(i)||i<0||i>=site.values.length)throw Error('实际控制位置与期望值不符。');return {def_id:site.def_id,pc:site.pc,source_path:site.source_path,kind:site.kind,value:site.values[i]};});
 const constraints=s.constraints.map(q=>{let k=0;const path=s.info.result_i64_paths[Number(q.path.value)].map(x=>{if(typeof x==='string')return x;const v=q.dynamic[k++].value;if(x.kind==='map_key')return v;if(!/^(0|[1-9][0-9]*)$/.test(v)||Number(v)>255)throw Error('明确有界列表索引0至255。');return Number(v);});return '{"path":'+JSON.stringify(path)+',"op":'+JSON.stringify(q.op.value==='='?'eq':q.op.value)+',"value":'+syInteger(q.val.value)+'}';});
 if(returnParts)return {baseline,axes,visits,constraints};
 const bound=(id,lo,hi)=>{const s=$(id).value,v=Number(s);if(!/^[0-9]+$/.test(s)||!Number.isInteger(v)||v<lo||v>hi)throw Error('明确有界求解预算。');return v;};
 return {pin:s.pin,request_json:'{"schema":"bind.typed-symbolic-witness-v1","baseline":'+baseline+',"axes":['+axes.join(',')+'],"target":'+JSON.stringify(visits)+',"result_constraints":['+constraints.join(',')+']}',max_states:bound('sy-max-states',1,50000),max_solver_queries:bound('sy-max-queries',1,128),solver_ms:bound('sy-solver-ms',1,1000),loop_backedges:bound('sy-loops',0,16),trace_limit:bound('sy-trace',1,16384)};
}
async function syOpen(){if(!syEnabled())throw Error('本机未授权只读bundle符号搜索。');const pin=ui.pin;resetTypedSymbolic();const catalog=typeof acEnabled==='function'&&acEnabled();const info=await post(catalog?'/api/approved-catalog-info':'/api/typed-symbolic-info',{pin});if(!sySame(info.program)||!sySame(pin))return;
 syState={pin,info,ports:[],visits:[],constraints:[],nodes:0};show('sy-panel',true);text('sy-heading',catalog?'真实多包程序 · 独立批准目录覆盖':'真实多包程序 · 符号范围搜索');text('sy-notice',catalog?'只在本机已核验的具体输入目录内求预测最小集合，再真实核验批准。符号域不等于批准域，也不是全域最优。':'固定结构与明确整数叶范围，求解器找一个候选，再真实原 bundle/独立 IR 核验。不是穷举，不证明不可达，不是业务批准。');for(const [id,v]of [['sy-max-states','10000'],['sy-max-queries','128'],['sy-solver-ms','500'],['sy-loops','8'],['sy-trace','4096']])$(id).value=v;text('sy-root','实际 linked 入口 '+info.entry+' · '+info.checked_definition_count+' 定义 · checked IR '+info.checked_ir_sha256.slice(0,16)+'…');
 for(const p of info.ports){const node=syNode(p.type,p.id);node.row.dataset.syPort=p.id;syState.ports.push({id:p.id,node});$('sy-input-tree').append(node.row);}
 syAddVisit();show('sy-run',!catalog);if(catalog){acInit(info);text('sy-status','已知批准目录与搜索域分开；不需要手写JSON。');}else text('sy-status','明确固定结构、范围与搜索条件；不需要任何手写JSON。');
}
function syCard(m,actual){const row=element('div',null,'tp-observed-case');row.dataset[actual?'syActual':'syPredicted']=String(m.value);row.dataset.syDef=m.def_id;row.dataset.syPc=String(m.pc);row.append(element('strong',m.def_id+' · PC '+m.pc+' · '+m.kind+' '+String(m.value)),element('p','完整dispatch序号 '+m.dispatch_index+' → PC '+m.successor_pc),element('p',m.source_path,'muted'));if(m.payload_json!==null)row.append(element('p',(actual?'实际':'预测')+'载荷：'+m.payload_json));if(actual){const b=button('打开真实共享定义 '+m.def_id,async()=>{await selectFunction(m.def_id);},'secondary');b.dataset.syAnchor=m.def_id;row.append(b);}return row;}
function syScientific(s){const x=String(s);if(x.length<5)return x;const tail=x.slice(1,8).replace(/0+$/,'');return x[0]+(tail?'.'+tail:'')+'×10^'+(x.length-1);}
function syShow(x){const w=x.witness,i=$('sy-witness'),p=$('sy-predicted'),a=$('sy-actual'),g=$('sy-goal');syClear();
 i.append(element('h4','有限符号域与候选输入'),element('p','组合数 '+w.explicit_domain_cardinality_decimal+'（约 '+syScientific(w.explicit_domain_cardinality_decimal)+'，没有穷举）'),element('p','符号dispatch '+w.symbolic_dispatch_states+' · SMT查询 '+w.solver_query_count+' · 具体候选 '+w.enumerated_concrete_inputs+' · solver '+w.solver_last_status));
 if(w.selected_input_json)i.append(element('pre',w.selected_input_json));p.append(element('h4','冻结的具体预测（明确搜索条件，不是批准）'));for(const m of w.predicted_cards)p.append(syCard(m,false));
 const yes=w.status==='VERIFIED_SYMBOLIC_CONTROL_WITNESS',st=element('p',yes?'原bundle和独立IR完整执行与冻结预测相符':'未知：没有完整真实见证（不是不可达证明）',yes?'tp-match':'tp-unknown');st.dataset.syStatus=w.status;a.append(element('h4','真 source bundle + 独立 IR'),st,element('p','实际观察对 '+w.actual_observation_pair_attempts+' · 实际步数 '+(w.actual_steps??'未知')+' · 实际访问定义 '+(w.actual_visited_definition_count??'未知')));
 for(const m of w.actual_cards)a.append(syCard(m,true));if(w.actual_value_json)a.append(element('h4','实际返回'),element('pre',w.actual_value_json));
 for(const reason of w.unknown_reasons||[])a.append(element('p',reason,'muted'));
 g.append(element('h4','独立业务批准来源'),element('p','未请求任何独立业务批准；搜索结果条件不是批准，也不修改既存业务目标。','tp-unknown'));
 text('sy-status','仅搜索一个具体见证，不声称完整域穷举或不可达。');
}
async function syRun(){if(typeof acEnabled==='function'&&acEnabled())throw Error('批准目录模式仅执行明确目录覆盖。');const s=syState,epoch=++syEpoch,packet=syPacket();text('sy-status','正在有限预算内求解并冻结预测，再核验真实双路径…');const x=await post('/api/typed-symbolic-run',packet);if(!syCurrent(s)||epoch!==syEpoch||!sySame(x.program))return;syShow(x);}
function syEvent(id,fn){document.getElementById(id).addEventListener('click',async()=>{try{await fn();}catch(e){syClear();text('sy-status',e.message);feedback(e.message,false);}});}
syEvent('sy-open',syOpen);syEvent('sy-add-visit',syAddVisit);syEvent('sy-add-constraint',syAddConstraint);syEvent('sy-run',syRun);
for(const id of ['sy-max-states','sy-max-queries','sy-solver-ms','sy-loops','sy-trace'])document.getElementById(id).addEventListener('input',syInvalidate);
