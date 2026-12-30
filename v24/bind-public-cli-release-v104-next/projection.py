"""Human-only labels for the exact source object returned by public Bind read.
Checked flows and references come from the real CLI, not from this formatter.
Never use display cards to reconstruct a source object or an edit request.
"""
import hashlib,json

def js(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),sort_keys=True,allow_nan=False)
NAMES={'requests':'请求列表','request':'请求','req':'本次请求','state':'状态','out':'结果列表','results':'结果列表','result':'结果','i':'索引','r':'本次处理结果','available':'可用数量','held':'保留数量','sold':'已售数量','qty':'数量','sku':'商品编号','items':'库存项目','orders':'订单列表','id':'编号','status':'状态标记','action':'操作类型','kind':'类型','ok':'成功标记','reason':'原因','index':'索引','count':'计数','x':'x','y':'y'}

def name(x):
    if not isinstance(x,str):return js(x)
    return (NAMES[x]+'（'+x+'）') if x in NAMES and NAMES[x]!=x else x

def typ(v):
    if isinstance(v,str):return {'any':'动态值（any）','i64':'64位整数','bool':'真假','text':'文本','unit':'空值','group':'任务组','task':'任务','context':'执行上下文'}.get(v,v)
    if isinstance(v,dict) and 'list'in v:return '列表<'+typ(v['list'])+'>'
    if isinstance(v,dict) and 'record'in v:return '记录 '+js(v['record'])
    return js(v)

BIN={'add':'+','int_add':'+','sub':'−','mul':'×','div':'÷','mod':'余数','eq':'=','ne':'≠','lt':'<','less':'<','le':'≤','gt':'>','ge':'≥','and':'且','or':'或'}
PRIM={'alloc':'分配单元','read':'读取单元','write':'写入单元','cell_read':'共享状态读取','cell_write':'共享状态写入','group_new':'创建任务组','group_close':'关闭任务组加入入口','group_cancel':'取消任务','context_id':'当前执行上下文','now':'当前时钟','keys':'取得键列表','has':'检查是否有键','put':'更新字段','remove':'移除元素','drop_key':'删除字段','is_list':'检查是否列表','is_record':'检查是否记录','is_i64':'检查是否整数','is_text':'检查是否文本','is_bool':'检查是否真假','is_unit':'检查是否空值','slice':'截取','concat':'拼接','join_text':'连接文本','select':'在已求值的选项中选择（非控制分支）'}

