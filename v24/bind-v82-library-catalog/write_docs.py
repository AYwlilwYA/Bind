"""Render Chinese V61 library directory from measured catalog; exact publication scope retained."""
import json
from pathlib import Path
ROOT=Path(__file__).parent;x=json.load(open(ROOT/'catalog.json'));rows=x['packages']
scope={'pure':'纯值','mixed':'混合基础','host':'显式宿主','interop':'特定ABI','tool':'工具/示例','legacy':'历史flat','history':'历史版本'}
vis={'selected-source-visible':'选定源码','historical-source-visible':'旧树可见','full-install-only':'仅完整安装'}
def safe(s):return s.replace('|','\\|').replace('\n',' ')
def table(items):
 a=['| 精确包名 | 作用 | 公开函数（原名） | 直接包引用 | 安装范围 / 源码可见性 |','|---|---|---|---|---|']
 for r in items:
  e=', '.join(q['name']for q in r['exports']);d=', '.join(r['direct_source_package_references'])or'无'
  prov=sorted({str(q['package'])+'@'+str(q['version'])for q in r['declared_provider_references']})
  n=scope[r['scope']]+'；'+vis[r['source_visibility']]+'。'+r['usage_boundary_zh']
  if prov:n+=' 外部provider声明：'+', '.join(prov)
  if r['selected_source_missing_transitive_packages']:n+=' 仅选定源码尚缺：'+', '.join(r['selected_source_missing_transitive_packages'])
  a.append('| '+' | '.join(safe(z)for z in [r['coordinate'],r['purpose_zh'],e,d,n])+' |')
 return '\n'.join(a)
head='''# Bind 0.1 标准库目录 · V61

先找你要做的事，再选择确切库名@版本和公开函数。add、bind、activate 等基础积木不需要导入；库由这些语言原语组合起来。

## 三个范围不要混淆

- **完整安装 V61：67个精确包坐标**。原V60的66个来源路径、raw与canonical内容哈希均不变，新增 Bind.Sequence@1。共840个逐版本公开标签（含重复版本、历史和特殊接口，不等于840个独立默认能力）。
- **公开源码的确切文件：49个包坐标**。远端 main 的已核实提交 a5697d6c6e3f7ce81decd2d9e6f36e05533e8546，tree aaa171c0fec1a54dcd30def66c6c3059415b711a；目录实际核对这一tree的Git blob与安装包canonical内容。38个属于本次 SOURCE-LOCK-V61 选定源码清单（43路径，含同坐标重复）；另11个是旧源码树中准确可见的包文件；18个仅在完整安装目录找到。
- **宿主/运行时权限**是第三件事。公开看见库接口不等于已经安装可执行核心、原生运行时、C/JDK/数据库provider，更不等于获得文件、DB或其他权限。库锁不授予权限。

[已核实V61公开源码提交](https://github.com/AYwlilwYA/Bind/tree/a5697d6c6e3f7ce81decd2d9e6f36e05533e8546) · [新手主入口](START-HERE.zh-CN.md) · [源码与完整安装区别](源码与安装范围.zh-CN.md)

普通值/混合基础包33个（32纯值+1混合基础），实际243个声明签名；另外7显式宿主、9特定ABI、10历史版本、5旧flat、3工具/示例。不是所有函数都由你当前的选定编译/执行作用域自动支持。

## 查找

    python3 catalog.py search 日期
    python3 catalog.py search 序列
    python3 catalog.py search CRC
    python3 catalog.py show Bind.Sequence@1
    python3 catalog.py search 日期 --source-visible
    python3 catalog.py search --all --selected-source

默认搜索普通/混合/宿主，--all包含旧版与特殊接口；--source-visible限制为公开树内实际精确源码；--selected-source进一步限制为V61选定清单。show显示真实端口、返回类型、源路径、SHA、依赖和provider；--json输出精确机器签名。函数显示顺序是方便查阅的名字组织，不宣称ABI或真实调用求值顺序。

## 常用普通库（纯值和混合基础）

'''
body=head+table([r for r in rows if r['scope']in ('pure','mixed')])+'''

## 显式宿主库

仅有普通包源码/锁不代表已取得执行权限。必须调用现有明确运行入口并满足真实provider、具体资源授权和项目原规则。

'''+table([r for r in rows if r['scope']=='host'])+'''

## 历史、工具和特定ABI

旧版本不自动迁移；历史flat不是当前普通modules包；原生外部接口不能只凭包名调用。这些依据完整安装与公开源树分别列出。

'''+table([r for r in rows if r['scope']not in ('pure','mixed','host')])+'''

## 还有源工具，不是新增库坐标

严格类型JSON配对codec派生工具 bind-v59-stdlib-json-codec/derive_codec.py 与CSV配对codec工具 bind-v60-stdlib-csv-codec/derive_csv.py 是完整安装中的既有开发工具；它们从明确类型声明生成普通包，不是新底层语义或通用自动推断。生成示例属于示例，不额外计入67标准坐标。

目录的“直接包引用”来自该包完整已发布/已安装源声明的静态调用；实际应用入口可达依赖由既有 bind package-lock 精确计算，因此不是“每次调用都需要所有这些包”。源码范围、raw/canonical哈希、provider声明及完整函数签名均可在 catalog.json 追溯。早期 Bind.Cpp@1/Bind.Native@1 的8个公开标签没有同名ordinary defs，目录保留原标签和导入声明、未知签名显示问号，不凭名字重建。

V61选定源码清单38中，Url、Query、Route.Target、HttpMessage仍直接或间接引用Percent@1；其准确源码在已公开旧树中，但不属于本次选定清单。完整公开树49个包的静态传递包引用在该树中均有对应准确文件，这也不意味着外部provider、所有运行时资产或所有执行能力就齐全。
'''
(ROOT/'标准库目录.zh-CN.md').write_text(body)
