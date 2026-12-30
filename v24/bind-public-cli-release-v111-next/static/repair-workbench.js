// Real read-only repair UI: only stable IDs and bounded numeric text.
let rwState=null,rwEpoch=0;
function rwEnabled(){return ui.session?.repair_workbench_enabled===true&&!ui.session?.historical;}
function rwSame(p){return JSON.stringify(p)===JSON.stringify(ui.pin);}
function rwClear(){rwEpoch++;for(const id of ['rw-witness','rw-rules','rw-candidates','rw-proposal'])$(id).replaceChildren();}
function resetRepairWorkbench(){rwState=null;rwClear();show('rw-open',rwEnabled());show('rw-panel',false);text('rw-status','');}
function rwInvalidate(){rwClear();text('rw-status','选择或范围已变化，先前证据不再适用。');}
function rwOpt(parent,v,label){const e=element('option',label);e.value=v;parent.append(e);}
function rwInt(v){if(!/^(0|-?[1-9][0-9]{0,18})$/.test(v)||BigInt(v)<-9223372036854775808n||BigInt(v)>9223372036854775807n)throw Error('请输入准确的有符号64位整数。');return v;}
function rwBound(id,max){const v=$(id).value;if(!/^[0-9]+$/.test(v)||Number(v)<1||Number(v)>max)throw Error('明确有界预算。');return Number(v);}
function rwNode(){const n=rwState?.info.nodes.find(n=>n.node_id===$('rw-node').value);if(!n)throw Error('选择真实稳定节点。');return n;}
function rwNodeChanged(){if(!rwState)return;rwInvalidate();const n=rwNode();if(rwState.mode==='threshold'){$('rw-new').value=n.value_text;return;}
 const donors=rwState.info.nodes.filter(x=>x.role==='donor'&&x.path[1]<n.path[1]);rwState.donors=[];
 for(const x of donors){const c=element('input');c.type='checkbox';c.checked=false;c.dataset.rwDonor=x.node_id;c.addEventListener('change',rwInvalidate);rwState.donors.push({id:x.node_id,c});const l=element('label',x.node_id+' · '+x.label);l.append(c);$('rw-donors').append(l);}
}
async function rwRoot(){const s=rwState;rwInvalidate();$('rw-domain').replaceChildren();s.domain=[];const f=$('rw-root').value;if(!f)return;
 const info=await post('/api/repair-workbench-info',{pin:s.pin,definition_id:f});if(rwState!==s||!rwSame(s.pin)||$('rw-root').value!==f)return;
 if(!Object.values(info.ports).every(x=>x==='i64')){text('rw-status','此根输入不是全部i64，当前符号阈值搜索不支持。');return;}
 for(const id of Object.keys(info.ports)){const lo=element('input'),hi=element('input');lo.type=hi.type='text';lo.value='0';hi.value='100';lo.dataset.rwMin=id;hi.dataset.rwMax=id;lo.addEventListener('input',rwInvalidate);hi.addEventListener('input',rwInvalidate);const row=element('label',id+' · 明确范围');row.append(lo,hi);$('rw-domain').append(row);s.domain.push({id,lo,hi});}
}
async function rwOpen(){if(!rwEnabled()||!ui.fn)throw Error('本机未授权当前稳定节点修复。');resetRepairWorkbench();const pin=ui.pin,def=ui.fn;
 const info=await post('/api/repair-workbench-info',{pin,definition_id:def});if(!rwSame(pin)||ui.fn!==def)return;
 const s=rwState={pin,info,mode:info.mode,domain:[],donors:[]};show('rw-panel',true);show('rw-threshold',s.mode==='threshold');show('rw-structural',s.mode==='structural');
 for(const [id,v] of [['rw-trace','4096'],['rw-steps','5000'],['rw-ms','1000'],['rw-min','-9223372036854775808'],['rw-max','9223372036854775807']])$(id).value=v;
 text('rw-pin','接受版本 '+pin.revision+' · '+pin.source_sha256.slice(0,16)+' · 当前稳定注册表 '+info.identity_registry_sha256.slice(0,16));
 text('rw-goals',s.mode==='threshold'?'独立规则来自原工作区 Policy。旧观测不等于批准。':'本机独立目标：'+info.goal_pins.map(x=>x.id+' · rev '+x.revision+' · '+x.approved_sha256.slice(0,12)).join('；'));
 $('rw-node').replaceChildren();$('rw-donors').replaceChildren();
 const nodes=info.nodes.filter(x=>x.role===(s.mode==='threshold'?'threshold':'match_input'));for(const n of nodes)rwOpt($('rw-node'),n.node_id,n.node_id+' · '+n.label+' · '+n.path.join('/'));
 if(!nodes.length){text('rw-status','当前定义没有支持的稳定节点；在左侧切换实际定义。');return;}
 $('rw-node').value=nodes[0].node_id;rwNodeChanged();
 if(s.mode==='threshold'){$('rw-root').replaceChildren();for(const d of ui.defs.filter(d=>d.kind==='definition'))rwOpt($('rw-root'),d.id,d.id);$('rw-root').value=def;await rwRoot();}
}
function rwCards(target,label,body,status){const r=element('div',null,'tp-observed-case');r.dataset.rwStatus=status||'';r.append(element('strong',label));if(body!==undefined&&body!==null)r.append(element('pre',body));$(target).append(r);}
function rwShow(x){const g=x.gap,r=x.repair,p=x.presentation;rwClear();
 if(g){
  text('rw-status',g.status+' · 原接受版本与独立批准不变');
  rwCards('rw-witness','实际根反例（旧/候选）',p.actual_root,g.actual_root?'actual':'unknown');rwCards('rw-witness','实际 helper / 调用锚点',p.actual_helper,g.actual_helper?'actual':'unknown');
  rwCards('rw-rules','原独立 Policy Gate',p.candidate_gate,g.candidate_gate.status);
  const unknown=!g.suggested_test||g.suggested_test.expected===null;rwCards('rw-rules',unknown?'缺口建议：期望未知（expected:null），必须独立确认':'既有独立规则：不是新批准',p.suggested_test,unknown?'unapproved':'approved');
  rwCards('rw-rules','根建议：不从旧观察自动批准',p.root_suggested_test,!g.root_suggested_test||g.root_suggested_test.expected===null?'unapproved':'approved');
 }
 if(r){
  text('rw-status',r.status+' · 未发布');
  if(x.mode==='threshold'){rwCards('rw-candidates','明确阈值族求解（不是全域最优）',p.proof,r.proof.status);if(r.actual_ambiguity_samples?.length)rwCards('rw-candidates','多解实际抽查 · 不选择候选',p.actual_ambiguity_samples,'ambiguous');if(r.selected_repair)rwCards('rw-proposal','唯一已验证草案 · 未发布',p.draft_validation,'unique');else rwCards('rw-proposal','UNKNOWN · 无自动修复','需要独立证据或更明确范围。','unknown');}
  else{rwCards('rw-witness','真实错误生产者与独立批准关系',p.base_conflict_anchors,r.base_conflict_anchors.length?'conflict':'unknown');for(const v of r.candidate_states){const status=v.status;rwCards('rw-candidates',v.id+' · '+status,v.source_sha256+'\n实际关系锚点 '+v.actual_producer_anchors.length,status);}if(r.proposal)rwCards('rw-proposal','唯一真实 Gate 草案 · '+r.proposal.donor_binding_node_id,p.proposal,'unique');else rwCards('rw-proposal','UNKNOWN · 无自动修复','多解或不完整证据不得自动选择。','unknown');}
 }
}
async function rwRun(action){const s=rwState;if(!s||!rwSame(s.pin))throw Error('固定版本已变化');const n=rwNode();const b={pin:s.pin,node_id:n.node_id,old_node_sha:n.node_sha,trace_limit:rwBound('rw-trace',16384)};
 if(s.mode==='threshold'){b.action=action;b.new_value=rwInt($('rw-new').value);b.root_def_id=$('rw-root').value;b.domain=Object.fromEntries(s.domain.map(q=>[q.id,{min:rwInt(q.lo.value),max:rwInt(q.hi.value)}]));b.threshold_min=rwInt($('rw-min').value);b.threshold_max=rwInt($('rw-max').value);b.max_steps=rwBound('rw-steps',20000);b.solver_ms=rwBound('rw-ms',1000);}
 else b.allowed_binding_node_ids=s.donors.filter(q=>q.c.checked).map(q=>q.id);
 rwClear();const epoch=rwEpoch;text('rw-status','实际检查中，原版本保持不变…');const x=await post('/api/repair-workbench-run',b);if(rwState===s&&rwEpoch===epoch&&rwSame(x.program))rwShow(x);
}
function rwClick(id,fn){document.getElementById(id).addEventListener('click',async()=>{try{await fn();}catch(e){rwClear();text('rw-status',e.message);feedback(e.message,false);}});}
rwClick('rw-open',rwOpen);rwClick('rw-gap',()=>rwRun('gap'));rwClick('rw-repair',()=>rwRun('repair'));rwClick('rw-structure-run',()=>rwRun('structure'));
document.getElementById('rw-node').addEventListener('change',()=>{$('rw-donors').replaceChildren();rwNodeChanged();});document.getElementById('rw-root').addEventListener('change',rwRoot);for(const id of ['rw-new','rw-min','rw-max','rw-steps','rw-ms','rw-trace'])document.getElementById(id).addEventListener('input',rwInvalidate);
