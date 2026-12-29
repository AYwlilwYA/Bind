"""Generate read-only catalog from exact installed V61 PACK-MANIFEST and ordinary package objects."""
import argparse,collections,hashlib,json,re,subprocess
from pathlib import Path
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def read(path):return json.loads(path.read_bytes())
def walk(x):
 if isinstance(x,dict):
  yield x
  for z in x.values():yield from walk(z)
 elif isinstance(x,list):
  for z in x:yield from walk(z)
# Human notes are deliberately not inferred from version ordering.
# Category/usage are descriptions; source/hash/export/dependency fields are measured.
NOTES={
'Bind.Std':('基础','基础文本、列表、记录、Map、Option/Result、JSON、CSV、Base64等；部分旧API使用Any，含虚拟时间和内部状态部件。','mixed','新项目优先明确选@9；@1～8历史兼容，不可自动换版本。'),
'Bind.Math':('数学','f32/f64位表示的有限性、求和、统计及@2平方根。','pure','使用@2的实际安装锁，输入浮点位表示，不是任意实数精确运算。'),
'Bind.MathProbe':('开发工具','数学库历史对照探针。','tool','历史验证示例，不作为常规业务库。'),
'Bind.Date':('日期时间','日期增减、月末策略、ISO周、营业日（假期由调用者给定）。','pure','日期无时区，不自动推断法定节假日。'),
'Bind.Time.UTC':('日期时间','UTC民用日期时间和Unix秒转换、解析、格式化。','pure','Gregorian 1..9999年，秒级，无时区数据库及闰秒。'),
'Bind.Time.Offset':('日期时间','固定偏移纳秒时间戳、时长、比较、差值与格式化。','pure','固定偏移，不是地理时区或DST。'),
'Bind.Decimal.Fixed':('数学','定点十进制数、按明确小数位的运算及格式化。','pure','不是通用任意精度十进制或全部浮点替代。'),
'Bind.FloatBits':('数学','浮点bit表示的分类、文本等明确辅助转换。','pure','@1与@2精确不同；范围见对应组件说明。'),
'Bind.Args':('应用数据','解析明确给出的命令行参数列表。','pure','不自行读取系统命令行。'),
'Bind.Binary':('编码与校验','固定宽度大小端读写、十六进制、帧、Adler32。','pure','二进制字节列表；非密码学校验。'),
'Bind.Varint':('编码与校验','规范无符号变长整数、带符号编码和有界帧。','pure','u64采用明确高低limb表示；拒非规范格式。'),
'Bind.Checksum':('编码与校验','纯CRC32、CRC32C、分块更新、比较和校验。','pure','非密码学认证，无宿主，单块8192字节。'),
'Bind.UTF8':('文本','有界UTF-8处理和跨分块状态。','pure','不等于完整Unicode语言学操作。'),
'Bind.Percent':('文本','百分号编码与解码。','pure','原始字节与解码文本按实际API区分。'),
'Bind.Regex':('文本','有限ASCII正则搜索和完整匹配，简单数量词/类/锚点。','pure','不支持通用Unicode、捕获、替换或完整正则。'),
'Bind.Text.Template':('文本','有界模板处理/明确占位数据。','pure','不执行任意脚本；精确API见组件。'),
'Bind.Query':('应用数据','有界查询参数处理。','pure','不是远程查询或数据库执行。'),
'Bind.Route.Target':('应用数据','解析/编码有限路由目标、路径和查询边界。','pure','不访问网络。'),
'Bind.Url':('应用数据','有界HTTP(S) URL解析、格式化、origin。','pure','不支持IPv6/IRI等全部URI，也不访问网络。'),
'Bind.HttpMessage':('应用数据','有限HTTP/1.1请求响应消息、头、二进制正文。','pure','无socket/TLS/Chunked/完整HTTP语义，拒歧义长度。'),
'Bind.Path.Portable':('应用数据','便携路径处理、明确逻辑根下路径规划。','pure','不自动读取磁盘或判断真实符号链接。'),
'Bind.JSON.Schema':('应用数据','JSON解析和类型/字段/路径辅助，支持派生类型化解码。','pure','配对JSON codec由已发布的独立派生工具生成，不是通用自动推断。'),
'Bind.Config':('应用数据','配置层合并和明确类型化投影。','pure','不读取文件，不猜默认；使用明确策略。'),
'Bind.Config.Input':('文件与IO','通过既有授权输入游标读取/解析配置。','host','调用需明确本地输入授权；锁不授权限。'),
'Bind.Stream.Lines':('文本','分块行流状态，@2/@3有更明确批次、范围能力。','pure','纯传入字节/状态，不自行读取文件；版本不可互换。'),
'Bind.List.Chunker':('集合','类型保留的增量分块、已完整块及未完成尾部。','pure','普通泛型组件，调用者提供状态/容量。'),
'Bind.Sequence':('集合','类型保留的序列/列表批量对齐与编辑：严格/补齐zip、unzip、索引gather、splice、库存多点patch、mask分组和滑窗。','pure','显式索引与范围，拒错位和重复patch；不保证物理结构共享。'),
'Bind.Table':('集合','泛型分组、左连接、排序，以及有溢出检查的i64汇总。','pure','不是SQL执行器；独立结果/输入范围。'),
'Bind.Merge':('集合','明确策略的普通值合并。','pure','不是Git自动解决所有业务冲突。'),
'Bind.Log':('应用数据','结构化日志记录与格式，@1、@2各自精确。','pure','纯值，不自己写文件。'),
'Bind.Log.Output':('文件与IO','将已有日志帧输出到明确授权的输出游标。','host','本地输出授权和新目的地独立于锁。'),
'Bind.IO':('文件与IO','显式输入/输出及@2有界文件、时间/熵等能力。','host','需要合适的既有运行时/显式宿主授权，不等于任意路径权限。'),
'Bind.IO.InputCursor':('文件与IO','有界输入字节游标、逐块读取。','host','明确输入端点/授权，不能自行打开任意文件。'),
'Bind.IO.OutputCursor':('文件与IO','有界输出游标、完成或取消。','host','明确输出端点/授权；不默认覆盖。'),
'Bind.DB.Typed':('数据库','既有SQLite类型化数据库接口。','host','原型/特定provider，不是普遍文件数据库权限；须核对实际运行时。'),
'Bind.DB.Snapshot.Typed':('数据库','既有SQLite快照型数据库和明确发布。','host','需指定provider/许可及部署范围；不自动授DB权限。'),
'Bind.Test':('测试','普通Bind断言、测试用例与套件。','pure','可配合既有bind test使用；不是业务Gate替代。'),
'Bind.Tool.PathPlan':('开发工具','便携路径清单规划示例工具。','tool','显式入口；不是后台文件扫描。'),
'Bind.Toolchain.Graph':('开发工具','普通Bind图、依赖和上下文索引运算。','tool','内部开发工具作用，不是一般应用SDK。'),
'Bind.Data.Immutable':('集合','既有泛型不可变列表单点/分块替换。','legacy','历史 flat defs 文件，不直接当作当前普通 modules 包复制。'),
'Bind.Maintenance.Guard':('开发工具','已验证的维护独立规则示例。','legacy','历史工具/flat来源，不是通用业务库。'),
'Bind.Maintenance.Review':('开发工具','维护审查规则和历史版本。','legacy','原始flat工具，不自动替代项目批准。'),
'Bind.Recover':('开发工具','历史可恢复操作示例。','legacy','旧flat组件。'),
'Bind.Cpp':('互操作','历史C++接口能力示例。','interop','特定外部ABI/host/provider。'),
'Bind.Cpp.Objects':('互操作','特定C++ ABI对象接口。','interop','仅对应已安装/验证的外部对象provider。'),
'Bind.Native':('互操作','历史原生绑定示例。','interop','不是任意本机调用授权。'),
'Bind.Jdk':('互操作','特定JDK原生接口示例。','interop','需要精确JDK/provider；不等于Android全量支持。'),
'Bind.Jdk.Buffer':('互操作','特定JDK缓冲区接口。','interop','需要对应版本/实际provider。'),
'Bind.Jdk.Managed':('互操作','特定固定内容JVM管理型接口。','interop','内容版本长hash是实际坐标，不互换。'),
'Bind.Jdk.Objects':('互操作','特定JVM对象接口。','interop','外部运行时/许可范围独立。'),
'Bind.Zlib':('互操作','外部zlib校验、压缩等已有接口。','interop','依赖实际C ABI/provider；纯CRC用Bind.Checksum@1，无需宿主。')
}
PREFERRED={'Bind.Std@9':'v15-standard-library/stdlib/Bind.Std@9.json','Bind.Math@2':'bind-stdlib-math-v2/Bind.Math@2.json','Bind.Math@1':'bind-stdlib-math-v1/Bind.Math@1.json'}
def main(root,out,prior,public_root,source_lock,publication=None):
 old=read(prior);oldrows={r['coordinate']:r for r in old['packages']};assert len(oldrows)==66
 mf=root/'bind-public-cli-release-v61-next/PACK-MANIFEST.json';raw=mf.read_bytes();m=json.loads(raw);files=m['files'];allrows=collections.defaultdict(lambda:collections.defaultdict(list))
 for p,info in files.items():
  if not re.search(r'(?:^|/)Bind\.[^/]+@[^/]+\.json$',p):continue
  path=root/p;data=path.read_bytes();assert sha(data)==info['sha256'] and len(data)==info['bytes'],p
  x=json.loads(data)
  if not isinstance(x,dict)or not all(k in x for k in ('id','version','exports'))or not ('modules'in x or'defs'in x):continue
  key=x['id']+'@'+x['version'];assert path.name==key+'.json',(p,key)
  allrows[key][sha(canonical(x))].append((p,info,x))
 roles={'runtime':0,'runtime-example':1,'example':2,'proof':3}
 rows=[]
 for key,groups in sorted(allrows.items()):
  packages=[v for a in groups.values()for v in a]
  if key in oldrows:
   priorrow=oldrows[key];p,info,x=next(a for a in packages if a[0]==priorrow['source_path']);assert info['sha256']==priorrow['raw_sha256'] and sha(canonical(x))==priorrow['canonical_sha256'],key
  elif key in PREFERRED:p,info,x=next(a for a in packages if a[0]==PREFERRED[key])
  else:
   assert len(groups)==1,(key,list(groups))
   p,info,x=min(packages,key=lambda a:(roles.get(a[1]['role'],4),'/library/' not in a[0],len(a[0]),a[0]))
  ch=sha(canonical(x));desc=NOTES[x['id']]
  if len(groups)>1:
   assert key=='Bind.Math@2'
   q='bind-stdlib-math-v2/library.lock.json';assert sha((root/q).read_bytes())==files[q]['sha256']
   assert read(root/q)['packages']==[{'id':x['id'],'version':'2','sha256':ch}]
  mods=x.get('modules');defs={};imports=[];dep=set();ops=set();prims=set()
  for nm,v in (mods or {'flat':x}).items():
   defs.update(v.get('defs',{}))
   if v.get('imports'):imports.append({'module':nm,'declared_imports':v['imports']})
  for a in walk(x):
   op=a.get('op')
   if op:ops.add(op)
   if op=='prim':prims.add(a['name'])
   tg=a.get('target')
   if op in ('call','spawn','closure') and isinstance(tg,dict)and 'package'in tg and 'version'in tg:
    k=tg['package']+'@'+tg['version']
    if k!=key:dep.add(k)
  # preserve exact signature rather than guessing a function signature from its name
  exp=[]
  for n in x['exports']:
   f=defs.get(n);exp.append({'name':n,'type_params':f.get('type_params',[]) if f else [],'params':f.get('params')if f else None,'returns':f.get('returns')if f else None,'declared_definition_found':f is not None})
  row={'coordinate':key,'id':x['id'],'version':x['version'],'category':desc[0],'purpose_zh':desc[1],'scope':desc[2],'usage_boundary_zh':desc[3],'modules_package':bool(mods),'source_path':p,'manifest_role':info['role'],'raw_sha256':info['sha256'],'canonical_sha256':ch,'bytes':info['bytes'],'exports':exp,'direct_source_package_references':sorted(dep),'declared_provider_import_modules':[z['module']for z in imports],'declared_provider_references':sorted([{'module':z['module'],'name':name,'package':v.get('package'),'version':v.get('version'),'abi':v.get('abi'),'operation':v.get('operation')} for z in imports for name,v in z['declared_imports'].items() if isinstance(v,dict)],key=lambda a:(a['module'],a['name'])),'effect_related_primitives':sorted(prims&{'alloc','read','write','context_id','group_new','group_close','group_cancel','now','cell_read','cell_write'}),'effect_related_ops':sorted(ops&{'foreign_call','emit','wait','spawn','join','atomic','invoke'}),'identical_coordinate_candidates':len(groups[ch]),'excluded_other_canonical_hashes':sorted(set(groups)-{ch})}
  if x['id']=='Bind.Std' and x['version']!='9':row['scope']='history'
  if x['id']=='Bind.Math' and x['version']=='1':row['scope']='history'
  if x['id']=='Bind.IO' and x['version']=='1':row['scope']='history'
  rows.append(row)
 coordinates={r['coordinate']for r in rows};assert set(oldrows)<=coordinates
 # The selected original-source inventory is separate from the full installed kit.
 slraw=source_lock.read_bytes();sl=json.loads(slraw);assert sl['implementation']=='V61'and sl['historical_install_manifest_sha256']==sha(raw)
 selected=collections.defaultdict(list)
 for q in sl['sources']:
  public=q['public_path'];installed=q['installed_relative_path']
  if not re.search(r'(?:^|/)Bind\.[^/]+@[^/]+\.json$',public):continue
  ip=root/installed;pp=public_root/public
  b=ip.read_bytes();pb=pp.read_bytes();assert b==pb and sha(b)==q['sha256']==files[installed]['sha256'] and len(b)==q['bytes']
  pk=json.loads(b);key=pk['id']+'@'+pk['version'];assert key in coordinates and sha(canonical(pk))==next(r['canonical_sha256']for r in rows if r['coordinate']==key)
  selected[key].append({'public_relative_path':public,'installed_relative_path':installed,'raw_sha256':q['sha256'],'bytes':q['bytes']})
 selected_ids=set(selected)
 # Exact packages physically present in reviewed source tree, even if inherited
 # and outside the V61 selected source lock. Do not infer remote publication.
 tree=collections.defaultdict(list)
 public_blobs={}
 if publication:
  assert publication['publication_verified_by_release_coordinator'] and publication['source_lock_sha256']==sha(slraw)
  for line in subprocess.check_output(['git','-C',str(public_root),'ls-tree','-rz',publication['tree']]).split(b'\0'):
   if line:
    meta,rel=line.decode().split('\t',1);mode,kind,oid=meta.split()
    if kind=='blob':public_blobs[rel]=oid
  def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
  assert public_blobs['v24/SOURCE-LOCK-V61.json']==blob(slraw)
  for rel in public_blobs:
   if re.search(r'(?:^|/)Bind\.[^/]+@[^/]+\.json$',rel):assert (public_root/rel).is_file(),rel
 for pp in public_root.rglob('Bind.*@*.json'):
  if '.git' in pp.relative_to(public_root).parts or pp.is_symlink() or not pp.is_file():continue
  b=pp.read_bytes();rel=str(pp.relative_to(public_root));
  if publication:assert public_blobs.get(rel)==blob(b),(rel,'published tree blob mismatch')
  pk=json.loads(b)
  if not isinstance(pk,dict)or 'id'not in pk or 'version'not in pk:continue
  key=pk['id']+'@'+pk['version']
  if key not in coordinates:continue
  r=next(x for x in rows if x['coordinate']==key)
  if sha(canonical(pk))!=r['canonical_sha256']:continue
  # Match exact raw bytes to at least one manifest-covered installed file.
  matches=[a[0]for a in allrows[key][r['canonical_sha256']]if a[1]['sha256']==sha(b)]
  assert matches,(key,pp)
  tree[key].append({'public_relative_path':str(pp.relative_to(public_root)),'raw_sha256':sha(b),'matching_installed_paths':sorted(matches),'git_blob':public_blobs.get(rel) if publication else None})
 tree_ids=set(tree);assert selected_ids<=tree_ids
 def closure(k,seen):
  if k in seen:return seen
  seen.add(k);r=next(x for x in rows if x['coordinate']==k)
  for dep in r['direct_source_package_references']:
   if dep in coordinates:closure(dep,seen)
  return seen
 for r in rows:
  k=r['coordinate'];r['unlisted_direct_refs']=sorted(set(r['direct_source_package_references'])-coordinates)
  r['prior_v60_source_unchanged']=k in oldrows
  r['selected_public_source_paths']=selected[k]
  r['source_visibility']='selected-source-visible'if k in selected_ids else('historical-source-visible'if k in tree_ids else'full-install-only')
  r['reviewed_tree_exact_paths']=sorted(tree[k],key=lambda q:q['public_relative_path'])
  r['reviewed_tree_missing_transitive_packages']=sorted(closure(k,set())-tree_ids)if k in tree_ids else[]
  r['selected_source_missing_transitive_packages']=sorted(closure(k,set())-selected_ids)if k in selected_ids else[]
  r['source_only_not_runtime']=True

 cat={'schema':'bind-v61-installed-library-catalog-v1','release':'V61','language_standard':'bind-0.1','pack_manifest_relative_path':'bind-public-cli-release-v61-next/PACK-MANIFEST.json','pack_manifest_sha256':sha(raw),'default_core_sha256':m['default_core_sha256'],'package_count':len(rows),'preserved_v60_coordinates':len(oldrows),'prior_v60_catalog_sha256':sha(prior.read_bytes()),'selected_source_inventory_sha256':sha(slraw),'selected_source_inventory_path':'v24/SOURCE-LOCK-V61.json','selected_source_package_count':len(selected_ids),'reviewed_tree_exact_package_count':len(tree_ids),'historical_tree_only_package_count':len(tree_ids-selected_ids),'full_install_only_package_count':len(coordinates-tree_ids),'selected_source_status':'published-commit-tree-verified'if publication else'reviewed-selection-not-remote-confirmation','publication_receipt':publication,'packages':rows,'note':'Only versioned package source objects explicitly listed in installed V61 manifest; historical evidence and optional providers are classified, not declared production-ready. Direct source references cover all declarations; actual package-lock resolves selected reachable entry. Locks grant no authority. No remote registry.'}
 out.write_bytes(canonical(cat)+b'\n')
 print('packages',len(rows),'selected source',len(selected_ids),'tree exact',len(tree_ids),'old preserved',len(oldrows),'scope',dict(collections.Counter(r['scope']for r in rows)),'missing',[(r['coordinate'],r['unlisted_direct_refs'])for r in rows if r['unlisted_direct_refs']])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--prior',type=Path,required=True);p.add_argument('--public-root',type=Path,required=True);p.add_argument('--source-lock',type=Path,required=True);p.add_argument('--publication-receipt',type=Path);a=p.parse_args();main(a.root,a.output,a.prior,a.public_root,a.source_lock,read(a.publication_receipt)if a.publication_receipt else None)
