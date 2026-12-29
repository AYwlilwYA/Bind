#!/usr/bin/env python3
"""V61 installed-package catalog lookup and explicit exact local staging; no registry or grants."""
import argparse,hashlib,json
from pathlib import Path
HOME=Path(__file__).resolve().parent
SCOPE={'pure':'纯值/普通包','mixed':'混合基础包（按实际入口检查）','host':'需要显式宿主运行范围','interop':'特定外部ABI/provider','tool':'开发工具/示例','legacy':'历史flat或工具组件','history':'历史精确版本'}
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def typ(v,depth=0):
 if v is None:return '?'
 if isinstance(v,str):return v
 if not isinstance(v,dict):return json.dumps(v,ensure_ascii=False,separators=(',',':'))
 if depth>2:return '…'
 if list(v)==['list']:return 'List<'+typ(v['list'],depth+1)+'>'
 if list(v)==['map']:return 'Map<text,'+typ(v['map'],depth+1)+'>'
 if list(v)==['record']:return '{'+', '.join(k+':'+typ(z,depth+1)for k,z in v['record'].items())+'}'
 if list(v)==['sum']:
  s=v['sum']
  if set(s)=={'Ok','Error'}and (s['Ok']!='unit'or s['Error']!='unit'):return 'Result<'+typ(s['Ok'],depth+1)+', '+typ(s['Error'],depth+1)+'>'
  if set(s)=={'None','Some'}and s['None']=='unit'and s['Some']!='unit':return 'Option<'+typ(s['Some'],depth+1)+'>'
  return 'Sum('+ '|'.join(s)+')'
 return json.dumps(v,ensure_ascii=False,separators=(',',':'))
VIS={'selected-source-visible':'V61选定源码可见','historical-source-visible':'旧源码树精确可见（非V61选定清单）','full-install-only':'仅完整安装中的源包'}
def describe(r):
 print(r['coordinate']+'  '+r['purpose_zh'])
 print('范围：'+SCOPE[r['scope']]+'。'+r['usage_boundary_zh'])
 print('完整安装内来源：'+r['source_path'])
 print('源码范围：'+VIS[r['source_visibility']])
 for q in r['selected_public_source_paths']:print('  选定源码：'+q['public_relative_path'])
 for q in r['reviewed_tree_exact_paths']:
  if q['public_relative_path'] not in {z['public_relative_path']for z in r['selected_public_source_paths']}:print('  旧树精确源码：'+q['public_relative_path'])
 if r['selected_source_missing_transitive_packages']:print('  选定源码清单尚缺传递包：'+', '.join(r['selected_source_missing_transitive_packages']))
 print('直接包引用：'+(', '.join(r['direct_source_package_references'])or '无'))
 providers=sorted({f"{x['package']}@{x['version']} ({x['abi']})"for x in r['declared_provider_references']})
 print('声明的外部provider：'+(', '.join(providers)or '无'))
 print('canonical SHA256：'+r['canonical_sha256'])
 for e in r['exports']:
  p=e['params']
  generic='<'+','.join(e['type_params'])+'>'if e['type_params']else ''
  print('  '+e['name']+generic+'('+(', '.join(k+':'+typ(v)for k,v in p.items())if isinstance(p,dict)else '?')+') -> '+typ(e['returns']))
def stage(cat,rows,root,dest,coords,special):
 root=root.resolve();manifest=root/cat['pack_manifest_relative_path']
 if sha(manifest.read_bytes())!=cat['pack_manifest_sha256']:raise ValueError('不是此目录记录的精确 V61 安装')
 chosen={}
 def add(k):
  if k in chosen:return
  if k not in rows:raise ValueError('未找到精确包坐标：'+k)
  r=rows[k]
  if not r['modules_package']:raise ValueError('历史 flat 组件不能直接按当前普通包安装：'+k)
  if r['scope']not in ('pure','mixed')and not special:raise ValueError('特殊/历史包需显式 --include-special；复制不授予运行权限：'+k)
  rel=Path(r['source_path'])
  if rel.is_absolute()or '..'in rel.parts:raise ValueError('无效相对路径')
  p=root/rel
  if not p.is_file()or p.is_symlink()or root not in p.resolve().parents:raise ValueError('非安装内常规文件：'+r['source_path'])
  b=p.read_bytes()
  if sha(b)!=r['raw_sha256']or sha(canonical(json.loads(b)))!=r['canonical_sha256']:raise ValueError('安装包哈希不符：'+k)
  chosen[k]=b
  for dep in r['direct_source_package_references']:add(dep)
 for k in coords:add(k)
 if dest.is_symlink()or (dest.exists()and not dest.is_dir()):raise ValueError('目的地必须是普通目录')
 # Validate all preexisting output files before any writes.
 for k,b in chosen.items():
  p=dest/(k+'.json')
  if p.is_symlink()or (p.exists()and (not p.is_file()or p.read_bytes()!=b)):raise ValueError('拒覆盖不同文件：'+str(p))
 dest.mkdir(parents=True,exist_ok=True)
 for k,b in sorted(chosen.items()):
  p=dest/(k+'.json')
  if not p.exists():
   with p.open('xb')as f:f.write(b)
  print(k+'  '+rows[k]['canonical_sha256'])
 print('仅复制本地已安装的确切源包；还需 bind package-lock 按实际应用入口生成版本锁。没有下载、授权或隐式更改旧项目。')
