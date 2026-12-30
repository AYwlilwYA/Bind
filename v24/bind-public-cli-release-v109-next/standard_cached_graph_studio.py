"""Exact current accepted ordinary graph navigation from the existing HMAC index.

A persistent read-only SQLite connection watches data_version on the same
connection. It is only a conservative stale guard after original authority
validation, never a second authority, approval or acceptance check.
"""
from pathlib import Path
import sqlite3,time,copy,hashlib,os
import graph_index_v34 as gi
from query_object_view import canon,sha
PROFILE='standard-0.1-workbench-direct-multi-entry-edit'
CAP=65536
def file_id(p):
    s=Path(p).stat();return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
def metrics():
    return {k:0 for k in ('authenticated_records','authenticated_payload_bytes','source_bytes_read','semantic_full_scans','cache_files_opened','chain_depth','direct_record_reads','inherited_record_reads')}

class Watch:
    def __init__(self,owner):
        self.o=owner;self.u=owner.u;self.db=owner.db;self.conn=None;self.bad=False
        try:
            cfg=self.u.read_json(owner.cfg,16384);self.core=Path(cfg['core']).resolve()
            self.u.need(self.u.rawsha(self.core)==cfg['core_sha256'],'原固定核心SHA不符','E_PIN')
            watched=(self.db,self.core,owner.cache/'.index-key',owner.cfg,owner.policy,owner.manifest,Path(self.u.cli),*(q for q,_,_ in owner.pins.values()),*(Path(t['store'])for t in owner.tasks.values()))
            self.files={p:file_id(p)for p in watched}
            self.keysha=self.u.rawsha(owner.cache/'.index-key')
            self.conn=sqlite3.connect(self.db.as_uri()+'?mode=ro',uri=True,isolation_level=None,timeout=2,check_same_thread=False)
            self.conn.execute('PRAGMA query_only=ON')
            self.version=self.dv()
            self.engine=gi.engines()
        except Exception:
            self.close();raise
    def dv(self):
        return self.conn.execute('PRAGMA data_version').fetchone()[0]
    def check(self):
        u=self.u;o=self.o
        try:
            u.need(not self.bad and self.conn is not None and self.dv()==self.version and all(file_id(p)==v for p,v in self.files.items()) and u.rawsha(o.cache/'.index-key')==self.keysha and self.engine==gi.engines() and u.rawsha(o.cfg)==o.cfgsha and u.rawsha(o.policy)==o.policysha and u.rawsha(o.manifest)==o.msha and u.rawsha(u.cli)==u.cli_sha and all(u.rawsha(p)==h for p,h,_ in o.pins.values()),'已验证当前Pin可能变化；重新打开/核验，不自动换版本','E_STALE')
        except Exception as e:
            self.bad=True
            if getattr(e,'code',None)=='E_STALE':raise
            raise u.error('E_STALE','原权威/索引监视异常；不继续提供当前视图')from e
    def close(self):
        if self.conn is not None:self.conn.close();self.conn=None

