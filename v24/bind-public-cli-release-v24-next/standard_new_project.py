"""Newcomer construction of the same direct Bind 0.1 canonical authority.
Reuses the actual original hello/add human-authored examples, no new op or
artificial type change. Explicit practice policy only; never production approval.
"""
from pathlib import Path
import hashlib,json,os,subprocess,tempfile,sys
from standard_entry import STANDARD,NORMATIVE_SHA256,CALLABLE

def invoke(args,*,cli,canon,need,publish_files,get_flat_project):
    from project_onboarding import spec
    src,rule,explain,oldcases=spec(args.template)
    wire={'schema':'bind-standard-bundle-v0.1','entry':{'package':'Starter','version':'1','def':src['entry']},
          'packages':[{'id':'Starter','version':'1','exports':[src['entry']],'defs':src['defs']}],'types':{},'role_scope':[]}
    source_cases=[{**r,'entry':'Starter@1::'+r['entry']}for r in oldcases]
    info={'ok':True,'standard':STANDARD,'normative_sha256':NORMATIVE_SHA256,'template':args.template,'description':explain,
          'practice_policy':rule,'independent_demo_cases':source_cases,'not_production_approval':True,
          'canonical_source_encoding':'direct-static-v1','invoke_encoding':'direct-declared-callable-v1','scope':'same original hello/add language semantics; no artificial typed primitive'}
    if args.describe:
        need(args.directory is None and args.demo_policy is None,'E_INPUT','--describe不创建目录或接受策略')
        return {**info,'files_created':False,'approval_granted':False},0
    need(args.directory is not None,'E_INPUT','先 --describe，或给不存在的新 --directory')
    need(args.demo_policy is None or args.demo_policy==rule,'E_POLICY','仅明确接受此模板的独立演示策略；先阅读 --describe')
    dest=args.directory.absolute();need(dest.parent.is_dir()and not os.path.lexists(dest),'E_OUTPUT','需要不存在的新目录')
    # Use exact implementation loaders; only ephemeral construction registry.
    # The resulting source owns the new PortIDs once. No persisted compat graph.
    get_flat_project(CALLABLE)
    from standard_large_project import views,bn,tp
    from standard_direct_callable import direct_from_wire,wire_from_direct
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
    publish_files([(sourcefile,canon(source)+b'\n'),(policyfile,canon(policy)+b'\n'),(argsfile,canon(source_cases[0]['args'])+b'\n'),(dest/'README.zh-CN.md',('\n'.join(guide)+'\n').encode())])
    out={**info,'directory':str(dest),'files_created':True,'approval_granted':False,'source_file':str(sourcefile),'policy_sha256':ph,'preflight':checked}
    if args.demo_policy:
        # The explicit user choice authorizes only the displayed example policy.
        # The unchanged real standard init validates the policy and all cases.
        accepted=call('init','--standard',STANDARD,'--source',sourcefile,'--workspace',workspace,'--database',db,'--policy',policyfile,'--approved-spec-sha256',ph)
        publish_files([(pinfile,canon(accepted['program'])+b'\n')])
        actual=call('run','--workspace',workspace,'--pin',pinfile,'--args-file',argsfile)
        need(actual['core']['value']==source_cases[0]['expected'],'E_VALIDATOR','实际新手例程值与独立演示预期不同')
        out.update(approval_granted=True,approval_scope='only explicitly selected independent demo policy',program=accepted['program'],workspace=str(workspace),
                   pin_file=str(pinfile),gate_case_count=len(accepted['gate']['cases']),example_run=actual)
    else:out['next']='Explicit independent policy and accepted workspace required for execution; preflight is not business approval.'
    return out,0
