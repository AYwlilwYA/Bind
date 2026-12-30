"""Ordinary detached receiving practice: original library prepare + exact CSV comparison."""
from pathlib import Path
import errno,hashlib,json,os,shutil,stat,tempfile
ROOT_MEMBER='bind-v106-receiving-app/'
MEMBERS=('receiving.json','receiving.lock.json','examples/example.args.json','examples/example-input.csv','examples/example-report.csv','prepare_args.py','extract_csv.py')
def digest(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_bytes())
def reviewed(root,entry):
 # The original selected package manifest is authoritative; read it once and
 # verify exact ordinary shipped source/fixture bytes, modes and local paths.
 formal=read(Path(entry).parent/'PACK-MANIFEST.json')['files'];out={}
 for name in MEMBERS:
  rel=ROOT_MEMBER+name;p=root/rel;r=formal[rel]
  if not p.is_file() or p.resolve()!=p or not p.is_relative_to(root) or p.stat().st_size!=r['bytes'] or oct(stat.S_IMODE(p.stat().st_mode))!=r['mode'] or digest(p)!=r['sha256']:raise ValueError('exact installed receiving sample differs: '+rel)
  out[name]=p
 lock=read(out['receiving.lock.json']);app=read(out['receiving.json'])
 if lock.get('schema')!='bind-library-lock-v1' or len(lock.get('packages',[]))!=6 or app.get('id')!='Example.MonthlyReceiving' or app.get('version')!='1' or 'run' not in app.get('exports',[]):raise ValueError('reviewed ordinary receiving identity differs')
 return out,lock,app
def describe(files,lock,app):
 definitions=sum(len(m.get('defs',{}))for m in app['modules'].values())
 return {'ok':True,'template':'receiving','standard':'bind-0.1','kind':'ordinary_detached_library_project','files_created':False,'approval_granted':False,'business_approval':False,'host_granted':False,'accepted_workspace':False,'editable_workspace':False,'native_compiled':False,'current_execution_performed':False,'app_coordinate':app['id']+'@'+app['version'],'entry':'run','modules':sorted(app['modules']),'app_definition_count':definitions,'expected_lock':lock['packages'],'example':{'input':'example-input.csv','args':'args.json','independent_expected_csv_bytes':files['examples/example-report.csv'].stat().st_size,'independent_expected_csv_sha256':digest(files['examples/example-report.csv'])},'scope':'Exact installed ordinary detached sample, not an accepted business project. A lock is not approval or host permission. Create in a new directory; use existing project library run.','creation_argv':['project','new','--standard','bind-0.1','--template','receiving','--directory','<NEW_DIR>'],'run_argv':['project','library','run','--directory','<NEW_DIR>'],'ordinary_accepted_next_step':'Review a separately supplied independent business policy; use original project library prepare with explicit policy and independently approved digest in a separate new directory. No automatic promotion or native/graph scope.'}
