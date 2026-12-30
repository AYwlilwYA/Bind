"""Cross-project graph clipboard UI over explicit host allowlisted sources.
Neither a browser path nor an invented source ProgramPin reaches the CLI.
Original core verifies historical accepted source on copy, draft and preview.
"""
import hashlib,re,subprocess,tempfile
from pathlib import Path
from standard_definition_studio import literal

PROFILE='standard-0.1-workbench-direct-project-clipboard'
TEMPLATE='bind-graph-control-clipboard-template-v2'
class ProjectClipboardView:
    def __init__(self,s,u):
        self.s=s;self.u=u;self.sources={}
        specs=getattr(s.args,'clipboard_source',None)or []
        u.need(len(specs)<=4,'最多四个明确本机来源','E_RESOURCE')
        if not specs:return
        u.need(s.workspace_edit_profile==PROFILE and s.historical_pin is None and not s.navigation_only,'仅当前明确跨项目剪贴板工作区接受本机来源列表','E_SCOPE')
        cfg=u.read_json(s.args.workspace,16384)
        for i,(label,path,pinfile) in enumerate(specs):
            f=Path(path).resolve();x=u.read_json(f,16384);p=u.read_json(Path(pinfile),65536);u.pin_exact(p)
            u.need(isinstance(label,str)and 0<len(label.encode())<=128 and not any(ord(c)<32 for c in label),'明确来源标签','E_INPUT')
            u.need(x.get('store_id')==p['store_id'] and p['store_id']!=cfg['store_id'],'来源须为独立明确Store，Pin属于其工作区','E_PIN')
            self.sources['origin:'+str(i)]={'label':label,'path':f,'path_sha':u.rawsha(f),'program':p}
    def meta(self,p):
        return [{'origin_id':k,'label':v['label'],'program':v['program']}for k,v in self.sources.items()]
    def origin(self,i):
        u=self.u;u.need(isinstance(i,str)and i in self.sources,'仅本机明确选择的来源项目','E_SCOPE');o=self.sources[i]
        u.need(o['path'].is_file()and u.rawsha(o['path'])==o['path_sha'],'来源定位文件已变，重新明确打开','E_STALE');return o
    def source_query(self,o,req):
        # Only actual fixed host source + exact host Pin, historical read only.
        u=self.u;u.need(u.rawsha(u.cli)==u.cli_sha,'固定CLI身份不符','E_ENGINE')
        with tempfile.TemporaryDirectory(prefix='studio-cross-source-')as t:
            d=Path(t);f=d/'request';p=d/'pin';f.write_bytes(u.canonical(req));p.write_bytes(u.canonical(o['program']))
            cmd=[str(u.cli),'query','--standard','bind-0.1','--workspace',str(o['path']),'--historical','--pin',str(p),'--request-file',str(f)]
            try:r=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise u.error('E_TIMEOUT','真实来源历史查询超时')from e
            u.need(u.rawsha(u.cli)==u.cli_sha and u.rawsha(o['path'])==o['path_sha'] and len(r.stdout)<=65536,'真实固定来源查询不符','E_ENGINE')
            x=u.parse_json(r.stdout)
            if r.returncode or not x.get('ok'):raise u.error(x.get('code','E_ENGINE'),'明确来源历史读取拒绝')
            u.need(x['program']==o['program'],'真实来源返回Pin不同','E_PIN')
            return x
    def invoke(self,w,p,b):
        u=self.u;s=self.s;a=b['action'];cfg=u.read_json(s.args.workspace,16384)
        u.need(s.historical_pin is None and not s.navigation_only and cfg.get('writable')is True and not cfg.get('frozen_head_sha256'),'跨项目只在明确当前可写目标检查候选','E_READONLY')
        if a in ('cross-source-navigation','cross-source-nodes','cross-source-block'):
            keys=('origin_id','offset')if a=='cross-source-navigation'else('origin_id','definition_id','cursor')if a=='cross-source-nodes'else('origin_id','block_id')
            w.exact(b,keys);o=self.origin(b['origin_id'])
            req={'relation':'standard-workbench-navigation','offset':b['offset'],'limit':48}if a=='cross-source-navigation'else{'relation':'node-list','definition_id':b['definition_id'],'cursor':b['cursor']}if a=='cross-source-nodes'else{'relation':'standard-block','block_id':b['block_id']}
            return self.source_query(o,{**req,'max_bytes':65536})
        if a=='cross-target-definition':
            w.exact(b,('definition_id',));return w.q(p,'standard-workbench-definition',definition_id=b['definition_id'])
        if a=='cross-copy':
            w.exact(b,('origin_id','selection'));o=self.origin(b['origin_id']);sel=b['selection']
            u.need(isinstance(sel,dict)and ((sel.get('kind')=='statements'and set(sel)=={'kind','block_id','first_statement_id','last_statement_id'})or(sel.get('kind')=='expression'and set(sel)=={'kind','node_id'})),'明确真实来源选择','E_INPUT')
            x=w.q(p,'standard-cross-copy-graph',source_workspace=str(o['path']),source_program=o['program'],selection=sel);t=x['template']
            u.need(x['program']==p and x['source_program']==o['program']and t['source_program']==o['program']and t['selection']==sel and t['schema']==TEMPLATE and hashlib.sha256(u.canonical(t)).hexdigest()==x['template_sha256'],'实际跨项目模板不符','E_PIN')
            # Explicit projection: no workspace locator exposed.
            return {'ok':True,'program':p,'origin_id':b['origin_id'],'source_program':o['program'],'template':t,'template_sha256':x['template_sha256']}
        keys=('origin_id','template','template_sha256','destination','external_values','static_target_bindings')+(('draft_sha256',)if a=='cross-paste-preview'else())
        w.exact(b,keys);o=self.origin(b['origin_id']);t=b['template']
        u.need(isinstance(t,dict)and t.get('source_program')==o['program']and t.get('schema')==TEMPLATE and hashlib.sha256(u.canonical(t)).hexdigest()==b['template_sha256'],'原来源精确历史模板不符','E_STALE')
        dest=b['destination'];u.need(isinstance(dest,dict)and set(dest)=={'block_id','old_block_sha','previous_statement_id','next_statement_id'},'明确目标块相邻位置','E_INPUT')
        vals=b['external_values'];u.need(isinstance(vals,list),'明确外部实参','E_PENDING');bindings=[]
        for z in vals:
            u.need(isinstance(z,dict)and 'source_port_id'in z and 'mode'in z,'明确外部实参身份','E_INPUT')
            if z['mode']=='port':
                u.need(set(z)=={'source_port_id','mode','destination_port_id'},'明确目标PortID','E_INPUT')
                if not z['destination_port_id']:continue
                v={'op':'ref','id':z['destination_port_id']}
            elif z['mode']=='literal':
                u.need(set(z)=={'source_port_id','mode','value'}and isinstance(z['value'],dict),'明确标量值','E_INPUT')
                if not z['value'].get('kind'):continue
                v=literal(u,z['value'])
            elif z['mode']=='':continue
            else:raise u.error('E_SCOPE','仅真实目标输入PortID或明确字面值')
            bindings.append({'source_port_id':z['source_port_id'],'value':v})
        sm=b['static_target_bindings'];u.need(isinstance(sm,list)and len(sm)<=128,'明确映射全部静态目标','E_PENDING');maps=[]
        for z in sm:
            u.need(isinstance(z,dict)and set(z)=={'source_definition_id','destination_definition_id','ports'}and isinstance(z['ports'],list),'准确目标DefID及端口映射','E_INPUT')
            if not z['destination_definition_id']:continue
            ports=[]
            for y in z['ports']:
                u.need(isinstance(y,dict)and set(y)=={'source_port_id','destination_port_id'},'准确源与目标端口','E_INPUT')
                if y['destination_port_id']:ports.append(y)
            maps.append({**z,'ports':ports})
        design={'source_workspace':str(o['path']),'template':t,'template_sha256':b['template_sha256'],'destination':dest,'external_bindings':bindings,'static_target_bindings':maps}
        x=w.q(p,'standard-cross-paste-graph-draft',design=design);d=x['draft']
        u.need(x['program']==p and d['program']==p and d['verified_source_program']==o['program']and d['schema']=='bind-cross-project-clipboard-paste-draft-v1'and d['design']==design and hashlib.sha256(u.canonical(d)).hexdigest()==x['draft_sha256'],'真实跨项目草案身份不符','E_PIN')
        if a=='cross-paste-draft':
            # Only safe, non-locator facts to browser. The original digest is
            # retained and verified again when preview recomputes full draft.
            return {'ok':True,'program':p,'draft_sha256':x['draft_sha256'],'destination_definition_id':d['destination_definition_id'],'source_definition_id':d['source_definition_id'],'static_targets':d['static_targets'],'external_bindings':d['external_bindings']}
        u.need(x['draft_sha256']==b['draft_sha256'],'原草案变化，请重新检查','E_STALE')
        req={'op':'standard_cross_paste_graph_v1','design':design,'draft_sha256':x['draft_sha256']};v=s.cli('preview',p,req,extra=['--standard','bind-0.1'])['preview'];c=v['change'];audit=c['audit']
        u.need(v['program']==p and v['status']=='checked_candidate_execution_pending'and v['runtime_cases']=='not_run_in_preview'and audit['approval_copied']is False and audit['template_sha256']==b['template_sha256']and audit['destination']==dest and audit['source_program']==o['program']and audit['destination_store_id']==p['store_id'],'真实跨项目静态候选不符','E_PIN')
        # Do not return original request/design or preview token; audit's
        # source_authority is a fixed descriptive string, never a host path.
        result={'ok':True,'program':p,'status':v['status'],'candidate_source_sha256':v['candidate_source_sha256'],'candidate_revision':v['candidate_revision'],'audit':dict(audit),'runtime_cases':v['runtime_cases'],'publication':'NOT_PUBLISHED','commit_available':False}
        z=result['audit']
        for k in ('node_mapping','allocated_node_ids','shifted_node_ids','external_bindings','local_bindings','static_targets'):
            raw=z[k];z[k]=raw[:64];z[k+'_count']=len(raw);z[k+'_omitted']=len(raw)-len(z[k]);z[k+'_sha256']=hashlib.sha256(u.canonical(raw)).hexdigest()
        u.need(len(u.canonical(result))+1<=65536,'实际跨项目回执超出图形预算','E_BUDGET');return result
