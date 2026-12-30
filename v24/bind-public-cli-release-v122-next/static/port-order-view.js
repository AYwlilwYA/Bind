"use strict";
let poView=null,poOrder=[],poPreview=null,poGen=0;
function poReset(){
 poView=null;poOrder=[];poPreview=null;poGen++;
 show('po-panel',ui.session?.port_order_enabled===true);show('po-preview',false);show('po-commit',false);
 $('po-rows').replaceChildren();$('po-calls').replaceChildren();text('po-abi','');text('po-status','');text('po-retired','');
}
function poSame(pin){return JSON.stringify(pin)===JSON.stringify(ui.pin)}
function poEdit(){return !ui.session.historical&&!ui.session.navigation_only;}
function poDraftDirty(){poPreview=null;poGen++;show('po-commit',false);text('po-status','未提交显示排序。');}
function poRender(){
 const v=poView;if(!v)return;const rows=new Map(v.ports.map(r=>[r.port_identity,r]));$('po-rows').replaceChildren();
 poOrder.forEach((id,j)=>{
  const r=rows.get(id),d=element('div','','tn-card');d.append(element('strong',(j+1)+'. '+r.name+' · '+JSON.stringify(r.type)),element('span','稳定端口 '+r.port_identity+'；VM 槽 '+r.vm_abi_slot));
  if(poEdit()){
   const move=(delta)=>{const k=j+delta;if(k<0||k>=poOrder.length)return;[poOrder[j],poOrder[k]]=[poOrder[k],poOrder[j]];poDraftDirty();poRender();};
   const up=button('上移',()=>move(-1),'secondary'),down=button('下移',()=>move(1),'secondary');up.disabled=j===0;down.disabled=j===poOrder.length-1;up.dataset.poUp=r.name;down.dataset.poDown=r.name;d.append(up,down);
  }
  $('po-rows').append(d);
 });
 text('po-abi','实际 checked VM 槽顺序：'+v.checked_vm_abi_order.map(i=>rows.get(i).name).join(' → ')+'；独立于显示顺序，不代表平台原生 ABI。');
 $('po-calls').replaceChildren();for(const c of v.calls){$('po-calls').append(element('p',c.owner+'：实际调用求值 '+c.evaluation_edges.map(e=>e.name).join(' → ')));}
 text('po-retired',v.retired_ports.length?'已退役端口（禁止复用）：'+v.retired_ports.map(r=>r.name+' · '+r.port_identity+' · rev '+r.retired_revision).join('，'):'无退役端口');
 show('po-preview',poEdit()&&JSON.stringify(poOrder)!==JSON.stringify(v.display_order));
}
async function poOpen(){
 poReset();const pin=ui.pin,fid=ui.fn,x=await post('/api/port-order-view',{pin,definition_id:fid});
 if(!poSame(pin)||fid!==ui.fn)return;poView=x;poOrder=[...x.display_order];poRender();
}
function poReq(){return {pin:poView.program,definition_id:poView.definition_id,expected_port_registry_sha:poView.port_registry_sha256,order:[...poOrder]};}
async function poCheck(){
 poDraftDirty();const v=poView,g=poGen,req=poReq(),x=await post('/api/port-order-preview',req);
 if(v!==poView||!poSame(v.program)||g!==poGen)return;
 poPreview={v,req,token:x.preview_token};text('po-status','实际检查：源程序与 checked IR 不变；旧独立用例尚未执行。');show('po-commit',ui.session.allow_commit===true&&!!x.preview_token);
}
async function poCommit(){
 const p=poPreview;if(!p||!poSame(p.v.program)||JSON.stringify(p.req)!==JSON.stringify(poReq())||!ui.session.allow_commit)return;
 poDraftDirty();const x=await post('/api/port-order-commit',{...p.req,preview_token:p.token});
 if(x.program.source_sha256!==p.v.program.source_sha256||x.program.snapshot_sha256===p.v.program.snapshot_sha256)throw Error('真实排序发布身份不符');
 await refresh();await selectFunction(p.v.definition_id);await poOpen();text('po-status','显示排序已真实小提交 rev '+x.program.revision+'，'+x.gate_case_count+' 个独立用例通过，源程序和实际 VM 槽顺序不变。');
}
for(const [id,f]of [['po-open',poOpen],['po-preview',poCheck],['po-commit',poCommit]])document.getElementById(id).addEventListener('click',()=>action(f));