def make(a,result,q):
 root=Path(result['root']);entry=result['current_cli']
 if a.editable or a.accept_example_policy or a.demo_policy:return q.fail('E_SCOPE','Receiving is detached practice only; no accepted workspace, demo approval or implicit editable scope')
 if a.describe and a.directory is not None:return q.fail('E_INPUT','--describe is read-only; omit directory')
 if not a.describe and a.directory is None:return q.fail('E_INPUT','Choose a new directory or --describe')
 try:files,expected_lock,app=reviewed(root,entry);desc=describe(files,expected_lock,app)
 except (OSError,ValueError,KeyError,TypeError):return q.fail('E_ENGINE','Exact reviewed receiving sample unavailable; no implicit substitute')
 if a.describe:return desc,0
 dest=Path(a.directory).absolute()
 if not dest.name or dest.name in ('.','..') or dest.parent.resolve()!=dest.parent or not dest.parent.is_dir() or dest.resolve().is_relative_to(root) or os.path.lexists(dest):return q.fail('E_OUTPUT','Choose an absent new receiving directory outside the installed kit; no overwrite')
 try:
  # Original prepare publishes into an isolated same-parent directory.
  # Actual result is compared with original shipped independent expected bytes
  # before publishing to the explicit new user directory.
  with tempfile.TemporaryDirectory(prefix='.bind-receiving-',dir=dest.parent)as td:
   stage=Path(td)/'project'
   x,rc=q.delegation(entry,'project','library','prepare','--package',files['receiving.json'],'--entry','run','--directory',stage,'--args-file',files['examples/example.args.json'])
   if rc or not x.get('ok'):return x,rc or 1
   # Revalidate original reviewed source/fixtures after real preparation,
   # before comparing and publishing; the original helper wrote exact
   # project-owned source and input snapshots, never a second authority.
   again,now_lock,now_app=reviewed(root,entry)
   if now_lock!=expected_lock or now_app!=app or (stage/'app.json').read_bytes()!=again['receiving.json'].read_bytes() or (stage/'args.json').read_bytes()!=again['examples/example.args.json'].read_bytes():return q.fail('E_PIN','Prepared source or arguments differ from exact reviewed receiving bytes')
   if read(stage/'library.lock.json')!=expected_lock or not x.get('detached_only') or x.get('business_approval')is not False or x.get('grant_source')!='none_from_library_lock' or (stage/'workspace.json').exists() or (stage/'project.db').exists():return q.fail('E_PIN','Original prepared lock or detached authority differs from reviewed receiving sample')
   check=read(stage/'check.receipt.json');actual=read(stage/'detached-run.receipt.json');value=x.get('value')
   if actual['core']['value']!=value or check['core']['checked_ir_sha256']!=actual['core']['checked_ir_sha256'] or actual['core']['checked_ir_sha256']!=x['prepared_checked_ir_sha256'] or check['core']['independent_transport_verified']is not True or actual['core']['independent_transport_verified']is not True or actual['core']['effect_mask']!=0 or actual['library_input']['lock_sha256']!=x['lock_sha256']:return q.fail('E_PIN','Original independent checked run identity differs')
   if not isinstance(value,dict)or value.get('case')!='Ok' or not isinstance(value.get('value'),dict):return q.fail('E_VALIDATOR','Reviewed receiving result is not successful')
   report=bytes(value['value']['csv']);expected=files['examples/example-report.csv'].read_bytes()
   if report!=expected:return q.fail('E_VALIDATOR','Actual receiving CSV differs from independent expected sample; no directory published')
   # Retain sample human input, expected report and original caller helpers;
   # actual output bytes are written only into our own new directory.
   for src,target in [('examples/example-input.csv','example-input.csv'),('examples/example-report.csv','expected-report.csv'),('prepare_args.py','prepare_args.py'),('extract_csv.py','extract_csv.py')]:
    shutil.copyfile(files[src],stage/target)
   (stage/'report.csv').write_bytes(report)
   out={**desc,'files_created':True,'current_execution_performed':True,'directory':str(dest),'locked_coordinates':x['locked_coordinates'],'lock_sha256':x['lock_sha256'],'checked_ir_sha256':x['prepared_checked_ir_sha256'],'independent_transport_verified':True,'actual_vm_run':True,'actual_report_bytes':len(report),'actual_report_sha256':hashlib.sha256(report).hexdigest(),'independent_report_bytes_equal':True,'run_argv':['project','library','run','--directory',str(dest)]}
   (stage/'receiving-practice.receipt.json').write_text(json.dumps(out,sort_keys=True,ensure_ascii=False)+'\n',encoding='utf-8')
   (stage/'README.zh-CN.md').write_text('''# 月度收货汇总练习（Bind 0.1）\n\n这是实际已锁定并运行的普通 detached 应用，不是已接受业务工程。打开 report.csv 与 expected-report.csv 比较，当前样例完全相同。用当前已核验的 Bind 绝对路径 $BIND：\n\n    "$BIND" project library run --directory . > run.json\n    python3 extract_csv.py run.json > new-report.csv\n\n若要练习另一份自己的明确 CSV，从自己的输入生成新参数（选择不存在的输出路径）：\n\n    python3 prepare_args.py example-input.csv 2024 2 > new.args.json\n    "$BIND" project library run --directory . --args-file new.args.json > new-run.json\n\n调用者明确选取文件；程序图没有文件/网络授权。运行失败不会成为业务批准。若要建立自己的已接受业务项目，先独立确认规则，再用原 project library prepare、明确 policy 和批准摘要到另一新目录。不能把示例结果当作真实业务规则或自动取得编辑/原生权限。\n''',encoding='utf-8')
   # Reuse the exact current library helper's original NOREPLACE publisher
   # (supports source inside our private nested staging directory).
   from project_library_workflow import load as load_library_helper
   load_library_helper(root,Path(entry)).publish_dir(stage,dest)
   return out,0
 except OSError as ex:
  if ex.errno in (errno.EEXIST,errno.ENOTEMPTY):return q.fail('E_OUTPUT','Receiving directory already exists; concurrent creation not overwritten')
  if ex.errno in (errno.ENOSYS,errno.EOPNOTSUPP,errno.EINVAL):return q.fail('E_TARGET_UNSUPPORTED','Exclusive new-directory publication unavailable; no overwrite fallback')
  return q.fail('E_OUTPUT','Unable to prepare or publish new receiving practice')
 except (ValueError,KeyError,TypeError)as ex:
  if getattr(ex,'code',None)=='E_OUTPUT':return q.fail('E_OUTPUT','Exclusive new receiving directory publication refused; no overwrite')
  return q.fail('E_PIN','Exact receiving input, original result or lock differs; no directory published')
