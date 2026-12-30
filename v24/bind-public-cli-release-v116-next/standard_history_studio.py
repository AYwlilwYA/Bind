"""Read-only display of the existing authenticated exact two-pin comparison.
Host chooses cache and exact historical pin files; browser supplies only a
stable selected node ID. No index construction, fallback, approval or writes.
"""
import subprocess,tempfile,re
from pathlib import Path

class HistoryView:
    def __init__(self,s,u):
        self.s=s;self.u=u;self.pins=[]
        a=s.args
        self.statement=s.workspace_edit_profile=='standard-0.1-workbench-direct-statement'
        self.definition=s.workspace_edit_profile=='standard-0.1-workbench-direct-definition'
        self.cache=getattr(a,'standard_history_cache',None)
        paths=getattr(a,'standard_history_pin',None) or []
        u.need(bool(self.cache)==bool(paths)and (not paths or 2<=len(paths)<=17),
               '精确缓存和2至17个原已接受版本文件须同时提供','E_PIN')
        if not paths:return
        u.need(s.workspace_edit_profile in ('standard-0.1-workbench-direct-large','standard-0.1-workbench-direct-statement','standard-0.1-workbench-direct-definition'),
               '仅真实direct-large、statement或definition工作区的各自历史对比已验证','E_SCOPE')
        for path in paths:
            x=u.read_json(path,65536);u.pin_exact(x);self.pins.append(x)
        self.pins.sort(key=lambda x:x['revision'])
        u.need(len({x['store_id']for x in self.pins})==1 and len({x['revision']for x in self.pins})==len(self.pins),
               '历史版本必须同一工作区且无重复','E_PIN')
        cfg=u.read_json(a.workspace,16384)
        u.need(cfg.get('store_id')==self.pins[0]['store_id'],'历史必须属于本机选定工作区','E_PIN')
        u.need(s.historical_pin is None or s.historical_pin==self.pins[-1],'指定历史视图必须等于对比终点Pin','E_PIN')
        self.cache=Path(self.cache).resolve()
    def meta(self,p):
        if not self.pins:return {'enabled':False}
        return {'enabled':self.pins[-1]==p,'base_program':self.pins[0],'current_program':self.pins[-1],
                'explicit_pins':len(self.pins),'statement_history':self.statement,'definition_history':self.definition,'explicit_revisions':[q['revision']for q in self.pins],'status':'exact_explicit_pins_only_current_head_not_checked'if self.pins[-1]==p else'stale_current_pin'}
    def compare(self,p,node_id):
        u=self.u
        u.need(not self.definition,'新定义历史须明确独立DefID查询，不放宽旧比较','E_SCOPE')
        u.need(self.meta(p)['enabled'],'指定历史与当前工作区版本不同，重新启动并明确选择实际历史','E_STALE')
        u.need(isinstance(node_id,str)and re.fullmatch(r'[NB][0-9]{1,12}' if self.statement else r'N[0-9]{1,12}',node_id),'明确稳定节点身份','E_INPUT')
        u.need(u.rawsha(u.cli)==u.cli_sha,'固定CLI身份不符','E_ENGINE')
        with tempfile.TemporaryDirectory(prefix='studio-owner-history-')as d:
            paths=[]
            for i,x in enumerate(self.pins):
                f=Path(d)/str(i);f.write_bytes(u.canonical(x));paths.append(str(f))
            cmd=[str(u.cli),'project','compare-impact','--index-cache',str(self.cache),'--base-pin',paths[0],'--pin',paths[-1],'--node-id',node_id,'--max-bytes','65536']
            if self.statement:cmd+=['--statement-history']
            for f in paths[1:-1]:cmd+=['--history-pin',f]
            try:r=subprocess.run(cmd,capture_output=True,timeout=180)
            except subprocess.TimeoutExpired as e:raise u.error('E_TIMEOUT','精确历史查询超时')from e
            u.need(u.rawsha(u.cli)==u.cli_sha and len(r.stdout)<=65536,'真实固定CLI输出不符','E_ENGINE')
            x=u.parse_json(r.stdout)
            if r.returncode or not x.get('ok'):raise u.error(x.get('code','E_ENGINE'),x.get('error','精确历史查询被拒绝'))
            u.need(x.get('schema')==('bind-authenticated-statement-history-v1' if self.statement else'bind-authenticated-owner-impact-v1')and x.get('base_program')==self.pins[0]and x.get('current_program')==p
                   and x.get('selected_node_id')==node_id and x.get('authorization_granted')is False and x.get('committed')is False
                   and x.get('metrics',{}).get('source_bytes_read')==0 and x['metrics'].get('semantic_full_scans')==0,
                   '真实认证历史返回不符','E_PIN')
            if self.statement:
                rows=x.get('history_checks');u.need(isinstance(rows,list)and len(rows)==p['revision']-self.pins[0]['revision']+1,'连续精确已接受历史不完整','E_PIN')
                for i,row in enumerate(rows):
                    q=row['program'];u.pin_exact(q);u.need(q['store_id']==p['store_id']and q['revision']==self.pins[0]['revision']+i and row['identity']['node_id']==node_id and row['identity']['status']in ('live','retired','absent_from_exact_registry_not_retirement'),'真实身份历史不符','E_PIN')
                actual={row['program']['revision']:row['program']for row in rows}
                u.need(all(actual.get(v['revision'])==v for v in self.pins),'明确中间历史Pin不符','E_PIN')
            return x

    def _definition_enabled(self,p):
        u=self.u;u.need(self.definition,'仅精确定义生命周期历史权威','E_SCOPE');u.need(self.meta(p)['enabled'],'指定历史与当前工作区版本不同','E_STALE')
        u.need(u.rawsha(u.cli)==u.cli_sha,'固定CLI身份不符','E_ENGINE')
    def _defid(self,v):
        return isinstance(v,str)and 0<len(v.encode())<=512 and '::'in v and not any(ord(c)<32 or ord(c)==127 for c in v)
    def _cached_result(self,cmd,cap):
        u=self.u
        try:r=subprocess.run(cmd,capture_output=True,timeout=180)
        except subprocess.TimeoutExpired as e:raise u.error('E_TIMEOUT','精确历史查询超时')from e
        u.need(u.rawsha(u.cli)==u.cli_sha and len(r.stdout)<=cap,'真实固定CLI输出不符','E_ENGINE')
        x=u.parse_json(r.stdout)
        if r.returncode or not x.get('ok'):raise u.error(x.get('code','E_ENGINE'),x.get('error','精确历史查询被拒绝'))
        return x
    def definition_compare(self,p,f):
        self._definition_enabled(p);u=self.u;u.need(self._defid(f),'准确稳定DefID','E_INPUT')
        with tempfile.TemporaryDirectory(prefix='studio-definition-history-')as d:
            paths=[]
            for i,x in enumerate(self.pins):
                q=Path(d)/str(i);q.write_bytes(u.canonical(x));paths.append(str(q))
            cmd=[str(u.cli),'project','compare-impact','--index-cache',str(self.cache),'--definition-history','--definition-id',f,'--base-pin',paths[0],'--pin',paths[-1],'--max-bytes','65536']
            for q in paths[1:-1]:cmd+=['--history-pin',q]
            x=self._cached_result(cmd,65536)
            u.need(x.get('schema')=='bind-authenticated-definition-history-v1'and x.get('selected_definition_id')==f and x.get('base_program')==self.pins[0]and x.get('current_program')==p
                   and x.get('authorization_granted')is False and x.get('committed')is False and x.get('metrics',{}).get('source_bytes_read')==0 and x['metrics'].get('semantic_full_scans')==0,
                   '定义历史实际认证回执不符','E_PIN')
            rows=x.get('history_checks');u.need(isinstance(rows,list)and len(rows)==p['revision']-self.pins[0]['revision']+1,'连续精确接受历史不完整','E_PIN')
            for i,row in enumerate(rows):
                q=row['program'];u.pin_exact(q)
                u.need(q['store_id']==p['store_id']and q['revision']==self.pins[0]['revision']+i and row['identity']['definition_id']==f and row['identity']['status']in ('live','retired','absent_from_exact_registry_not_retirement'),'真实定义身份历史不同','E_PIN')
            actual={r['program']['revision']:r['program']for r in rows}
            u.need(all(actual.get(q['revision'])==q for q in self.pins),'明确中间Pin不同','E_PIN')
            return x
    def definition_page(self,p,revision,relation,selection,offset,ctx):
        self._definition_enabled(p);u=self.u
        u.need(type(revision)is int,'明确已由本机指定的原接受revision','E_INPUT')
        q=next((x for x in self.pins if x['revision']==revision),None)
        u.need(q is not None,'此版本未提供精确本机Pin，不能猜测','E_PIN')
        u.need(relation in ('definition-history','port-history'),'仅明确原定义和静态端口历史查询','E_SCOPE')
        u.need(self._defid(selection)if relation=='definition-history'else isinstance(selection,str)and re.fullmatch(r'port:[1-9][0-9]{0,12}',selection)is not None,'明确稳定选择身份','E_INPUT')
        u.need(type(offset)is int and 0<=offset<=100000 and ((offset==0 and ctx is None)or(offset>0 and isinstance(ctx,str)and re.fullmatch('[0-9a-f]{64}',ctx)is not None)),'精确有界分页及原上下文','E_PIN')
        with tempfile.TemporaryDirectory(prefix='studio-definition-history-page-')as d:
            f=Path(d)/'pin';f.write_bytes(u.canonical(q))
            cmd=[str(u.cli),'project','inspect','--index-cache',str(self.cache),'--pin',str(f),'--index-relation',relation,'--definition'if relation=='definition-history'else'--port-id',selection,'--limit','8','--offset',str(offset),'--max-bytes','32768']
            if ctx is not None:cmd+=['--index-context-sha256',ctx]
            x=self._cached_result(cmd,32768);y=x['query'];card=y['card']
            u.need(x.get('schema')=='bind-project-inspect-index-v1'and x.get('program')==q and y['selection']==selection and y['relation']==relation and y['offset']==offset
                   and (ctx is None or y['index_context_sha256']==ctx) and card['definition_id'if relation=='definition-history'else'port_id']==selection
                   and card['status']in ('live','retired') and y['metrics']['source_bytes_read']==0 and y['metrics']['semantic_full_scans']==0,
                   '真实历史页身份或固定上下文不同','E_PIN')
            return x