def body_projection(row,outgoing,checked=None):
    root=row['source_object'];prefix=row['origin']['path'];fid=row['id'];refs={tuple(r['locator'][len(prefix):]):r for r in outgoing if r['owner']==fid and r['locator'][:len(prefix)]==prefix}
    branch={}
    if checked:
        for b in checked.get('outline',{}).get('rows',[]):
            for e in b['normal_paths']:
                if 'guard'in e:
                    g=e['guard'];branch.setdefault(g['path'],{})[g['condition']]={'pc':g['pc'],'static':e.get('branch_analysis'),'trace':e.get('actual_trace'),'structural':e['status']}
    state={'nodes':0,'omitted':False,'unknown':0}
    def anchor(node,path,category):
        # The view is a locator, never a writable source. The server checks
        # this exact node again against the public ProgramPin/anchor query
        # before constructing any semantic delta.
        if not isinstance(node,dict):return None
        return {'locator':prefix+path,'relative_path':path,'node_sha':hashlib.sha256(js(node).encode()).hexdigest(),'kind':category}
    def producer(v,path):
        if not isinstance(v,dict):return {'kind':'unknown','anchor':None}
        op=v.get('op')
        return {'kind':'reference' if op=='ref' else 'call_result' if op=='call' else 'expression',
            'reference':v.get('id') if op=='ref' else None,
            'anchor':anchor(v,path,'expr')}

    def cap(s):return s if len(s)<=1000 else s[:992]+'…（显示截断）'
    def expr(v,path,depth=0):
        # Bound presentation only. Exact source is available separately.
        if depth>16 or state['nodes']>600:state['omitted']=True;return '…（表达式省略）',[]
        state['nodes']+=1
        if not isinstance(v,dict):state['unknown']+=1;return '未展开表达式 '+cap(js(v)),[]
        op=v.get('op');calls=[]
        def ex(a,p):
            t,c=expr(a,p,depth+1);calls.extend(c);return t
        if op=='const':return cap(js(v.get('value'))),[]
        if op=='ref':return name(v.get('id')),[]
        if op=='list':return '['+', '.join(ex(a,path+['items',i]) for i,a in enumerate(v.get('items',[])))+']',calls
        if op=='record':return '{'+', '.join(name(k)+': '+ex(a,path+['fields',k])for k,a in v.get('fields',{}).items())+'}',calls
        if op in ('call','closure','invoke','foreign_call'):
            key='captures' if op=='closure' else 'args';edges=v.get(key,[])
            slots=[{'port':a.get('port'),'value':ex(a['value'],path+[key,i,'value']),'producer':producer(a['value'],path+[key,i,'value']),'order':i}for i,a in enumerate(edges)]
            if op=='invoke':target=ex(v['value'],path+['value']);ref=None;label='动态调用 '+target;state['unknown']+=1
            else:
                ref=refs.get(tuple(path));target=ref.get('target') if ref else None
                label=('建立闭包 ' if op=='closure' else '调用 ')+(target or '未解析目标 '+cap(js(v.get('target'))))
                if not ref or ref.get('target_status')!='present_source':state['unknown']+=1
            card={'label':label,'target':target if ref and ref.get('target_status')=='present_source' else None,'slots':slots,'path':path,'relation':ref.get('relation') if ref else 'unknown_dynamic_or_unresolved','source_reference':ref,'anchor':anchor(v,path,'expr'),'source_op':op}
            return cap(label+'（'+', '.join(str(a['port'])+' ← '+a['value']for a in slots)+'）'),calls+[card]
        if op=='prim':
            p=v.get('name');a=[ex(c,path+['args',i])for i,c in enumerate(v.get('args',[]))]
            if p in BIN and len(a)==2:return cap('('+a[0]+' '+BIN[p]+' '+a[1]+')'),calls
            if p=='not' and len(a)==1:return '非（'+a[0]+'）',calls
            if p=='len' and len(a)==1:return a[0]+'的数量',calls
            if p=='get' and len(a)==2:return cap(a[0]+'['+a[1]+']'),calls
            if p=='append' and len(a)==2:return cap('向 '+a[0]+' 追加 '+a[1]),calls
            return cap(PRIM.get(p,'未本地化运算 '+str(p))+'（'+', '.join(a)+'）'),calls
        # New/unsupported source expression: don't invent semantics.
        state['unknown']+=1;return '未展开 '+str(op)+'：'+cap(js(v)),[]
    def stmts(body,path,depth=0):
        blocks=[]
        for i,s in enumerate(body):
            p=path+[i]
            if depth>12 or state['nodes']>600 or len(blocks)>=80:
                state['omitted']=True;blocks.append({'kind':'unknown','title':'后续内容省略；展开原始定义查看','path':p,'description':'显示范围限制，不表示没有后续执行。'});break
            state['nodes']+=1;op=s.get('op');calls=[];groups=[];desc='';kind='set';title='未展开操作 '+str(op)
            def ex(a,k='value'):
                t,c=expr(a,p+[k]);calls.extend(c);return t
            if op=='bind':
                if s.get('value') is None:title='解除绑定 '+name(s.get('target'));desc='解除当前局部绑定，不自动改其他对象。'
                else:title='设置 '+name(s.get('target'));desc=ex(s['value'])
            elif op=='activate':
                mode=s.get('mode');kind='control';title=('当条件成立时重复' if mode=='keep' else '判断条件')+'：'+ex(s['cond'],'cond');desc='每轮重新判断条件。' if mode=='keep' else '条件为真只执行真分支，否则进入假分支。'
                for field,condition,label in [('body','true','条件成立 → '+('执行循环体后重新判断' if mode=='keep' else '执行')),('else','false','条件不成立 → '+('退出循环' if mode=='keep' else '执行否则分支'))]:
                    groups.append({'label':label,'condition':condition,'blocks':stmts(s.get(field,[]),p+[field],depth+1)})
            elif op=='end':kind='return';title='结束并返回'+('（'+s['reason']+'）' if s.get('reason','value')!='value' else '');desc=ex(s['value'])
            elif op=='emit':kind='effect';title='发送事件 '+str(s.get('event'));desc=ex(s['value'])
            elif op=='wait':kind='effect';title='等待事件 '+str(s.get('event'));desc='将等待结果绑定到 '+name(s.get('target'));desc+=('；超时 '+ex(s['timeout'],'timeout')) if 'timeout'in s else '；未声明超时'
            elif op=='spawn':
                kind='effect';title='启动并行任务';group=ex(s['group'],'group');r=refs.get(tuple(p));target=r.get('target') if r else None;slots=[]
                for ix,a in enumerate(s.get('args',[])):
                    t,c=expr(a['value'],p+['args',ix,'value']);calls+=c;slots.append({'port':a['port'],'value':t,'producer':producer(a['value'],p+['args',ix,'value']),'order':ix})
                calls.append({'label':'任务定义 '+str(target or s.get('target')),'target':target if r and r.get('target_status')=='present_source'else None,'slots':slots,'path':p,'source_reference':r,'relation':'spawn','anchor':anchor(s,p,'stmt'),'source_op':'spawn'});desc='加入任务组 '+group
            elif op=='join':kind='effect';title='等待任务组汇合';desc=ex(s['group'],'group')+' → '+name(s.get('target'))
            elif op=='atomic':kind='effect';title='原子事务';desc='冲突时可能恢复检查点并重试；不是已发生的冲突。';groups.append({'label':'事务内操作','condition':'transaction','blocks':stmts(s.get('body',[]),p+['body'],depth+1)})
            else:kind='unknown';desc=cap(js(s));state['unknown']+=1
            if calls and kind=='set':kind='call'
            irpath='$/defs/'+fid+'/'+ '/'.join(map(str,p))
            blocks.append({'kind':kind,'title':cap(title),'description':cap(desc),'path':p,'checked_branch':branch.get(irpath),'calls':calls,'groups':groups,
                'anchor':anchor(s,p,'stmt'),'local_reference':s.get('target') if op=='bind' and isinstance(s.get('target'),str) and s.get('value') is not None else None,
                'sockets':[{'label':label,'anchor':anchor(s[field],p+[field],'expr'),'producer':producer(s[field],p+[field])}for field,label in [('value','值 / 返回值'),('cond','条件'),('timeout','超时'),('group','任务组')]if isinstance(s.get(field),dict)]})
        return blocks
    blocks=stmts(root.get('body',[]),['body']);return {'blocks':blocks,'ports':[{'id':p['id'],'display':name(p['id']),'type':typ(p['type'])}for p in row.get('ports',[])],
       'returns':typ(row.get('returns')),'source_json':js(root),'coverage':{'display_omitted':state['omitted'],'unknown_display_operations':state['unknown'],'source_reference_rows':len(outgoing),'checked_branch_annotations':len(branch),'display_only':True}}
