"use strict";
let tsView=null,tsDraft=null,tsPreview=null,tsGen=0;
function tsReset(){
 tsView=null;tsDraft=null;tsPreview=null;tsGen++;
 show('ts-panel',ui.session?.typed_signature_enabled===true);show('ts-form',false);show('ts-commit',false);show('ts-preview',false);
 $('ts-sites').replaceChildren();$('ts-body-leaf').replaceChildren();text('ts-info','');text('ts-receipt','');
}
function tsDirty(full=false){
 tsGen++;tsPreview=null;show('ts-commit',false);text('ts-receipt','');
 if(full){tsDraft=null;show('ts-preview',false);$('ts-sites').replaceChildren();}
}
function tsSame(pin){return JSON.stringify(pin)===JSON.stringify(ui.pin)}
function tsOpt(label,value){const o=element('option',label);o.value=value;return o;}
async function tsOpen(){
 tsReset();const pin=ui.pin,fid=ui.fn;
 const x=await post('/api/typed-signature-view',{pin,definition_id:fid});
 if(!tsSame(pin)||ui.fn!==fid)return;tsView=x;
 text('ts-info','原输入：'+Object.entries(x.ports).map(([k,v])=>k+': '+JSON.stringify(v)).join('，')+'；原出口：'+JSON.stringify(x.exits??'普通返回')+'。旧实际实参求值顺序保留，新实参追加。');
 $('ts-body-leaf').append(tsOpt('不修改函数体',''));
 for(const r of x.leaves)$('ts-body-leaf').append(tsOpt(r.label+' · '+r.path.join('/'),r.node_id));
 $('ts-body-leaf').value='';$('ts-port').value='';$('ts-type').value='i64';$('ts-body-mode').value='replace_with_port';show('ts-form',true);
}
function tsDesign(){
 const d={definition_id:tsView.definition_id,expected_definition_sha:tsView.definition_sha,port_id:$('ts-port').value,type:$('ts-type').value};
 const i=$('ts-body-leaf').value;if(i){const r=tsView.leaves.find(x=>x.node_id===i);d.body_leaf_id=r.node_id;d.old_body_leaf_sha=r.node_sha;d.body_mode=$('ts-body-mode').value;}
 return d;
}
async function tsMakeDraft(){
 tsDirty(true);const v=tsView,g=tsGen;if(!v||!tsSame(v.program))return;
 const design=tsDesign(),raw=JSON.stringify(design),x=await post('/api/typed-signature-draft',{pin:v.program,request_json:raw});
 if(v!==tsView||!tsSame(v.program)||tsGen!==g)return;
 const controls=[];tsDraft={design,hash:x.draft_sha256,pin:v.program,controls};
 for(const site of x.sites){
  const d=element('div','','tn-card');d.append(element('strong',site.owner+' · 实参顺序 '+site.old_evaluation_order.join(' → ')+' → '+design.port_id));
  const mode=element('select');mode.dataset.tsMode=site.call_node_id;mode.append(tsOpt('请选择',''),tsOpt('指定常量','const'),tsOpt('指定可见变量','ref'),...site.leaf_ports.map(p=>tsOpt('复制旧纯叶端口 '+p,'copy:'+p)));mode.value='';
  const value=element('input');value.dataset.tsValue=site.call_node_id;value.placeholder='例如 0 或变量名';
  mode.addEventListener('change',()=>tsDirty());value.addEventListener('input',()=>tsDirty());
  d.append(mode,value);$('ts-sites').append(d);controls.push({site,mode,value});
 }
 show('ts-preview',true);text('ts-receipt',x.sites.length+' 个准确调用点等待明确补线。');
}
function tsLiteral(type,raw){
 if(type==='i64'){if(!/^-?(0|[1-9][0-9]*)$/.test(raw))throw Error('请输入确切整数');const n=BigInt(raw);if(n<-(1n<<63n)||n>(1n<<63n)-1n)throw Error('i64溢出');return raw;}
 if(type==='bool'){if(raw!=='true'&&raw!=='false')throw Error('输入true或false');return raw;}
 if(type==='unit')return 'null';
 return JSON.stringify(raw);
}
function tsPacket(){
 const d=tsDraft;if(!d||!tsSame(d.pin)||JSON.stringify(d.design)!==JSON.stringify(tsDesign()))throw Error('请重新生成草案');
 const binds=[];
 for(const {site,mode,value} of d.controls){
  const base={call_node_id:site.call_node_id,old_node_sha:site.old_node_sha};
  if(mode.value.startsWith('copy:'))binds.push(JSON.stringify({...base,copy_leaf_port:mode.value.slice(5)}));
  else if(mode.value==='ref'&&value.value)binds.push(JSON.stringify({...base,value:{op:'ref',id:value.value}}));
  else if(mode.value==='const')binds.push(JSON.stringify(base).slice(0,-1)+',"value":{"op":"const","value":'+tsLiteral(d.design.type,value.value)+'}}');
  else throw Error('每个调用点必须明确补线');
 }
 return JSON.stringify({design:d.design,draft_sha256:d.hash}).slice(0,-1)+',"bindings":['+binds.join(',')+']}';
}
async function tsCheck(){
 tsDirty();const d=tsDraft,g=tsGen,raw=tsPacket();
 const x=await post('/api/typed-signature-preview',{pin:d.pin,request_json:raw});
 if(d!==tsDraft||g!==tsGen||!tsSame(d.pin))return;const p=x.preview;
 tsPreview={d,raw,token:p.preview_token,sha:p.candidate_source_sha256};
 text('ts-receipt','真实静态检查通过；保留 '+p.change.preserved_node_count+' 个旧节点，新增 '+p.change.allocated_node_ids.length+'，调用补线 '+p.change.direct_call_migrations.length+'。原独立用例尚未执行。');show('ts-commit',ui.session.allow_commit===true&&!!p.preview_token);
}
async function tsCommit(){
 const p=tsPreview;if(!p||!tsSame(p.d.pin)||p.raw!==tsPacket())return;tsDirty();
 const x=await post('/api/typed-signature-commit',{pin:p.d.pin,request_json:p.raw,preview_token:p.token,candidate_sha256:p.sha});
 if(x.program.source_sha256!==p.sha||x.previous_program.store_id!==p.d.pin.store_id)throw Error('真实发布身份不符');
 await refresh();await selectFunction(p.d.design.definition_id);await tsOpen();
 text('ts-receipt','真实小提交 rev '+x.program.revision+'；'+x.gate_case_count+' 个独立用例通过，'+x.change.direct_call_migrations.length+' 个调用点同步。');
}
for(const [id,f]of [['ts-open',tsOpen],['ts-draft',tsMakeDraft],['ts-preview',tsCheck],['ts-commit',tsCommit]])document.getElementById(id).addEventListener('click',()=>action(f));
for(const id of ['ts-port','ts-type','ts-body-leaf','ts-body-mode']){const e=document.getElementById(id);e.addEventListener('input',()=>tsDirty(true));e.addEventListener('change',()=>tsDirty(true));}
