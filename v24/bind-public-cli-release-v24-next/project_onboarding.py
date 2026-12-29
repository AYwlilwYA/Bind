"""Small explicit ordinary starter projects, using existing public checks and authority.
No second source format, silent business approval, registry or external effect.
"""
from __future__ import annotations
import hashlib, json, os, shlex, subprocess, sys, tempfile
from pathlib import Path

def register(subs):
    p=subs.add_parser('new-project',help='新建 Bind 入门项目（默认普通文件；显式选择演示规则才建立可编辑工作区）')
    p.add_argument('--template',choices=('hello','add','graph'),required=True)
    p.add_argument('--directory',type=Path,help='必须是不存在的新目录')
    p.add_argument('--describe',action='store_true',help='查看模板、示例目标和预期结果；不写文件')
    p.add_argument('--demo-policy',choices=('hello-exact-v1','add-three-cases-v1','graph-four-cases-v1'),
                   help='显式接受所选有限演示规则，仅创建练习工作区；先用 --describe 查看规则')
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--standard',choices=('bind-0.1',),help='Explicit frozen standard; new direct canonical source, same original demo cases')
    mode.add_argument('--edit-profile',choices=('semantic-edit-v1','node-edit-v1'),default='semantic-edit-v1',
                   help='仅为显式演示工作区选择编辑模式；node-edit-v1 支持稳定节点、位置无关编辑')

def spec(template):
    if template=='hello':
        # This is an ordinary returned value, not a request to an external console.
        source={'schema':1,'entry':'main','defs':{'main':{'params':{},'returns':'text',
                    'body':[{'op':'end','value':{'op':'const','value':'hello bind'}}]}}}
        return source,'hello-exact-v1','main() 返回文本 hello bind，不访问外部控制台。',[
            {'id':'hello-exact','entry':'main','args':{},'expected':'hello bind'}]
    if template=='graph':
        params={'a':'i64','b':'i64'}
        def call():return {'op':'call','target':'add','args':[{'port':'a','value':{'op':'ref','id':'a'}},{'port':'b','value':{'op':'ref','id':'b'}}]}
        source={'schema':1,'entry':'main','defs':{
           'add':{'params':params,'returns':'i64','body':[{'op':'end','value':{'op':'prim','name':'add','args':[{'op':'ref','id':'a'},{'op':'ref','id':'b'}]}}]},
           'main':{'params':params,'returns':'i64','body':[{'op':'bind','target':'scratch','value':call()},{'op':'activate','mode':'once','cond':{'op':'const','value':True},'body':[{'op':'bind','target':'demonstration','value':call()}],'else':[]},{'op':'end','value':call()}]}}}
        return source,'graph-four-cases-v1','图形入门：同一个 add 被调用三次；两条练习语句供真实复制和移动，最后一次调用返回相加结果。',[
          {'id':'positive','entry':'main','args':{'a':2,'b':3},'expected':5},
          {'id':'negative','entry':'main','args':{'a':-2,'b':5},'expected':3},
          {'id':'zero','entry':'main','args':{'a':0,'b':0},'expected':0},
          {'id':'mixed','entry':'main','args':{'a':5,'b':-8},'expected':-3}]
    params={'a':'i64','b':'i64'}
    source={'schema':1,'entry':'main','defs':{
        'add':{'params':params,'returns':'i64','body':[{'op':'end','value':{'op':'prim','name':'add',
                'args':[{'op':'ref','id':'a'},{'op':'ref','id':'b'}]}}]},
        'main':{'params':params,'returns':'i64','body':[{'op':'end','value':{'op':'call','target':'add',
                'args':[{'port':'a','value':{'op':'ref','id':'a'}},{'port':'b','value':{'op':'ref','id':'b'}}]}}]}}} 
    # Independently written illustrative inputs/expectations: not read back
    # from implementation results and not proof of all integers or intent.
    return source,'add-three-cases-v1','main(a,b) 连接同一 add(a,b) 定义；返回两个 i64 的和。',[
        {'id':'ordinary-positive','entry':'main','args':{'a':2,'b':3},'expected':5},
        {'id':'negative-plus-positive','entry':'main','args':{'a':-2,'b':5},'expected':3},
        {'id':'zero','entry':'main','args':{'a':0,'b':0},'expected':0}]

