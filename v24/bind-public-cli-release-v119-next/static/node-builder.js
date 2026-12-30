"use strict";
// Bounded beginner block palette. All writes go through the current exact
// accepted NodeID/Project preview and independent Gate/CAS. No guessed scope.
let nbState=null,nbEpoch=0,nbParams=[],nbFunctionExpr=null,nbStmtExpr=null;
function nbEnabled(){return ui.session?.node_builder_enabled===true&&!ui.session?.historical;}
function nbCurrent(s){return s&&ui.fn===s.fid&&JSON.stringify(ui.pin)===JSON.stringify(s.pin)&&nbEnabled();}
function resetNodeBuilder(){nbState=null;nbEpoch++;show('nb-open',false);show('nb-panel',false);show('nb-commit',false);$('nb-commit').disabled=true;}
function renderNodeBuilderOpen(d){show('nb-open',nbEnabled()&&d.definition?.kind==='definition');}
function nbDirty(){nbEpoch++;if(nbState)nbState.preview=null;show('nb-commit',false);$('nb-commit').disabled=true;}
function nbName(raw,label){const v=raw.trim();if(!/^[A-Za-z_][A-Za-z0-9_.-]{0,127}$/.test(v))throw Error(label+'使用明确英文名称、数字、下划线或点。');return v;}
function nbSelect(opts,label,id){const e=element('select');e.setAttribute('aria-label',label);if(id)e.dataset.nbControl=id;for(const o of opts){const t=element('option',o.label);t.value=o.value;e.append(t);}if(opts.length)e.value=opts[0].value;return e;}
const NB_TYPES=[{value:'i64',label:'整数 i64'},{value:'bool',label:'布尔 bool'},{value:'text',label:'文本 text'},{value:'unit',label:'无值 unit'}];
function nbLabel(label,control){const e=element('label',label);e.append(control);return e;}
function nbConstant(raw,type){
 if(type==='i64'){if(!/^-?(?:0|[1-9][0-9]*)$/.test(raw)||raw.length>20)throw Error('请填写明确整数。');return '{"op":"const","value":'+raw+'}';}
 if(type==='bool'){if(raw!=='true'&&raw!=='false')throw Error('布尔常量只填 true 或 false。');return '{"op":"const","value":'+raw+'}';}
 if(type==='unit'){if(raw!=='null')throw Error('unit 常量只填 null。');return '{"op":"const","value":null}';}
 if(type==='text')return JSON.stringify({op:'const',value:raw});
 throw Error('复杂类型请选明确同类型变量，或者使用高级编辑器。');
}
function nbLeaf(scope,expected,tag){
 const box=element('div','','nb-port'),mode=nbSelect([{value:'const',label:'明确常量'},{value:'ref',label:'读取参数变量'}],'值来源',tag+'-mode');
 const type=nbSelect(NB_TYPES,'常量类型',tag+'-type');if(typeof expected==='string'&&NB_TYPES.some(x=>x.value===expected))type.value=expected;
 const raw=element('input');raw.type='text';raw.placeholder='明确输入常量';raw.dataset.nbControl=tag+'-constant';
 const refs=nbSelect([{value:'',label:'选择已声明参数'},...scope.map(p=>({value:p.id,label:p.id+' : '+JSON.stringify(p.type)}))],'明确参数变量',tag+'-ref');
 const constant=element('div','','ns-row');constant.append(nbLabel('类型',type),nbLabel('值',raw));
 const variable=nbLabel('明确读取',refs);box.append(nbLabel('基础值积木',mode),constant,variable);
 const vis=()=>{constant.classList.toggle('hidden',mode.value!=='const');variable.classList.toggle('hidden',mode.value!=='ref');nbDirty();};
 mode.addEventListener('change',vis);type.addEventListener('change',nbDirty);raw.addEventListener('input',nbDirty);refs.addEventListener('change',nbDirty);vis();
 return {box,read(){if(mode.value==='ref'){const id=refs.value;if(!scope.some(p=>p.id===id))throw Error('请选择实际已声明参数变量。');return JSON.stringify({op:'ref',id});}return nbConstant(raw.value,type.value);}}
}
function nbExpression(container,scope,expected,tag){
 const box=element('div','','nb-block');container.append(box);
 const kind=nbSelect([{value:'leaf',label:'基础值/参数'},{value:'binary',label:'双值运算'},{value:'call',label:'调用共享函数'}],'表达式积木',tag+'-kind');
 const inner=element('div');box.append(nbLabel('表达式积木',kind),inner);
 let leaf,left,right,operation,target,args=[];
 function render(){
  inner.replaceChildren();args=[];nbDirty();
  if(kind.value==='leaf'){leaf=nbLeaf(scope,expected,tag+'-leaf');inner.append(leaf.box);return;}
  if(kind.value==='binary'){
   operation=nbSelect([{value:'add',label:'加 +'},{value:'sub',label:'减 −'},{value:'mul',label:'乘 ×'},{value:'div',label:'除 ÷'},{value:'mod',label:'取余'},{value:'eq',label:'相等'},{value:'lt',label:'小于'},{value:'gt',label:'大于'},{value:'and',label:'与'},{value:'or',label:'或'}],'明确运算',tag+'-op');
   operation.addEventListener('change',nbDirty);left=nbLeaf(scope,'i64',tag+'-left');right=nbLeaf(scope,'i64',tag+'-right');inner.append(nbLabel('运算',operation),left.box,right.box);return;
  }
  const defs=ui.defs.filter(x=>x.kind==='definition');
  target=nbSelect([{value:'',label:'选择真实共享函数'},...defs.map(d=>({value:d.id,label:d.id}))],'共享函数',tag+'-target');
  const ports=element('div');inner.append(nbLabel('目标共享定义',target),ports);
  function renderArgs(){ports.replaceChildren();args=[];nbDirty();const d=defs.find(x=>x.id===target.value);if(!d)return;
   ports.append(element('p','新调用按以下明确顺序求值；类型由原检查器核验。','muted'));
   (d.ports||[]).forEach((p,i)=>{const l=nbLeaf(scope,p.type,tag+'-arg-'+i);const row=element('div','','nb-port');row.append(element('strong',p.id+' : '+JSON.stringify(p.type)),l.box);ports.append(row);args.push({port:p.id,leaf:l});});
  }
  target.addEventListener('change',renderArgs);renderArgs();
 }
 kind.addEventListener('change',render);render();
 return {read(){
  if(kind.value==='leaf')return leaf.read();
  if(kind.value==='binary')return '{"op":"prim","name":'+JSON.stringify(operation.value)+',"args":['+left.read()+','+right.read()+']}';
  const d=ui.defs.find(x=>x.id===target.value&&x.kind==='definition');if(!d)throw Error('明确选择当前真实共享定义。');
  if(args.length!==d.ports.length||!args.every((a,i)=>a.port===d.ports[i].id))throw Error('实参端口身份已变化。');
  return '{"op":"call","target":'+JSON.stringify(d.id)+',"args":['+args.map(a=>'{"port":'+JSON.stringify(a.port)+',"value":'+a.leaf.read()+'}').join(',')+']}';
 }};
}
function nbParamsScope(){return nbParams.map(p=>({id:p.name.value.trim(),type:p.type.value})).filter(p=>p.id);}
function nbRefreshFnExpr(){$('nb-fn-expr').replaceChildren();nbFunctionExpr=nbExpression($('nb-fn-expr'),nbParamsScope(),$('nb-return-type').value,'fn');nbDirty();}
function nbAddParam(){
 const row=element('div','','ns-row nb-port'),name=element('input');name.placeholder='参数名称';name.dataset.nbParamName=String(nbParams.length);
 const type=nbSelect(NB_TYPES,'参数类型','param-type-'+nbParams.length),p={row,name,type};
 row.append(nbLabel('输入端口',name),nbLabel('类型',type),button('移除端口',async()=>{nbParams=nbParams.filter(x=>x!==p);$('nb-params').replaceChildren(...nbParams.map(x=>x.row));nbRefreshFnExpr();},'secondary'));
 name.addEventListener('input',nbRefreshFnExpr);type.addEventListener('change',nbRefreshFnExpr);nbParams.push(p);$('nb-params').append(row);nbRefreshFnExpr();
}
function nbStmtRender(){
 const box=$('nb-stmt-form');box.replaceChildren();nbStmtExpr=null;nbDirty();
 const op=$('nb-op').value;show('nb-kind-label',op!=='delete_node');if(op==='delete_node')return;
 const kind=$('nb-kind').value,scope=ui.current?.definition.ports||[];
 function simple(container,branch=false){
  const mode=branch?nbSelect([{value:'bind',label:'绑定变量'},{value:'end',label:'返回值'}],'分支内语句', 'branch-stmt'):null;
  if(mode)container.append(nbLabel('分支内语句',mode));
  const local=element('input');local.placeholder='新局部变量名称';local.dataset.nbControl=branch?'branch-name':'stmt-name';const label=nbLabel('绑定变量名称',local);container.append(label);local.addEventListener('input',nbDirty);
  const exprbox=element('div');container.append(exprbox);let v;
  function render(){const k=mode?mode.value:kind;label.classList.toggle('hidden',k==='end');exprbox.replaceChildren();v=nbExpression(exprbox,scope,k==='end'?ui.current.definition.returns:null,branch?'branch-value':'stmt-value');}
  if(mode)mode.addEventListener('change',render);render();
  return ()=>{const k=mode?mode.value:kind;return k==='end'?'{"op":"end","value":'+v.read()+'}':'{"op":"bind","target":'+JSON.stringify(nbName(local.value,'变量名'))+',"value":'+v.read()+'}';};
 }
 if(kind==='bind'||kind==='end'){nbStmtExpr=simple(box);return;}
 const cond=element('div','','nb-block nb-loop');cond.append(element('strong',kind==='once'?'如果条件成立':'当条件成立（显式循环条件）'));
 const e=nbExpression(cond,scope,'bool','condition');box.append(cond);const branch=element('div','','nb-block');branch.append(element('strong','条件内执行'));box.append(branch);const read=simple(branch,true);
 nbStmtExpr=()=> '{"op":"activate","mode":'+JSON.stringify(kind)+',"cond":'+e.read()+',"body":['+read()+']}';
}
function nbOpen(){
 if(!nbEnabled()||ui.current?.definition.kind!=='definition')throw Error('当前不是可编辑普通稳定节点工作区。');
 nbState={pin:ui.pin,fid:ui.fn,fp:ui.current.definition.fingerprint,anchor:null,impact:null,preview:null};nbEpoch++;show('nb-panel',true);show('nb-commit',false);$('nb-commit').disabled=true;
 $('nb-fn-name').value='';$('nb-return-type').value='i64';nbParams=[];$('nb-params').replaceChildren();nbRefreshFnExpr();
 $('nb-op').value='insert_before';$('nb-kind').value='bind';nbStmtRender();text('nb-anchor-info','尚未选择语句锚点。');
 $('nb-impact-result').replaceChildren();show('nb-remove-preview',false);$('nb-remove-preview').disabled=true;text('nb-status','请选择基础值、调用或控制流积木。');
}
function nbAnchor(){
 const s=nbState,n=nvState?.node;if(!nbCurrent(s)||!n||n.kind!=='stmt'||!n.block_id||n.definition_id!==s.fid||JSON.stringify(nvState.pin)!==JSON.stringify(s.pin))throw Error('请先点击当前图的稳定语句检查卡。');
 s.anchor={node_id:n.node_id,old_node_sha:n.node_sha,block_id:n.block_id};nbDirty();text('nb-anchor-info','已连到当前真实语句 '+n.node_id+' · '+n.path.join('/'));
}
function nbCreateRaw(){
 const s=nbState;if(!nbCurrent(s))throw Error('重新读取当前工作区。');
 const id=nbName($('nb-fn-name').value,'函数名'),params={};
 for(const p of nbParams){const k=nbName(p.name.value,'参数名');if(Object.hasOwn(params,k))throw Error('输入端口名称重复。');params[k]=p.type.value;}
 return '{"op":"add_definition","definition_id":'+JSON.stringify(id)+',"definition":{"params":'+JSON.stringify(params)+',"returns":'+JSON.stringify($('nb-return-type').value)+',"body":[{"op":"end","value":'+nbFunctionExpr.read()+'}]}}';
}
function nbStmtRaw(){
 const s=nbState;if(!nbCurrent(s)||!s.anchor)throw Error('先明确选择当前稳定语句锚点。');const op=$('nb-op').value,a=s.anchor;
 let raw=JSON.stringify({op,node_id:a.node_id,old_node_sha:a.old_node_sha,...(op!=='replace_node'?{block_id:a.block_id}:{})});
 return op==='delete_node'?raw:raw.slice(0,-1)+',"value":'+nbStmtExpr()+'}';
}
async function nbImpact(){
 const s=nbState;if(!nbCurrent(s))return;nbDirty();const x=await post('/api/node-definition-impact',{pin:s.pin,definition_id:s.fid});if(!nbCurrent(s)||s!==nbState)return;
 const i=x.impact;if(i.definition.id!==s.fid||i.definition.fingerprint!==s.fp)throw Error('定义影响身份不符。');
 s.impact=i;const box=$('nb-impact-result');box.replaceChildren();box.append(element('p','签名 '+s.fid+'('+i.definition.ports.map(p=>p.id+': '+JSON.stringify(p.type)).join(', ')+') → '+JSON.stringify(i.definition.returns)));
 for(const row of i.incoming){const div=element('div','','nb-port');div.append(element('span',row.owner+' → '+s.fid+' · '+row.port_order.join(' → ')),button('打开调用者',async()=>{ui.callBack.push({id:ui.fn});await selectFunction(row.owner);},'secondary'));box.append(div);}
 for(const b of i.blockers)box.append(element('p','不能删除：'+b.kind+(b.count!==undefined?' ('+b.count+')':'')+(b.constraint_id?' '+b.constraint_id:'')+(b.case_id?' '+b.case_id:''),'nb-risk'));
 box.append(element('p',i.can_delete?'未发现已知引用阻碍；仍须原检查与独立验收。':'仍有调用、批准约束或未知引用；不会偷偷改其他函数。','notice'));
 show('nb-remove-preview',i.can_delete);$('nb-remove-preview').disabled=!i.can_delete;
}
function nbRemoveRaw(){const s=nbState;if(!nbCurrent(s)||!s.impact?.can_delete)throw Error('先查看明确允许的当前影响，不能删除有引用函数。');return JSON.stringify({op:'remove_definition',definition_id:s.fid,expected_definition_sha:s.fp});}
async function nbPreview(kind){
 const s=nbState;if(!nbCurrent(s))return;nbDirty();const gen=nbEpoch,raw=kind==='add'?nbCreateRaw():kind==='remove'?nbRemoveRaw():nbStmtRaw(),route=kind==='stmt'?'/api/node-preview':'/api/node-definition-preview';
 const x=await post(route,{pin:s.pin,request_json:raw});if(!nbCurrent(s)||gen!==nbEpoch)return;
 const p=x.preview,sha=p.candidate_source_sha256;if(!p.preview_token){text('nb-status','真实检查有待决问题，不能提交。');return;}
 s.preview={kind,raw,token:p.preview_token,sha,newId:kind==='add'?JSON.parse(raw).definition_id:null};
 // Never use parsed source constants from JSON.parse to build the request;
 // only use string DefID here. Commit exact retained raw packet.
 text('nb-status','实际候选检查 '+p.status+'；新增节点 '+(p.change.allocated_node_ids||[]).length+'，退役节点 '+(p.change.retired_node_ids||[]).length+'。独立验收尚未运行。');
 show('nb-commit',ui.session.allow_commit===true);$('nb-commit').disabled=ui.session.allow_commit!==true;feedback('原检查器已回执，尚未修改程序。',true);
}
async function nbCommit(){
 const s=nbState,p=s?.preview;if(!nbCurrent(s)||!p||ui.session.allow_commit!==true)throw Error('没有当前完整候选。');
 const raw=p.kind==='add'?nbCreateRaw():p.kind==='remove'?nbRemoveRaw():nbStmtRaw();if(raw!==p.raw)throw Error('积木已改变，请重新检查。');nbDirty();
 let x;try{x=await post(p.kind==='stmt'?'/api/node-commit':'/api/node-definition-commit',{pin:s.pin,request_json:p.raw,preview_token:p.token,candidate_sha256:p.sha});}catch(e){text('nb-status','原Gate或当前版本拒绝；未收到发布成功回执。');throw e;}
 if(x.previous_program.store_id!==s.pin.store_id||x.program.source_sha256!==p.sha||(p.kind==='stmt'?x.gate_status!=='tested':x.gate.status!=='tested'))throw Error('实际发布身份不符。');
 await refresh();const target=p.kind==='add'?p.newId:p.kind==='remove'?ui.session.entry:s.fid;await selectFunction(target);nbOpen();text('nb-status','原独立验收通过，真实版本 '+x.program.revision+'。');feedback('原Gate/CAS已接受积木小提交。',true);
}
for(const [id,fn]of [['nb-open',nbOpen],['nb-add-param',nbAddParam],['nb-anchor',nbAnchor],['nb-create-preview',()=>nbPreview('add')],['nb-stmt-preview',()=>nbPreview('stmt')],['nb-impact',nbImpact],['nb-remove-preview',()=>nbPreview('remove')],['nb-commit',nbCommit]])document.getElementById(id).addEventListener('click',()=>action(fn));
document.getElementById('nb-fn-name').addEventListener('input',nbDirty);document.getElementById('nb-return-type').addEventListener('change',nbRefreshFnExpr);
for(const id of ['nb-op','nb-kind'])document.getElementById(id).addEventListener('change',nbStmtRender);