class Cached:
    def __init__(self,owner):
        self.o=owner;self.u=owner.u;self.w=Watch(owner);self.ready=False;self.session_data=None;self.header_sha=None;self.validated_at=None
    def close(self):self.w.close()
    def check(self,p):
        self.u.need(p==self.o.current,'固定当前ProgramPin；不自动迁移到新版本','E_STALE');self.w.check()
    def read(self,p,fn):
        self.check(p);u=self.u
        root=gi.cache_root(self.o.cache,False);key=gi.keyfile(root,False);m=metrics();r=None
        try:
            r=gi.IndexReader(root,key,p,m)
            u.need(r.m.get('admission')=='exact_accepted_snapshot_original_authority_read'and r.m['standard_projection']['profile']==PROFILE and r.m['node_registry']['profile']==PROFILE and r.m['program']==p,'精确普通多入口认证索引','E_SCOPE')
            chain={};a=r
            while a is not None:chain[a.path]=file_id(a.path);a=a.base
            if self.header_sha is not None:
                u.need(sha(r.m)==self.header_sha and all(self.w.files.get(q)==v for q,v in chain.items()),'原认证索引manifest/链变化','E_STALE')
            result=fn(r)
            self.check(p)
            u.need(all(file_id(q)==v for q,v in chain.items()),'认证索引读取期间变化','E_STALE')
            if self.header_sha is None:
                self.header_sha=sha(r.m);self.w.files.update(chain)
            result['cache_metrics']=m;result['cached_exact_pin']=p;result['freshness']='observed_unchanged_since_original_authority_check_at_response_not_future_current';return result
        except Exception as e:
            if not hasattr(e,'code') or getattr(e,'code',None) in ('E_STALE','E_CACHE','E_CACHE_MISS','E_PIN','E_ENGINE'):
                self.w.bad=True
            if isinstance(e,u.error):raise
            if hasattr(e,'code'):raise u.error(e.code,str(e))from e
            raise u.error('E_STALE','原认证索引异常；不回退全源')from e
        finally:
            if r is not None:r.close()
    def initialize(self,p):
        if self.ready:self.check(p);return
        self.check(p);start=time.monotonic()
        # The existing public query reads the exact accepted original
        # Workspace snapshot and its original Gate using its normal verifier.
        # No direct SQL snapshot read and no fresh Gate exemption.
        x=self.o.s.query(p,{'relation':'standard-workbench-session','max_bytes':65536})
        self.check(p)
        def verify(r):
            q=r.m['standard_projection'];g=q['multi_root_gate']
            u=self.u
            u.need(x['program']==p and x['project']['program']==p and x['gate_evidence']['program']==p and x['gate_evidence']['approved_policy_sha256']==q['approved_spec_sha256'] and x['stored_gate_sha256']==q['stored_gate_sha256'] and x['engine_pins_sha256']==g['engine_pins_sha256'] and x['project']['identity_registry_sha256']==q['identity_registry_sha256'] and x['gate_evidence']['checked_ir_sha256']==q['checked_ir_sha256'] and p['source_sha256']==q['canonical_source_sha256'] and x['project']['definition_count']==len(r.ids),'原权威会话与认证索引不一致','E_PIN')
            roots=x['roots'];u.need(x['entry']==g['primary'] and set(roots)==set(g['entries']) and all(roots[f]==g['entries'][f]['checked_ir_sha256']for f in roots),'原已批准入口/Gate身份不符','E_PIN')
            return {'ok':True}
        y=self.read(p,verify);self.validated_at=time.time();self.session_data=x;self.ready=True
        self.initial_validation_ms=round((time.monotonic()-start)*1000,2);self.initial_cache_metrics=y['cache_metrics']
    def session(self,p):
        self.initialize(p);d=copy.deepcopy(self.session_data)
        d['navigation']=self.navigation(p,0)
        d['cache_session']={'original_authority_validation_ms':self.initial_validation_ms,'validated_at_unix':self.validated_at,'original_authority_validated_once':True,'original_gate_receipt_preserved_not_rerun':True,'initial_cache_metrics':self.initial_cache_metrics,'scope':'current-at-guard-observation only; original current authority revalidation required after any change'}
        return d
    def roots(self,p):
        self.initialize(p);self.check(p);return self.session_data['roots']
    def navigation(self,p,offset):
        u=self.u
        def get(r):
            ids=r.m['definitions'];u.need(type(offset)is int and 0<=offset<=len(ids),'有界索引导航分页','E_QUERY');rows=[]
            for f in ids[offset:offset+48]:
                c=r.get('card',f);o=c['origin'];u.need(c['id']==f,'原定义卡身份不符','E_CACHE')
                rows.append({'id':f,'kind':'definition','package':o['package'],'version':o['version'],'module':o['module'],'display_name':c.get('definition_display_name',o['definition']),'role_scoped':False,'locked_dependency':False})
            return {'ok':True,'program':p,'relation':'standard-workbench-navigation','entry':self.session_data['entry'],'rows':rows,'offset':offset,'total':len(ids),'next_offset':offset+len(rows)if offset+len(rows)<len(ids)else None}
        return self.read(p,get)
    def definition(self,p,f):
        u=self.u
        def get(r):
            u.need(type(f)is str and f in r.ids,'准确DefID不存在','E_REFERENCE');c=r.get('card',f);m=r.get('definition-meta',f);u.need(c['id']==f and c['fingerprint']==m['sha256'],'精确原定义指纹','E_CACHE')
            # Ordinary scalar/value return declaration is already in card.
            # Typed exits require exact original owner, never infer field types.
            returns=c.get('returns');exits=None
            if returns is None or c.get('exits') not in (None,['value']):
                u.need(m['bytes']<=2*1024*1024,'原局部定义超预算','E_BUDGET');v=r.get('definition',f);u.need(sha(v)==m['sha256'],'原局部定义SHA不符','E_CACHE');returns=v.get('returns');exits=v.get('exits')
            ports=c['stable_ports'];return {'ok':True,'program':p,'definition_id':f,'definition_sha256':m['sha256'],'ports':ports,'returns':returns,'exits':exits,'type_params':c.get('type_params',[]),'role_scoped':False,'locked_dependency':False,'display_name':c.get('definition_display_name',f),'node_registry_sha256':r.m['stable_node_registry_sha256'],'port_registry_sha256':self.session_data['project']['port_registry_sha256']}
        return self.read(p,get)
    def nodes(self,p,f,cursor):
        u=self.u
        def get(r):
            u.need(type(f)is str and f in r.ids,'准确DefID不存在','E_REFERENCE');ids=r.get('node-list',f);u.need(type(cursor)is int and 0<=cursor<=len(ids),'有界节点分页','E_QUERY')
            rows=[]
            for n in ids[cursor:cursor+40]:
                x=r.get('node-meta',n)['node'];u.need(x['definition_id']==f and x['node_id']==n,'原局部节点身份不符','E_CACHE');rows.append({k:x[k]for k in ('node_id','definition_id','path','kind','node_sha')})
            return {'ok':True,'program':p,'definition_id':f,'nodes':rows,'next_cursor':cursor+len(rows)if cursor+len(rows)<len(ids)else None,'total':len(ids),'scope':'authenticated original stable IDs; no full source scan'}
        return self.read(p,get)
    def node(self,p,n):
        u=self.u
        def get(r):
            state=r.node_state(n);u.need(state!='retired','原NodeID已退休','E_ID_RETIRED');u.need(state=='live','原NodeID不存在','E_REFERENCE')
            m=r.get('node-meta',n);x=dict(m['node']);u.need(x['node_id']==n,'精确原NodeID','E_CACHE')
            if m['value_bytes']>CAP//2:return {'ok':True,'program':p,'node':{**x,'value_omitted':{'bytes':m['value_bytes'],'sha256':x['node_sha'],'reason':'bounded exact cached local view'}}}
            if m['inline']:v=r.get('node-value',n)
            else:
                f=x['definition_id'];d=r.get('definition-meta',f);u.need(d['bytes']<=2*1024*1024,'单一原局部定义超预算','E_BUDGET');b=r.get('definition',f);u.need(sha(b)==d['sha256'],'原局部定义SHA不符','E_CACHE');v=gi.at(b,x['path'])
            u.need(sha(v)==x['node_sha'] and len(canon(v))==m['value_bytes'],'真实局部值原哈希不符','E_CACHE')
            return {'ok':True,'program':p,'node':{**x,'value':v,'value_json':canon(v).decode()}}
        return self.read(p,get)
    def refs(self,p,f):
        u=self.u
        def get(r):
            u.need(type(f)is str and f in r.ids,'准确DefID不存在','E_REFERENCE');rows=r.get('in',f);calls=[]
            for x in rows:
                u.need(x['target']==f and x['target_status']=='present_source','原认证引用目标不符','E_CACHE')
                if x['relation']=='call'and x.get('stable_call'):
                    z=x['stable_call'];calls.append({'owner':x['owner'],'call_node_id':z['call_node_id'],'old_node_sha':x['node_fingerprint'],'evaluation_edges':z['evaluation_edges']})
            dynamic=r.m['coverage']['unresolved_dynamic_invokes']
            out={'ok':True,'program':p,'definition_id':f,'calls':calls,'dynamic':[],'dynamic_unresolved_count':dynamic,'scope':'exact explicit incoming calls only; dynamic targets not inferred'}
            return out
        return self.read(p,get)
    def dispatch(self,p,body):
        u=self.u;self.initialize(p);act=body['action'];expected={'navigation':{'offset'},'definition':{'definition_id'},'nodes':{'definition_id','cursor'},'node':{'node_id'},'refs':{'definition_id'},'roles':set(),'evidence':set()}
        u.need(act in expected and set(body)=={'pin','action'}|expected[act],'明确局部认证索引查询','E_QUERY')
        if act=='navigation':x=self.navigation(p,body['offset'])
        elif act=='definition':x=self.definition(p,body['definition_id'])
        elif act=='nodes':x=self.nodes(p,body['definition_id'],body['cursor'])
        elif act=='node':x=self.node(p,body['node_id'])
        elif act=='refs':x=self.refs(p,body['definition_id'])
        elif act=='roles':x={'ok':True,'program':p,'roles':[],'scope':'exact initial ordinary role-free verified authority'}
        else:x={**copy.deepcopy(self.session_data['gate_evidence']),'flow_report':{'status':'not_requested','message':'原接受Gate证据，未重新运行；独立流程请选择复测。'}}
        self.check(p);u.need(len(canon(x))<=CAP,'有界原局部回执','E_BUDGET');return x
