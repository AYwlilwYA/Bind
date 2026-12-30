"""Bounded read-only typed card projection; no source/identity authority."""
def cards(studio,pin,fid,need,digest):
    def read(f):
        x=studio.cli('read',pin,extra=['--id',f,'--max-bytes','65536'])
        rs=x['query']['rows'];need(len(rs)==1 and rs[0]['id']==f and isinstance(rs[0].get('source_object'),dict),'需要完整精确函数对象','E_SCOPE')
        return rs[0]['source_object']
    def rows(f):
        out=[];cursor=0
        for _ in range(32):
            q=studio.query(pin,{'relation':'node-list','definition_id':f,'cursor':cursor,'max_bytes':65536})
            out+=q['nodes'];cursor=q['next_cursor']
            if cursor is None:return out
        need(False,'节点预算不足；请缩小定义','E_BUDGET')
    def at(obj,path):
        for p in path:obj=obj[p]
        return obj
    def node(r,obj):
        v=at(obj,r['path']);need(digest(v)==r['node_sha'],'节点内容或身份不符','E_PIN');return v
    obj=read(fid); rs=rows(fid); idx={tuple(r['path']):r for r in rs}
    declarations=[];cases=[];matches=[];fields=[];producers=[]
    cache={fid:obj}
    def source(f):
        if f not in cache:cache[f]=read(f)
        return cache[f]
    for r in rs:
        p=tuple(r['path'])
        if r['kind']=='exit':declarations.append({**r,'tag':p[-1],'payload_type':node(r,obj)})
        if r['kind']=='stmt':
            v=node(r,obj)
            if v.get('op')=='end' and isinstance(obj.get('exits'),dict):
                producers.append({**r,'tag':v.get('reason','value')})
            if v.get('op')=='match':
                val=v['value'];target=val.get('target') if val.get('op')=='call' else None
                ext=source(target).get('exits') if target else None
                matches.append({**r,'target':target,'declared_cases':list(ext) if isinstance(ext,dict) else None,'handled_cases':list(v['cases'])})
        if r['kind']!='case':continue
        v=node(r,obj);mp=p[:-2];m=at(obj,mp);val=m['value'];target=val.get('target') if val.get('op')=='call'else None;ext=source(target).get('exits') if target else None
        payload=ext.get(p[-1]) if isinstance(ext,dict)else None
        bind=v.get('bind');b=idx.get(p+('bind',));block=idx[p+('body',)]
        cases.append({**r,'tag':p[-1],'binder':bind,'binder_id':b['node_id']if b else None,'block_id':block['node_id'],'match_id':idx[mp]['node_id'],'target':target,'payload_type':payload})
        if not bind or not (isinstance(payload,dict) and isinstance(payload.get('record'),dict)):continue
        for e in rs:
            ep=tuple(e['path'])
            if e['kind']!='expr' or ep[:len(p)+1]!=p+('body',):continue
            ex=node(e,obj)
            # No shadowing inference: only direct body statements, not nested binders/blocks;
            # preceding statements may rebind the payload name, so exclude those.
            if len(ep)<len(p)+3 or not isinstance(ep[len(p)+1],int):continue
            st_i=ep[len(p)+1];subpath=ep[len(p)+2:]
            if st_i!=0:continue # no inferred mutable/rebinding flow before this read
            if 'body'in subpath or 'cases'in subpath or 'else'in subpath:continue
            if any(s.get('op')in ('bind','unbind')and s.get('target')==bind for s in v['body'][:st_i]):continue
            a=ex.get('args',[])
            if ex.get('op')=='prim'and ex.get('name')=='get'and len(a)==2 and a[0]=={'op':'ref','id':bind}and a[1].get('op')=='const' and isinstance(a[1].get('value'),str):
                current=a[1]['value'];record=payload['record']
                if current in record:fields.append({**e,'case':p[-1],'binder':bind,'field':current,'field_type':record[current],'choices':[{ 'name':k,'type':t}for k,t in record.items()if t==record[current]]})
    # All definitions' direct call sites and matching consumer arms for an exit table,
    # explicitly report unsupported/non-direct consumption, never claim full semantic coverage.
    impact=[];coverage='not_requested'
    if declarations:
        nav=studio.navigation(pin)
        if nav['next_offset'] is not None or nav['total']>100:coverage='unknown_definition_budget'
        else:
            coverage='exact_direct_syntax_only'
            for row in nav['rows']:
                if row.get('kind')!='definition':coverage='unknown_external';continue
                f=row['id'];o=source(f);rr=rs if f==fid else rows(f);ii={tuple(r['path']):r for r in rr}
                for r in rr:
                    if r['kind']!='expr':continue
                    z=node(r,o)
                    if z.get('op') not in ('call','closure')or z.get('target')!=fid:continue
                    q=tuple(r['path']);pr=ii.get(q[:-1]);match=None
                    if z['op']=='call' and q[-1:] == ('value',) and pr and pr['kind']=='stmt':
                        st=node(pr,o)
                        if st.get('op')=='match':match={ 'node_id':pr['node_id'],'cases':list(st['cases'])}
                    impact.append({'definition_id':f,'call_id':r['node_id'],'relation':z['op'],'match':match})
                    if match is None:coverage='unknown_non_direct_consumer'
                    need(len(impact)<=128,'调用影响超出显示限额','E_BUDGET')
    need(len(cases)+len(declarations)+len(matches)+len(fields)+len(producers)<=256,'卡片超过显示限额','E_BUDGET')
    return {'ok':True,'program':pin,'definition_id':fid,'definition_sha':digest(obj),'exits':declarations,'producers':producers,'cases':cases,'matches':matches,'fields':fields,'direct_consumers':impact,'coverage':coverage,'note':'精确源直接调用/直接match，静态类型来自被调用定义；非直接/动态语义不猜测，最终以原编译器和独立Gate为准。'}
