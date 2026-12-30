"""Host-pinned graph request catalog, ordinary current Studio only.

No browser-supplied source path, request, approval, original preview token or
authority. The V102 helper and actual original compact planner own checks;
ordinary two-stage graph commit owns explicit acceptance.
"""
import copy,hashlib,os,stat,tempfile
from pathlib import Path

OPS={'standard_replace_node_v1','standard_replace_leaf_v1','standard_statement_insert_v1','standard_statement_delete_v1'}

class Workbench:
    def __init__(self,s,args,u):
        self.s,self.u=s,u;self.items={};self.cache=None;self.session_item=None
        specs=getattr(args,'graph_reproposal_request',None)or []
        cache=getattr(args,'graph_reproposal_cache',None)
        if not specs and cache is None:return
        u.need(cache is not None and s.graph_commit.enabled() and len(specs)<=4,'需要本机明确小提交授权、私有索引和最多四份可选固定请求','E_SCOPE')
        self.cache=Path(cache).absolute();self.cache_identity=self.private_cache()
        for pinpath,reqpath in specs:
            pinpath=Path(pinpath).resolve();reqpath=Path(reqpath).resolve()
            p=u.read_json(pinpath,4096);u.pin_exact(p);r=u.read_json(reqpath,65536)
            u.need(p['store_id']==s.graph_commit.config()['store_id'] and isinstance(r,dict) and r.get('op')in OPS and len(u.canonical(r))<=35000,'明确原Store与有限现有图节点/语句请求','E_PIN')
            id=hashlib.sha256(u.canonical([p,r])).hexdigest()
            u.need(id not in self.items,'本机重复请求','E_INPUT')
            self.items[id]={'program':p,'request':r,'paths':(pinpath,reqpath),'hashes':(u.rawsha(pinpath),u.rawsha(reqpath))}
    def private_cache(self):
        s=self.cache.lstat();self.u.need(stat.S_ISDIR(s.st_mode) and s.st_uid==os.getuid() and not(s.st_mode&0o077),'必须原本机私有真实索引目录','E_CACHE')
        return (s.st_dev,s.st_ino)
    def enabled(self):return self.cache is not None
    def remember(self,p,req):
        # Volatile latest checked ordinary UI request; not a second authority,
        # not a candidate certificate, no old preview token and no disk write.
        if not self.enabled():return
        self.s.graph_commit.config();self.u.pin_exact(p)
        id=hashlib.sha256(self.u.canonical([p,req])).hexdigest()
        self.session_item={'id':id,'program':copy.deepcopy(p),'request':copy.deepcopy(req)}
    def forget(self,req):
        if self.session_item is not None and self.session_item['request']==req:self.session_item=None
    def all_ids(self):
        return list(self.items)+([self.session_item['id']]if self.session_item is not None and self.session_item['id']not in self.items else [])

    def item(self,id):
        u=self.u;self.s.graph_commit.config()
        u.need(self.enabled() and self.cache_identity==self.private_cache(),'本机固定重提案范围已变化','E_SCOPE')
        u.need(isinstance(id,str) and id in self.all_ids(),'只接受本机固定或本会话实际生成的明确请求','E_INPUT')
        if id not in self.items:
            x=self.session_item;u.need(x is not None and x['id']==id,'原会话请求已被替换','E_STALE')
            return x
        x=self.items[id];u.need(tuple(u.rawsha(p)for p in x['paths'])==x['hashes'],'原本机固定请求或Pin文件已变化','E_STALE')
        return x
    def meta(self,p):
        if not self.enabled():return {'enabled':False}
        rows=[]
        for id in self.all_ids():
            x=self.item(id);a=x['program'];r=x['request']
            mode='exact_current'if a==p else 'adjacent_reproposal'if a['store_id']==p['store_id']and type(p['revision'])is int and a['revision']+1==p['revision']else'unsupported'
            rows.append({'id':id,'base_revision':a['revision'],'mode':mode,'operation':r['op'],'node_id':r.get('node_id'),'block_id':r.get('block_id'),'previous_statement_id':r.get('previous_statement_id'),'next_statement_id':r.get('next_statement_id'),'request_sha256':self.s.graph_commit.hash(r),'origin':'host_fixed' if id in self.items else 'this_volatile_session'})
        return {'enabled':True,'items':rows,'scope':'host-fixed or this session actual typed request, exact current or adjacent history; no automatic commit'}
    def checked(self,p,id):
        x=self.item(id);a=x['program'];r=x['request'];u=self.u
        if a==p:
            v=self.s.cli('preview-graph-edit-compact',p,r,extra=['--max-bytes','65536'])
        else:
            u.need(a['store_id']==p['store_id'] and type(p['revision'])is int and a['revision']+1==p['revision'],'只支持原确切版本或相邻已接受新版本；不得隐式跳版本','E_STALE')
            with tempfile.TemporaryDirectory(prefix='studio-reproposal-')as t:
                l=Path(t)/'old.json';n=Path(t)/'current.json';l.write_bytes(u.canonical(a));n.write_bytes(u.canonical(p))
                v=self.s.cli('repropose-graph-edit',request=r,extra=['--base-pin',l,'--current-pin',n,'--cache-dir',self.cache,'--max-bytes','65536'])
        u.need(v.get('base_program')==a and v.get('current_program')==p and v.get('request')==r and v.get('committed')is False and v.get('authorization_granted')is False,'真实紧凑候选范围与固定请求不符','E_PIN')
        pv=copy.deepcopy(v['new_preview']);pv['program']=p;pv['request']=r
        self.s.graph_commit.check_preview(p,r,pv,compact=True)
        return x,v,pv
    def invoke(self,p,b):
        self.u.need(set(b)=={'pin','action','catalog_id'} and b['action']=='graph-reproposal-preview','只允许选原本机固定请求；不收任意请求或路径','E_INPUT')
        self.s.graph_commit.clear()
        id=b['catalog_id'];x,v,pv=self.checked(p,id)
        out={'ok':True,'program':p,'base_revision':x['program']['revision'],'status':'checked_not_business_executed','owner':v['owner'],'operation':x['request']['op'],'exact_request':copy.deepcopy(x['request']),'candidate_source_sha256':pv['candidate_source_sha256'],'candidate_revision':pv['candidate_revision'],'approved_spec_sha256':pv['approved_spec_sha256'],'changed_definitions':v['changed_definitions'],'original_gate_pending':True,'committed':False}
        return self.s.graph_commit.offer(p,x['request'],pv,out,compact_id=id)
