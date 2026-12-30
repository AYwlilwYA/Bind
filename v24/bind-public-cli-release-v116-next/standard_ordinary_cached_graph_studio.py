"""Exact current ordinary GraphMove HMAC navigation, opt-in host only.

Original authority + actual core check first. Persistent query-only SQLite
connection observes data_version on that same connection before/after every
authenticated read. This is a fail-closed freshness guard, not approval.
No automatic current-pin migration, source rebuild, or business Gate shortcut.
"""
import copy,hashlib,os,sqlite3,time
from pathlib import Path
from types import SimpleNamespace
import graph_index_v34 as gi
from query_object_view import canon,sha
from standard_cached_graph_studio import file_id,metrics

PROFILE='standard-0.1-workbench-direct-graph-move'
CAP=65536
LOCAL={'standard-definition','node-list','node','standard-block','standard-workbench-definition','standard-workbench-navigation','standard-workbench-roles','standard-workbench-evidence','standard-project'}
ACTIONS={'navigation','definition','nodes','node','statement-block','graph-leaf-choices','roles','evidence'}

class Workbench:
    def __init__(self,s,args,u):
        self.s,self.u=s,u;self.conn=None;self.bad=False;self.enabled=bool(getattr(args,'graph_local_index',None)or getattr(args,'graph_local_pin',None));self.ready=False;self.header=None;self.chain={};self.collect=None
        if not self.enabled:return
        u.need(args.graph_local_index and args.graph_local_pin and s.workspace and s.workspace_kind=='flat' and s.workspace_edit_profile==PROFILE and s.historical_pin is None and not s.navigation_only,'仅明确当前普通GraphMove私有索引与精确Pin','E_SCOPE')
        self.cache=gi.cache_root(Path(args.graph_local_index).absolute(),False)
        self.cache_id=(self.cache.stat().st_dev,self.cache.stat().st_ino)
        self.pin_locator=Path(args.graph_local_pin).absolute();self.pinpath=self.pin_locator.resolve()
        self.current=u.read_json(self.pinpath,4096);u.pin_exact(self.current);gi.pincheck(self.current)
        self.cfg=Path(args.workspace).resolve();cfg=u.read_json(self.cfg,16384)
        u.need(cfg.get('store_id')==self.current['store_id'] and cfg.get('edit_profile')==PROFILE,'精确原Store/Pin及profile','E_PIN')
        self.locators={k:Path(cfg[k]).absolute()for k in ('database','policy','core')}
        self.db=self.locators['database'].resolve();self.policy=self.locators['policy'].resolve();self.core=self.locators['core'].resolve()
        u.need(u.rawsha(self.core)==cfg['core_sha256'],'原固定核心SHA不符','E_PIN')
        self.keypath=self.cache/'.index-key';gi.keyfile(self.cache,False)
        here=Path(__file__).resolve().parent
        self.files={p:file_id(p)for p in (self.db,self.policy,self.core,self.cfg,self.pinpath,self.keypath,Path(u.cli),here/'standard_view_query.py',here/'standard_structure_labels.py',here/'standard_graph_variable_studio.py',here/'standard_statement_studio.py',here/'standard_graph_commit_studio.py',Path(__file__).resolve())}
        self.hashes={p:u.rawsha(p)for p in self.files if p!=self.db}
        self.engine=gi.engines()
        try:
            self.conn=sqlite3.connect(self.db.as_uri()+'?mode=ro',uri=True,isolation_level=None,timeout=2,check_same_thread=False)
            self.conn.execute('PRAGMA query_only=ON')
            self.version=self.conn.execute('PRAGMA data_version').fetchone()[0]
        except Exception:self.close();raise
    def close(self):
        if self.conn is not None:self.conn.close();self.conn=None
    def check(self,p):
        if not self.enabled:return
        u=self.u
        u.need(p==self.current,'固定当前精确Pin；重新打开/核验，不自动迁移','E_STALE')
        try:
            u.need(not self.bad and self.conn is not None,'旧视图已失效；重新打开/核验，不自动迁移','E_STALE')
            observed=self.conn.execute('PRAGMA data_version').fetchone()[0]
            u.need(observed==self.version,f'原当前权威已变化，同一只读连接观察版本 {self.version}→{observed}；旧视图拒绝','E_STALE')
            u.need((self.cache.stat().st_dev,self.cache.stat().st_ino)==self.cache_id
                   and self.pin_locator.resolve()==self.pinpath and all(q.resolve()==v for q,v in zip(self.locators.values(),(self.db,self.policy,self.core)))
                   and all(file_id(q)==v for q,v in self.files.items()) and all(u.rawsha(q)==h for q,h in self.hashes.items())
                   and self.engine==gi.engines() and all(file_id(q)==v for q,v in self.chain.items()),'原当前权威、Pin或认证索引可能变化；旧视图拒绝，重新打开','E_STALE')
        except Exception as e:
            self.bad=True
            if getattr(e,'code',None)=='E_STALE':raise
            raise u.error('E_STALE','原权威/索引监视异常；旧视图拒绝')from e
    def read(self,p,fn):
        self.check(p);u=self.u;m=metrics();r=None
        try:
            root=gi.cache_root(self.cache,False);r=gi.IndexReader(root,gi.keyfile(root,False),p,m)
            u.need(r.m.get('admission')=='exact_accepted_snapshot_original_authority_read'and r.m['standard_projection']['profile']==PROFILE and r.m['node_registry']['profile']==PROFILE and r.m['program']==p,'精确原普通图认证索引','E_SCOPE')
            chain={};a=r
            while a is not None:chain[a.path]=file_id(a.path);a=a.base
            if self.header is not None:u.need(sha(r.m)==self.header and chain==self.chain,'原认证manifest/链变化','E_STALE')
            out=fn(r)
            self.check(p)
            u.need(all(file_id(q)==v for q,v in chain.items()),'认证索引读取期间变化','E_STALE')
            if self.header is None:self.header=sha(r.m);self.chain=chain
            if self.collect is not None:self.collect.append(m)
            out['cache_metrics']=m;out['cached_exact_pin']=p
            out['freshness']='observed_unchanged_since_original_authority_check_at_response_not_future_current'
            return out
        except Exception as e:
            if not hasattr(e,'code')or getattr(e,'code',None)in ('E_CACHE','E_CACHE_MISS','E_PIN','E_STALE','E_ENGINE','E_SCOPE'):self.bad=True
            if isinstance(e,u.error):raise
            if hasattr(e,'code'):raise u.error(e.code,str(e))from e
            raise u.error('E_STALE','原认证局部索引异常；不回退全源')from e
        finally:
            if r is not None:r.close()
    def initialize(self,p):
        self.check(p)
        if self.ready:return
        u=self.u;t=time.monotonic()
        # Preserve the old current Studio's actual public core check;
        # independently obtain exact accepted stored Gate/authority metadata.
        checked=self.s.cli('check',p)
        self.check(p);x=self.s.query(p,{'relation':'standard-ordinary-workbench-session','max_bytes':CAP})
        self.check(p)
        def verify(r):
            z=r.m['standard_projection'];h=r.m['statement_history_projection'];q=x['project'];g=x['gate_evidence']
            u.need(x['program']==q['program']==g['program']==checked['program']==p and q['role_count']==0 and not q['role_scope']and g['approved_policy_sha256']==z['approved_spec_sha256']==h['approved_spec_sha256'] and x['stored_gate_sha256']==z['stored_gate_sha256'] and x['engine_pins_sha256']==h['original_engine_pins_sha256'] and x['canonical_port_declarations_sha256']==z['canonical_port_declarations_sha256'] and q['identity_registry_sha256']==z['identity_registry_sha256']==r.m['stable_node_registry_sha256'] and p['source_sha256']==z['canonical_source_sha256'] and g['checked_ir_sha256']==z['checked_ir_sha256']==checked['core']['checked_ir_sha256'] and q['transport_source_sha256']==g['transport_source_sha256']==checked['core']['source_sha256'] and q['definition_count']==len(r.ids),'原实际当前check/Gate与认证索引不一致','E_PIN')
            return {'ok':True}
        y=self.read(p,verify);self.initial_cache_metrics=y['cache_metrics'];self.data=x;self.when=time.time();self.ms=round((time.monotonic()-t)*1000,2);self.ready=True
    def session(self):
        p=self.current;self.initialize(p);q=copy.deepcopy(self.data);q['navigation']=self.navigation(p,0,48)
        q['cache_session']={'original_authority_validation_ms':self.ms,'validated_at_unix':self.when,'actual_original_core_check':True,'original_authority_metadata_verified':True,'original_gate_receipt_preserved_not_rerun':True,'initial_cache_metrics':self.initial_cache_metrics,'scope':'exact current role-free ordinary original check + accepted authority; local authenticated navigation; current at guard observation only'}
        return q
    def base(self,p,relation):return {'ok':True,'program':p,'relation':relation,'scope':'authenticated exact local accepted graph; no full source read or new behavior approval'}
    def cap(self,x):self.u.need(len(canon(x))+1<=CAP,'有界原局部查询回执','E_BUDGET');return x
    def owner(self,r,f):
        u=self.u;u.need(f in r.ids,'准确原DefID不存在','E_REFERENCE');m=r.get('definition-meta',f);u.need(m['bytes']<=2*1024*1024,'单一原定义超预算','E_BUDGET');v=r.get('definition',f);u.need(sha(v)==m['sha256'],'原局部定义SHA不符','E_CACHE');return v,m
    def navigation(self,p,offset,limit=48):
        u=self.u
        def get(r):
            ids=r.m['definitions'];u.need(type(offset)is int and 0<=offset<=len(ids)and type(limit)is int and 1<=limit<=128,'明确有界导航分页','E_QUERY')
            retired=sorted(set(r.m.get('definition_history_directory',[]))-r.ids);rows=[]
            for f in ids[offset:offset+limit]:
                c=r.get('card',f);o=c['origin'];u.need(c['id']==f,'原DefID卡不符','E_CACHE')
                rows.append({'id':f,'kind':'definition','package':o['package'],'version':o['version'],'module':o['module'],'display_name':c.get('definition_display_name',o['definition']),'role_scoped':False,'locked_dependency':False})
            return {**self.base(p,'standard-workbench-navigation'),'entry':self.data['entry'],'rows':rows,'offset':offset,'total':len(ids),'next_offset':offset+len(rows)if offset+len(rows)<len(ids)else None,'retired_definitions':{'count':len(retired),'ids':retired[:64],'omitted':max(0,len(retired)-64),'sha256':sha(retired)}}
        return self.cap(self.read(p,get))
    def definition(self,p,f):
        u=self.u
        def get(r):
            u.need(f in r.ids,'准确原DefID不存在','E_REFERENCE');c=r.get('card',f);m=r.get('definition-meta',f);h=r.get('definition-history-card',f);o=c['origin']
            u.need(c['id']==f and c['fingerprint']==m['sha256']==h['canonical_definition_sha256']and h['definition_id']==f and h['status']=='live','原定义/生命周期不符','E_CACHE')
            returns=c.get('returns');exits=None
            if returns is None or c.get('exits')not in (None,['value']):v,_=self.owner(r,f);returns=v.get('returns');exits=v.get('exits')
            ports=c['stable_ports'];u.need([v['port_identity']for v in ports]==h['live_port_ids']and all(v['display_index']==i for i,v in enumerate(ports)),'原正式PortID显示顺序不符','E_CACHE')
            # Existing public definition metadata never exposes the internal
            # index display ordinal as an extra declaration field.
            public_ports=[{k:v for k,v in row.items()if k!='display_index'}for row in ports]
            return {**self.base(p,'standard-workbench-definition'),'definition_id':f,'definition_sha256':m['sha256'],'ports':public_ports,'returns':returns,'exits':exits,'type_params':c.get('type_params',[]),'role_scoped':False,'locked_dependency':False,'display_name':h['display_name'],'created_revision':h['created_revision'],'placement':{k:o[k]for k in ('package','version','module')},'node_registry_sha256':r.m['stable_node_registry_sha256'],'port_registry_sha256':self.data['project']['port_registry_sha256']}
        return self.cap(self.read(p,get))
    def source_definition(self,p,f):
        def get(r):
            v,m=self.owner(r,f);return {**self.base(p,'standard-definition'),'definition_id':f,'definition_sha256':m['sha256'],'source_object':v}
        return self.cap(self.read(p,get))
    def page(self,p,f,cursor,human=False):
        u=self.u
        def get(r):
            u.need(f in r.ids,'准确原DefID不存在','E_REFERENCE');ids=r.get('node-list',f)
            u.need(type(cursor)is int and 0<=cursor<=len(ids),'原有界节点游标','E_QUERY')
            rows=[];limit=64 if human else 256
            x={**self.base(p,'node-list'),'definition_id':f,'nodes':rows,'total':len(ids),'next_cursor':cursor if cursor<len(ids)else None}
            for n in ids[cursor:cursor+limit]:
                m=r.get('node-meta',n)['node'];u.need(m['node_id']==n and m['definition_id']==f,'原NodeID/owner不符','E_CACHE')
                rows.append({k:m[k]for k in ('node_id','definition_id','path','kind','node_sha')})
                x['next_cursor']=cursor+len(rows)if cursor+len(rows)<len(ids)else None
                if len(canon(x))>CAP-2048:
                    rows.pop();x['next_cursor']=cursor+len(rows);break
            u.need(bool(rows)or cursor==len(ids),'单一原节点超预算','E_BUDGET')
            if human:
                # Reuse original presentation rule on a single authenticated
                # original owner; no guessed paths, no whole-source read.
                from standard_structure_labels import labels
                def owner_query(pin,rel,**kw):
                    u.need(pin==p and rel=='standard-definition' and kw=={'definition_id':f},'原标签局部查询范围','E_QUERY')
                    v,m=self.owner(r,f);u.need(m['bytes']<=CAP-1024,'单一局部原定义标签超预算','E_BUDGET')
                    return {'program':p,'definition_id':f,'definition_sha256':m['sha256'],'source_object':v}
                x=labels(SimpleNamespace(u=u,q=owner_query),p,f,x)
            return x
        return self.cap(self.read(p,get))
    def node(self,p,n,presentation=False):
        u=self.u
        def get(r):
            state=r.node_state(n);u.need(state!='retired','原NodeID已退休','E_ID_RETIRED');u.need(state=='live','原NodeID不存在','E_REFERENCE')
            m=r.get('node-meta',n);x=dict(m['node']);u.need(x['node_id']==n,'精确原NodeID不符','E_CACHE')
            limit=CAP//2 if presentation else CAP-4096
            if m['value_bytes']>limit:
                u.need(presentation,'原局部值超预算','E_BUDGET')
                return {**self.base(p,'node'),'node':{**x,'value_omitted':{'bytes':m['value_bytes'],'sha256':x['node_sha'],'reason':'bounded exact cached local view'}}}
            if m['inline']:v=r.get('node-value',n)
            else:b,_=self.owner(r,x['definition_id']);v=gi.at(b,x['path'])
            u.need(sha(v)==x['node_sha']and len(canon(v))==m['value_bytes'],'实际局部值原SHA不符','E_CACHE')
            x['value']=v
            if presentation:x['value_json']=canon(v).decode()
            return {**self.base(p,'node'),'node':x}
        return self.cap(self.read(p,get))
    def block(self,p,b):
        u=self.u
        def get(r):
            u.need(r.node_state(b)=='live' and r.has('statement-block-card',b),'精确原稳定BlockID不存在','E_REFERENCE')
            z=r.get('statement-block-card',b);c=z['card'];m=r.get('node-meta',b)['node'];rows=z['rows']
            u.need(m['kind']=='block' and m['node_id']==c['block_id']==b and m['definition_id']==c['definition_id'] and m['path']==c['path'] and m['node_sha']==c['block_sha256']and c['statement_count']==len(rows)and [x['index']for x in rows]==list(range(len(rows))),'真实原语句块/有序身份不符','E_CACHE')
            return {**self.base(p,'standard-block'),'block_id':b,'definition_id':c['definition_id'],'path':c['path'],'block_sha256':c['block_sha256'],'statements':rows}
        return self.cap(self.read(p,get))
    def local_query(self,p,rel,kw):
        self.initialize(p);u=self.u
        expected={'standard-definition':{'definition_id'},'node-list':{'definition_id','cursor'},'node':{'node_id'},'standard-block':{'block_id'},'standard-workbench-definition':{'definition_id'},'standard-workbench-navigation':{'offset','limit'},'standard-workbench-roles':set(),'standard-workbench-evidence':set(),'standard-project':set()}
        needkeys=expected.get(rel);optional={'node-list':{'cursor'},'standard-workbench-navigation':{'offset','limit'}}.get(rel,set());u.need(needkeys is not None and needkeys-optional<=set(kw)<=needkeys,'精确有界原局部请求字段','E_QUERY')
        if rel=='standard-definition':return self.source_definition(p,kw['definition_id'])
        if rel=='node-list':return self.page(p,kw['definition_id'],kw.get('cursor',0))
        if rel=='node':return self.node(p,kw['node_id'])
        if rel=='standard-block':return self.block(p,kw['block_id'])
        if rel=='standard-workbench-definition':return self.definition(p,kw['definition_id'])
        if rel=='standard-workbench-navigation':return self.navigation(p,kw.get('offset',0),kw.get('limit',48))
        # These metadata were obtained through actual original authority on
        # first open; check before and after returning the unchanged exact facts.
        self.check(p)
        if rel=='standard-project':x=copy.deepcopy(self.data['project'])
        elif rel=='standard-workbench-evidence':x=copy.deepcopy(self.data['gate_evidence'])
        else:x={**self.base(p,'standard-workbench-roles'),'roles':[]}
        self.check(p);x['cache_metrics']=metrics();x['cached_exact_pin']=p;return self.cap(x)
    def note_original_full_query(self):
        if self.collect is not None:self.full_count+=1
    def dispatch(self,w,p,body):
        self.initialize(p);u=self.u;a=body['action']
        expected={'navigation':{'offset'},'definition':{'definition_id'},'nodes':{'definition_id','cursor'},'node':{'node_id'},'statement-block':{'block_id'},'graph-leaf-choices':{'node_id'},'roles':set(),'evidence':set()}
        u.need(a in expected and set(body)=={'pin','action'}|expected[a],'精确当前认证局部操作','E_QUERY')
        if a=='navigation':return self.navigation(p,body['offset'])
        if a=='definition':return self.definition(p,body['definition_id'])
        if a=='nodes':return self.page(p,body['definition_id'],body['cursor'],human=True)
        if a=='node':return self.node(p,body['node_id'],presentation=True)
        if a=='statement-block':return self.block(p,body['block_id'])
        if a=='roles':return self.local_query(p,'standard-workbench-roles',{})
        if a=='evidence':
            x=self.local_query(p,'standard-workbench-evidence',{});x['flow_report']={'status':'not_requested','message':'原接受Gate证据，未重新运行；独立流程请选择复测。'};return x
        # Original lexical choice function and typed graph constraints are not
        # replaced. It asks the same exact w.q relations, now authenticated
        # on the same unchanged accepted Pin. Aggregate their actual metrics.
        from standard_graph_variable_studio import invoke
        self.collect=[];self.full_count=0
        try:
            x=invoke(w,p,body);self.check(p);m=metrics()
            for q in self.collect:
                for k in m:m[k]=max(m[k],q[k])if k=='chain_depth' else m[k]+q[k]
            x['cache_metrics']=m;x['cached_exact_pin']=p;x['original_full_query_count']=self.full_count
            x['freshness']='observed_unchanged_since_original_authority_check_at_response_not_future_current'
            return self.cap(x)
        finally:self.collect=None
