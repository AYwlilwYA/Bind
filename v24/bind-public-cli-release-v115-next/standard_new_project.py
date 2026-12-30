"""Newcomer construction of the same direct Bind 0.1 canonical authority.
Reuses the actual original hello/add human-authored examples, no new op or
artificial type change. Explicit practice policy only; never production approval.
"""
from pathlib import Path
import hashlib,json,os,subprocess,tempfile,sys,shlex
from standard_entry import STANDARD,NORMATIVE_SHA256,CALLABLE,GRAPH_MOVE

def invoke(args,*,cli,canon,need,publish_files,get_flat_project):
    from project_onboarding import spec
    src,rule,explain,oldcases=spec(args.template)
    graph=args.template=='graph'
    wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':'Starter','version':'1','def':src['entry']},
          'packages':[{'id':'Starter','version':'1','exports':[src['entry']],'defs':src['defs']}],'types':{},'role_scope':[]}
    source_cases=[{**r,'entry':'Starter@1::'+r['entry']}for r in oldcases]
    info={'ok':True,'standard':STANDARD,'normative_sha256':NORMATIVE_SHA256,'template':args.template,'description':explain,
          'practice_policy':rule,'independent_demo_cases':source_cases,'not_production_approval':True,
          'canonical_source_encoding':'direct-static-v1','invoke_encoding':'named-callable-compat-v1' if graph else 'direct-declared-callable-v1','scope':'original ordinary graph semantics and existing exact graph relocation authority' if graph else 'same original hello/add language semantics; no artificial typed primitive'}
    if graph:info.update(graph_practice_profile='existing graph-move editor',practice_operations=['shared signature','copy graph','move graph','display port order','static preview'],studio_publication='default static preview; explicit host graph commit, second human confirmation, original Gate/CAS')
    if args.describe:
        need(args.directory is None and args.demo_policy is None,'E_INPUT','--describe不创建目录或接受策略')
        return {**info,'files_created':False,'approval_granted':False},0
    need(args.directory is not None,'E_INPUT','先 --describe，或给不存在的新 --directory')
    need(args.demo_policy is None or args.demo_policy==rule,'E_POLICY','仅明确接受此模板的独立演示策略；先阅读 --describe')
    dest=args.directory.absolute();need(dest.parent.is_dir()and not os.path.lexists(dest),'E_OUTPUT','需要不存在的新目录')
    # Use exact implementation loaders; only ephemeral construction registry.
    # The resulting source owns the new PortIDs once. No persisted compat graph.
    get_flat_project(GRAPH_MOVE if graph else CALLABLE)
    from standard_large_project import views,bn,tp
    if graph:from standard_direct_large import direct_from_wire,wire_from_direct
    else:from standard_direct_callable import direct_from_wire,wire_from_direct
    _,defs=views(wire);pr=tp.initial(bn.port_view(defs));source=direct_from_wire(wire,pr)
    back,backpr,_=wire_from_direct(source)
    need(canon(back)==canon(wire)and canon(backpr)==canon(pr),'E_DIFF','实际新项目直连PortID逆变换不等价')
    policy={'schema':'bind-approved-flat-workspace-v1','revision':1,'ordinary_rule_pins':None,
            'provenance':'Original independently authored beginner practice cases. Only explicitly selected demo acceptance, not production approval.',
            'cases':source_cases}
    ph=hashlib.sha256(canon(policy)).hexdigest()
    def call(*a):
        try:r=subprocess.run([str(cli),*map(str,a)],capture_output=True,timeout=120)
        except subprocess.TimeoutExpired:need(False,'E_TIMEOUT','真实标准入门操作超时')
        try:x=json.loads(r.stdout)
        except (ValueError,UnicodeError):need(False,'E_ENGINE','真实标准入门CLI无有效JSON')
        need(r.returncode==0 and x.get('ok'),x.get('code','E_ADMISSION'),x.get('error','真实标准入门操作拒绝'))
        return x
    # Verify exact real source in temporary directory before creating user path.
    with tempfile.TemporaryDirectory(prefix='bind-standard-starter-check-')as d:
        p=Path(d)/'app.bind.json';p.write_bytes(canon(source));checked=call('check','--standard',STANDARD,'--source',p)
    dest.mkdir()
    sourcefile=dest/'app.bind.json';policyfile=dest/'demo-policy.json';argsfile=dest/'input.json';workspace=dest/'workspace.json';db=dest/'program.sqlite';pinfile=dest/'pin.json'
    guide=[
        '# Bind 0.1 新项目',explain,'','这是同一真实 canonical direct PortID 源，不是两份源码。','',
        '演示策略仅限此处独立示例，完整业务须自己独立定义。','',
        '```sh','bind check --standard bind-0.1 --source app.bind.json',
        *(['# 本次已明确接受演示规则，workspace.json 和 pin.json 已创建；无需再次 init。'] if args.demo_policy else [
          'bind init --standard bind-0.1 --source app.bind.json --workspace workspace.json --database program.sqlite --policy demo-policy.json --approved-spec-sha256 '+ph,
          '# 复制 init 返回 JSON 的 program 对象保存为 pin.json（须先明确接受示例规则；正式业务使用自己的规则）']),
        'bind project standard --workspace workspace.json --pin pin.json',
        'bind run --workspace workspace.json --pin pin.json --args-file input.json',
        'bind compile --workspace workspace.json --pin pin.json --output app.elf',
        './app.elf --args-file input.json','```','',
        '标准是冻结的，当前实现范围以 project standard 输出为准。直接静态端口和已声明的 callable 接口端口身份已实现。任意可达动态调用仍有明确执行边界；此纯值示例不新增动态语义。'
    ]
    if graph:
        guide=[
          '# Bind 0.1 图形入门练习',explain,'',
          '本项目没有新增语言规则。使用同一个冻结标准现有 graph-move 编辑能力；默认图形工作台只预览；可选本机明确授权当前练习小提交，不授予运行或批准。四条演示规则需要你明确接受，它们不代表正式业务批准。','',
          '终端在本项目目录。若 bind 命令未安装，把 B 设为发行包实际 bind 路径（双引号不得省略）。','',
          '~~~sh','B='+shlex.quote(str(Path(cli).resolve())),
          *(['# 已接受四条独立演示规则。']if args.demo_policy else ['# 先查看并明确接受演示规则才建立工作区：',
          '"$B" init --standard bind-0.1 --graph-move-editor --source app.bind.json --workspace workspace.json --database program.sqlite --policy demo-policy.json --approved-spec-sha256 '+ph,
          '# 将 init 的 program 对象保存在 pin.json；或改用 new-project --demo-policy graph-four-cases-v1 自动生成。']),
          'python3 "$(dirname "$B")/studio.py" --workspace workspace.json','~~~','',
          '终端给出 127.0.0.1 地址，打开自己的浏览器。Ctrl+C 停止工作台。默认仅预览。需要真实小提交时 Ctrl+C 停止旧工作台，在启动命令后加 --allow-graph-commit。静态检查通过后，点击“复核这份候选”，再点击“确认小提交并运行原业务门禁”，原规则全部通过才更新。不得擅改原独立规则；不要加 --allow-run 或 --allow-commit。','',
          '## 1. 展开共享定义与调用',
          '选择 Starter@1::add，点击展开，看到 a、b 和返回相加结果。点击“查看真实调用处”，三处共享同一 add。进入任意实际调用所在函数仍是原定义，不复制函数。','',
          '## 2. 练习 add(a, middle, b)',
          '在增加共享输入端口区域输入 middle，类型 i64，展示位置1。读取每个真实调用缺槽，三处都明确填0；不填时预览拒绝。点击预览所有显式绑定。此练习不使用新参数来改变原结果，旧a/b真实求值顺序保持。未提交，刷新后仍是原签名。','',
          '## 3. 复制与移动',
          '展开 Starter@1::main，在稳定节点列表选根 block（路径 body）。从复制源区域选 scratch 的 bind 语句，按 Ctrl+C，选同块真实空隙，Ctrl+V，给明确外部 a/b 选择目标同一 a/b PortID，再按实际检查预览。图复制新增独立局部身份。','',
          '再选里面有 demonstration 声明的内部语句块（初始路径 body/1/body，接受复制后路径可能移动；以真实积木为准），在移动区起始和结束均选唯一 bind，标记移动来源。展开根 body block，选最后 end 前的空隙，读取真实移动计划并检查；这次不复制，原稳定身份保持。','',
          '## 4. 只调整显示顺序',
          '展开 add 或 main，在参数显示顺序区域将 b 向上，再预览完整显示排列。原编译器核实机器wire、IR、原调用求值顺序保持；尚未提交。','',
          '## 5. 从原接受版本运行并编译',
          '另开终端进入项目目录，仍用前面的 B 路径。默认 pin.json 固定初始接受版本；若已明确接受小提交，先取得最新已接受版本另存 current-pin.json，再编译。未接受候选不能冒充当前版本。',
          '~~~sh','"$B" check --workspace workspace.json > current-check.json',
          'python3 -c \'import json; print(json.dumps(json.load(open("current-check.json"))["program"]))\' > current-pin.json',
          '"$B" run --workspace workspace.json --pin current-pin.json --args-file input.json',
          '"$B" compile-large-workspace --workspace workspace.json --pin current-pin.json --output app.elf --manifest app.manifest.json',
          './app.elf --args-file input.json','~~~','run 的 core.value 与独立 app.elf 的 value 都应为 5；实际编译要求受支持 Linux x86-64 工具链。若只看到候选静态通过，不代表旧业务案例已重新运行。','',
          '四个原演示规则：',*[f"- {x['args']} → {x['expected']}"for x in source_cases],
          '项目唯一可写程序权威是 program.sqlite；app.bind.json 是初始种子，不再是被编辑工作区。历史 pin 不能用新内容冒充。']
    publish_files([(sourcefile,canon(source)+b'\n'),(policyfile,canon(policy)+b'\n'),(argsfile,canon(source_cases[0]['args'])+b'\n'),(dest/'README.zh-CN.md',('\n'.join(guide)+'\n').encode())])
    out={**info,'directory':str(dest),'files_created':True,'approval_granted':False,'source_file':str(sourcefile),'policy_sha256':ph,'preflight':checked}
    if args.demo_policy:
        # The explicit user choice authorizes only the displayed example policy.
        # The unchanged real standard init validates the policy and all cases.
        accepted=call('init','--standard',STANDARD,*(['--graph-move-editor']if graph else []),'--source',sourcefile,'--workspace',workspace,'--database',db,'--policy',policyfile,'--approved-spec-sha256',ph)
        publish_files([(pinfile,canon(accepted['program'])+b'\n')])
        actual=call('run','--workspace',workspace,'--pin',pinfile,'--args-file',argsfile)
        need(actual['core']['value']==source_cases[0]['expected'],'E_VALIDATOR','实际新手例程值与独立演示预期不同')
        out.update(approval_granted=True,approval_scope='only explicitly selected independent demo policy',program=accepted['program'],workspace=str(workspace),
                   pin_file=str(pinfile),gate_case_count=len(accepted['gate']['cases']),example_run=actual)
    else:out['next']='Explicit independent policy and accepted workspace required for execution; preflight is not business approval.'
    return out,0