def stage_source(cat,rows,root,dest,coords,special,historical):
 root=root.resolve();lock=root/cat['selected_source_inventory_path']
 if sha(lock.read_bytes())!=cat['selected_source_inventory_sha256']:raise ValueError('不是此目录记录的V61选定源码清单')
 chosen={}
 def add(k):
  if k in chosen:return
  if k not in rows:raise ValueError('未找到精确包坐标：'+k)
  r=rows[k]
  if not r['modules_package']:raise ValueError('历史flat组件不是当前普通包：'+k)
  if r['scope']not in ('pure','mixed')and not special:raise ValueError('特殊/历史包需显式 --include-special；复制不授予运行权限：'+k)
  matches=r['selected_public_source_paths']
  if not matches and historical:matches=r['reviewed_tree_exact_paths']
  if not matches:raise ValueError('所选源码范围没有此准确包：'+k+'；使用完整安装，或显式允许已核验旧树源码')
  q=matches[0];rel=Path(q['public_relative_path']);p=root/rel
  if rel.is_absolute()or '..'in rel.parts or not p.is_file()or p.is_symlink()or root not in p.resolve().parents:raise ValueError('非源码树内常规文件：'+str(rel))
  b=p.read_bytes()
  if sha(b)!=q['raw_sha256']or sha(canonical(json.loads(b)))!=r['canonical_sha256']:raise ValueError('源码包哈希不符：'+k)
  chosen[k]=b
  for dep in r['direct_source_package_references']:add(dep)
 for k in coords:add(k)
 if dest.is_symlink()or(dest.exists()and not dest.is_dir()):raise ValueError('目的地必须是普通目录')
 for k,b in chosen.items():
  p=dest/(k+'.json')
  if p.is_symlink()or (p.exists()and(not p.is_file()or p.read_bytes()!=b)):raise ValueError('拒覆盖不同文件：'+str(p))
 dest.mkdir(parents=True,exist_ok=True)
 for k,b in sorted(chosen.items()):
  p=dest/(k+'.json')
  if not p.exists():
   with p.open('xb')as f:f.write(b)
  print(k+'  '+rows[k]['canonical_sha256'])
 print('仅复制明确可见的原始包源。此操作不安装Bind工具链、原生运行时或provider，不授予权限。仍需实际兼容工具链和package-lock。')
def main():
 a=argparse.ArgumentParser(description=__doc__);sub=a.add_subparsers(dest='action',required=True)
 p=sub.add_parser('search');p.add_argument('query',nargs='?',default='');p.add_argument('--all',action='store_true',help='含历史及特定外部接口');p.add_argument('--source-visible',action='store_true',help='仅源码树内有准确源文件');p.add_argument('--selected-source',action='store_true',help='仅V61选定源码清单')
 p=sub.add_parser('show');p.add_argument('coordinate');p.add_argument('--json',action='store_true')
 p=sub.add_parser('stage');p.add_argument('--root',type=Path,required=True);p.add_argument('--directory',type=Path,required=True);p.add_argument('--include-special',action='store_true');p.add_argument('coordinates',nargs='+')
 p=sub.add_parser('stage-source');p.add_argument('--root',type=Path,required=True);p.add_argument('--directory',type=Path,required=True);p.add_argument('--include-special',action='store_true');p.add_argument('--include-historical-source',action='store_true');p.add_argument('coordinates',nargs='+')
 x=a.parse_args();cat=json.loads((HOME/'catalog.json').read_bytes());rows={r['coordinate']:r for r in cat['packages']}
 try:
  if x.action=='search':
   q=x.query.casefold();matches=[]
   for r in rows.values():
    if not x.all and r['scope']not in ('pure','mixed','host'):continue
    if x.source_visible and r['source_visibility']=='full-install-only':continue
    if x.selected_source and r['source_visibility']!='selected-source-visible':continue
    if q in ' '.join([r['coordinate'],r['purpose_zh'],r['category'],r['usage_boundary_zh'],*(e['name']for e in r['exports'])]).casefold():
     matches.append(r)
   for r in matches:print(f"{r['coordinate']} [{SCOPE[r['scope']]} / {VIS[r['source_visibility']]}] {r['purpose_zh']}")
   print(f"找到 {len(matches)} 个精确坐标。使用 show 包名@版本 查看函数和依赖。")
  elif x.action=='show':
   if x.coordinate not in rows:raise ValueError('未知精确包名@版本（不解析latest）')
   r=rows[x.coordinate];print(json.dumps(r,ensure_ascii=False,indent=2))if x.json else describe(r)
  elif x.action=='stage':stage(cat,rows,x.root,x.directory,x.coordinates,x.include_special)
  else:stage_source(cat,rows,x.root,x.directory,x.coordinates,x.include_special,x.include_historical_source)
 except (ValueError,OSError,KeyError)as e:a.exit(2,str(e)+'\n')
if __name__=='__main__':main()