def jsonarg(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':'))

def arg_line(case):
    return ' --args '+shlex.quote(jsonarg(case['args'])) if case['args'] else ''

def description(template,rule,explain,cases):
    return {'ok':True,'template':template,'explanation_zh':explain,'demo_policy':rule,'demo_cases':cases,
            'scope_zh':'固定的入门练习样例，仅供用户明确选择。不是全部输入的数学验证，不代表用户真实业务批准。'}

def readme(template,rule,explain,cases,workspace):
    loc='--workspace workspace.json' if workspace else '--source main.bind.json'
    arg=arg_line(cases[0]);expected=jsonarg(cases[0]['expected'])
    body=[
      '# Bind 入门：'+('Hello' if template=='hello' else '两个数相加'),
      '',explain,'',
      '## 第一步：运行', '',
      '在项目目录打开终端。下面用 bind 表示已经安装的命令；若提示找不到 bind，请使用发行包中',
      'bind 可执行文件的实际完整路径（创建时终端会同时给出可复制的完整命令）。',
      '不需要手写程序对象或计算哈希。', '',
      '~~~sh','bind check '+loc,'bind run '+loc+arg,'~~~','',
      '输出是检查/运行的 JSON 回执；展开 core.value，看见 '+expected+' 就成功了。',
      'JSON 是当前工具输出和参数容器，不是需要学习的另一门编程语言。']
    if template=='hello':
        body+=['这是程序返回文字，不是自动调用系统控制台打印。当前模板不申请任何外部权限。']
    else:
        body+=['','## 第二步：换一组输入','',
               '~~~sh',"bind run "+loc+" --args '{\"a\":-2,\"b\":5}'",'~~~','',
               '查看 core.value，应为 3。a、b 是已定义的稳定输入端口。main 连接 add 的这两个端口；add 的实现只定义一次。',
               '数字是 i64 有符号整数；溢出是错误，不会自动猜测业务逻辑。']
    body+=['','## 图形操作（Bind Studio）','',
           'studio.py 位于同一安装目录，使用它的实际完整路径：','',
           '~~~sh','python3 /实际安装目录/studio.py '+loc+(' --allow-commit' if workspace else ''),'~~~','',
           '终端会显示本机 127.0.0.1 地址，在自己的浏览器打开。关闭终端即可停止。若需要在网页执行程序，显式添加 --allow-run（仅有界本地运行，不授权外部能力）。']
    if workspace:
        body+=['','## 这是真正的练习工作区','',
               'workspace.json 是工作区定位配置，project.sqlite 是唯一可写程序权威。demo-policy.json 是独立的练习目标；',
               '初始化种子源已经使用完毕，没有另外留一份可编辑 main.bind.json。以后都使用 --workspace。',
               '你显式选择了 '+rule+'。以下是完整规则：','']
        body+=['- '+jsonarg(c['args'])+' → '+jsonarg(c['expected']) for c in cases]
        body+=['','它们是有限练习用例，不是任意输入证明，也不代表真实业务批准。独立规则不能随候选实现一起自动改掉。',
               'Studio 查看/展开同一个定义，修改后先预览（不更新程序），检查影响，再由你明确提交。',
               '提交仍由原有工作区门禁验证独立用例及类型/引用；错误或过时版本拒绝，保留旧版本。',
               '只有你主动加 --allow-commit 才开放提交；不需要时省略该参数。']
    else:
        body+=['','## 关于编辑','',
               'main.bind.json 是唯一普通源对象。当前模式可检查、运行、查看图形；Studio 对普通文件是只读，不存在已批准的可写工作区。',
               '不要把只读预览当成写入。若想学习真实小提交，请新建一个独立演示项目：','',
               '~~~sh',f'bind new-project --template {template} --describe',
               f'bind new-project --template {template} --directory ../{template}-practice --demo-policy {rule}','~~~','',
               '先阅读 --describe 给出的所有示例目标；明确接受它们才使用 --demo-policy。练习策略并不是你的实际业务要求。',
               '对自己的正式项目，应先明确独立业务规则，再用真实 bind init 指定该策略创建权威工作区，不能套用演示规则冒充批准。']
    body+=['','## 文件与权限','',
           '不需要网站账号、联网、额外库或新增主机授权。当前示例使用真实稳定 Bind core；检查通过并不证明所有输入正确。',
           '详细语义及平台限制见对应发行版说明。','']
    return '\n'.join(body)

def invoke(a,*,cli,core,core_sha,canon,need,publish_files):
    need(a.template!='graph','E_SCOPE','graph图形练习必须明确 --standard bind-0.1')
    source,rule,explain,cases=spec(a.template)
    info=description(a.template,rule,explain,cases)
    node=a.edit_profile=='node-edit-v1'
    if node:info['edit_profile']='node-edit-v1';info['node_identity_scope_zh']='稳定节点仅在显式新工作区中生成，不迁移旧程序。'
    if a.describe:
        need(a.directory is None and a.demo_policy is None,'E_INPUT','--describe 不创建项目；不要同时传目录或接受演示规则')
        return {**info,'files_created':False,'approval_granted':False},0
    need(a.directory is not None,'E_INPUT','指定 --directory 新目录，或用 --describe 查看')
    need(not node or a.demo_policy is not None,'E_POLICY','稳定节点模式需要你明确选择练习规则 --demo-policy；先 --describe')
    dest=a.directory.absolute()
    need(dest.parent.is_dir() and not os.path.lexists(dest),'E_OUTPUT','新项目目录必须不存在，且父目录已存在')
    need(a.demo_policy is None or a.demo_policy==rule,'E_POLICY','演示规则与模板不一致；先用 --describe 查看')
    need(hashlib.sha256(Path(core).read_bytes()).hexdigest()==core_sha,'E_ENGINE','稳定入门核心与发行版 pin 不同')
    coreflags=['--core',str(core),'--core-sha256',core_sha]
    def call(*args):
        cmd=[sys.executable,str(cli),*map(str,args)]
        try:p=subprocess.run(cmd,capture_output=True,timeout=120)
        except subprocess.TimeoutExpired:need(False,'E_TIMEOUT','真实入门命令超时')
        try:r=json.loads(p.stdout)
        except (ValueError,UnicodeError):need(False,'E_ENGINE','入门实际命令未返回 JSON')
        need(isinstance(r,dict) and r.get('ok') is True and p.returncode==0,
             r.get('code','E_ENGINE') if isinstance(r,dict) else 'E_ENGINE',
             '真实检查/运行/初始化失败: '+str(r.get('error',r.get('code'))) if isinstance(r,dict) else '无有效回执')
        return r
    with tempfile.TemporaryDirectory(prefix='bind-starter-') as t:
        seed=Path(t)/'seed.bind.json';seed.write_bytes(canon(source)+b'\n')
        c=call('check','--source',seed,*coreflags)
        pin=c['program'];checked=c['core']['checked_ir_sha256']
        need(c['engine']['sha256']==core_sha and c['core']['independent_transport_verified'] is True and
             pin['source_sha256']==hashlib.sha256(canon(source)).hexdigest(),'E_PIN','实际模板检查身份不符')
        actual=[]
        for case in cases:
            r=call('run','--source',seed,'--args',jsonarg(case['args']),*coreflags)
            need(r['program']==pin and r['core']['checked_ir_sha256']==checked and
                 canon(r['core']['value'])==canon(case['expected']),'E_VALIDATOR','模板实际结果不同于独立示例')
            actual.append({'case_id':case['id'],'expected':case['expected'],'actual':r['core']['value'],'steps':r['core']['steps']})
        # Only after real execution of static starter examples succeeds create
        # the new operator-selected directory. mkdir itself never overwrites.
        dest.mkdir()
        workspace=bool(a.demo_policy)
        guide=readme(a.template,rule,explain,cases,workspace)
        if node:
            # The old Studio UI is not asserted to edit the new node profile.
            # Keep its default README byte-identical for old templates/modes.
            guide=guide.replace(' --allow-commit','').replace('Studio 查看/展开同一个定义，修改后先预览（不更新程序），检查影响，再由你明确提交。','当前稳定节点工作区使用下面的命令查询/编辑；不要把旧图形编辑器的布局位置当成节点身份。').replace('只有你主动加 才开放提交；不需要时省略该参数。','图形支持以实际发行版为准；本练习不声明图形界面支持节点编辑。')
            guide+="""
## 稳定节点（NodeID）

初始化时已经生成 program-pin.json，无须手工计算哈希。它是版本收据，不是第二份程序。

~~~sh
bind query --workspace workspace.json --pin program-pin.json --request '{"relation":"node-list","definition_id":"main","max_bytes":4096}'
~~~

查询返回每个稳定节点的 NodeID 和当前内容摘要，数组下标只供显示。每次提交后，用返回的新 program 对象保存下一份版本收据；旧收据只可显式历史读取。旧节点 ID 不因前面插入语句而变化。较大的列表使用同一个精确 pin 和 next_cursor 分页。

还提供 demo-node-edit.json 演示草案：在第一条语句前插入无副作用的便签变量。运行下面的命令只预览、不更新程序。

~~~sh
bind preview --workspace workspace.json --pin program-pin.json --request-file demo-node-edit.json
~~~

若希望学习提交，查看返回的 preview.preview_token 后明确执行下面命令（先把 TOKEN 换成实际值）；提交仍会重新运行原检查及独立演示用例。

~~~sh
bind commit --workspace workspace.json --pin program-pin.json --request-file demo-node-edit.json --preview-token TOKEN
~~~所有演示草案绑定初始版本，提交一次以后不要重复使用旧草案。
"""
            if a.template=='add':
                guide+='\n也可以从相同初始版本选择另一条演示：add(a,b) 新增 a1，用已求值的 a+b 自动派生该参数，不重复求值。下面只是生成签名草案，不提交。创建时已保存一份完整、只读草案回执与绑定文件，可复制返回的 signature_preview_demo 命令直接检查，不需要自己写 JSON 或哈希。\n\n~~~sh\nbind signature draft --workspace workspace.json --pin program-pin.json --request-file demo-signature.json\n~~~\n'
        guide=guide.encode()
        if not workspace:
            publish_files([(dest/'main.bind.json',seed.read_bytes()),(dest/'README.md',guide)])
            program=pin;gate=None;path=dest/'main.bind.json'
        else:
            # Host operator explicitly chose the named example policy above.
            # The source is a temporary seed, not a second persistent authority.
            policy={'schema':'bind-approved-flat-workspace-v1','revision':1,'ordinary_rule_pins':None,
                   'cases':cases,'provenance':'explicit operator selection of built-in limited training example '+rule+
                   '; not customer requirements or approval of real business intent'}
            d=canon(policy)+b'\n';policy_path=dest/'demo-policy.json'
            publish_files([(policy_path,d),(dest/'README.md',guide)])
            init=call('init','--source',seed,'--workspace',dest/'workspace.json','--database',dest/'project.sqlite',
                      '--policy',policy_path,'--approved-spec-sha256',hashlib.sha256(canon(policy)).hexdigest(),
                      '--edit-profile',a.edit_profile,*coreflags)
            program=init['program'];gate=init['gate'];path=dest/'workspace.json'
            need(program['source_sha256']==pin['source_sha256'] and gate['status']=='tested' and
                 gate['spec_sha']==hashlib.sha256(canon(policy)).hexdigest() and len(gate['cases'])==len(cases),
                 'E_PIN','真实练习工作区初始化身份不符')
            if node:
                saved=dest/'program-pin.json';publish_files([(saved,canon(program)+b'\n')])
                # Derive the teaching requests from the actual verified node
                # query, not a guessed array offset or hard-coded node hash.
                def node_query(req):
                    return call('query','--workspace',path,'--pin',saved,'--request',jsonarg(req))
                ls=node_query({'relation':'node-list','definition_id':'main','max_bytes':4096})
                first=next((x for x in ls['nodes']if x['kind']=='stmt'and x['path']==['body',0]),None)
                need(first is not None,'E_PIN','入门节点定位失败')
                row=node_query({'relation':'node','node_id':first['node_id'],'max_bytes':4096})['node']
                draft={'op':'insert_before','node_id':row['node_id'],'old_node_sha':row['node_sha'],'block_id':row['block_id'],'value':{'op':'bind','target':'demo_note','value':{'op':'const','value':0}}}
                files=[(dest/'demo-node-edit.json',canon(draft)+b'\n')]
                if a.template=='add':
                    ls=node_query({'relation':'node-list','definition_id':'add','max_bytes':4096})
                    expr=next((x for x in ls['nodes']if x['kind']=='expr'and x['path']==['body',0,'value']),None)
                    need(expr is not None,'E_PIN','入门签名节点定位失败')
                    signature={'definition_id':'add','expected_definition_sha':hashlib.sha256(canon(source['defs']['add'])).hexdigest(),'port_id':'a1','type':'i64','display_order':['a','a1','b'],'body_edit':{'node_id':expr['node_id'],'old_node_sha':expr['node_sha'],'value':{'op':'ref','id':'a1'}},'derivation':{'op':'prim','name':'add','args':[{'op':'ref','id':'a'},{'op':'ref','id':'b'}]}}
                    files.append((dest/'demo-signature.json',canon(signature)+b'\n'))
                publish_files(files)
                if a.template=='add':
                    sig=call('signature','draft','--workspace',path,'--pin',saved,'--request-file',dest/'demo-signature.json')
                    need(sig['program']==program and sig['draft']['status']=='derived_ready_unchecked','E_PIN','入门签名草案身份不符')
                    draft_sha=sig['draft_sha256']
                    publish_files([(dest/'demo-signature-draft.json',canon(sig)+b'\n'),(dest/'demo-signature-bindings.json',canon({'schema':'bind.node-signature-bindings-v1','draft_sha256':draft_sha,'bindings':[]})+b'\n')])
    loc='--workspace' if workspace else '--source'
    escaped=shlex.quote(str(cli));p=shlex.quote(str(path))
    result={**info,'status':'initialized_demo_workspace' if workspace else 'created_ordinary_source',
            'directory':str(dest),'program':program,'actual_template_cases':actual,
            'checked_ir_sha256':checked,'demo_policy_explicitly_selected':workspace,'user_real_business_approval':False,
            'initial_gate':({'status':gate['status'],'spec_sha':gate['spec_sha'],'case_count':len(gate['cases']),
                             'passed_case_ids':[c['id'] for c in gate['cases']]} if gate else None),'commands':{'check':escaped+' check '+loc+' '+p,
              'run':escaped+' run '+loc+' '+p+arg_line(cases[0]),
              'studio':shlex.quote(sys.executable)+' '+shlex.quote(str(Path(cli).parent/'studio.py'))+' '+loc+' '+p+(' --allow-commit' if workspace and not node else '')},
            'readme':str(dest/'README.md')}
    if node:
        pin_path=dest/'program-pin.json';result['program_pin_file']=str(pin_path)
        common=' --workspace '+p+' --pin '+shlex.quote(str(pin_path))
        result['commands']['node_list']=escaped+' query'+common+' --request '+shlex.quote(jsonarg({'relation':'node-list','definition_id':'main','max_bytes':4096}))
        result['commands']['preview_demo']=escaped+' preview'+common+' --request-file '+shlex.quote(str(dest/'demo-node-edit.json'))
        if a.template=='add':
            result['commands']['signature_draft_demo']=escaped+' signature draft'+common+' --request-file '+shlex.quote(str(dest/'demo-signature.json'))
            result['commands']['signature_preview_demo']=escaped+' signature preview'+common+' --draft '+shlex.quote(str(dest/'demo-signature-draft.json'))+' --expect-draft-sha256 '+draft_sha+' --bindings '+shlex.quote(str(dest/'demo-signature-bindings.json'))
    return result,0
