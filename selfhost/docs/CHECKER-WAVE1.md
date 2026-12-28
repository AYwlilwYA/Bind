# 第一波 Bind 自身静态检查器（冻结）

Canonical source: `compiler/checker.json` SHA-256
`9294d08455a0955f1607ef7a52f5b212598acff2a66ab7f81dbf7c78cbe4d724`。
19个普通Bind定义，entry `check(source:any)->any`。生成器
`compiler/write_checker.py` 只负责书写图构造；所有局部类型/环境、
定义/端口查询、控制流、递归、诊断产生、primitive规则判断均在Bind图中
执行。primitive规则表SIG是源码中的固定语言声明常量；生成器不读取或
分析待编译输入，绝不把源交给宿主C++ checker当作隐藏实现。

## 第一波具体语义

- 图schema 1，稳定非空DefID、entry、params/returns/body，按稳定ID排序
  完整第一遍检查全部签名，再检查每个body。显式空type_params可接受，
  exits仅单value。未实现的语义保守返回E_UNSUPPORTED。
- i64/bool/text/unit/any与structural list/record，按类型规则递归比对，
  any为动态未知（不是类型证明），记录字段集精确相同、list元素递归。
  const推导、list/record构造、primitive的简单类型、动态索引与已知字段
  负例均真实实现。
- call按稳定port ID验证缺失/重复/错误/未知target，调用签名已知时
  类型检查按实际参数映射，原ordered edges仍由lower保留真正执行顺序。
- 环境从params开始，绑定已知不兼容类型需先unbind；raw null解绑，
  const(null)是unit。条件两侧环境交集及必要分支选择，keep循环重新
  进入条件和body的检查，有限执行路径完整end及显式current/value。
- 普通同步纯算术/集合/文本原语（原有Add..IsRecord、新的通用
  keys/has/put/drop_key/is_*/slice/转换/json/join_text）对应同一
  primitive目录及实际运行实现。keys/record操作用普通数据结构，
  不把checker/编译/lower目标语义偷偷实现为宿主primitive。
- 尚未进入本波：泛型、closure/invoke、非value出口、import/foreign、
  async/group/wait/emit、共享cell/heap/atomic、资源名义类型、bundle。
  这些显式拒绝；没有把外部效果当pure。错误返回
  `{ok:false,code,path,error}`；合法返回`{ok:true}`。
  普通ID路径表达式包含URI式~0/~1转义。长ID路径截断细节尚需与stage0
  完全统一。本波不承诺错误消息逐字一致。

## 实际运行证据

独立 `stage2-tests/checker_seed_driver.cpp` 只允许stage0 lower编译器实现
本身；待检查的图通过通用JSON解析成为Value，传给真实Native VM执行
Bind checker。没有任何 `lower(source)`。另一次独立native checker
在结果之后比较，仅作为对照验收，不能参与Bind checker输出。

`stage2-evidence/checker-wave1.jsonl` **70/70**：
10个支持子集正例、39个错误/明确不支持负例、20次键顺序随机变化、checker
自身。支持子集中错误code及path逐一与独立stage0结果一致；unsupported
情况明确不属于本波同语义。每行含实际输入SHA、checker seed SHA、真实
输出/dispatch与独立对照。独立测试脚本 `stage2-tests/checker_cases.py`
提供复现公开CLI入口。

自身canonical输入 checker.json 实际返回ok，1,592,008 Bind dispatch。
codegen、resource_meter的实际hash及dispatch见
`checker-component-receipts.jsonl`。后端/低层图与完整组合体必须分别
以其最终源码SHA复检；先前图的成功不可用来证明后续改版。

本波已知边界：单类型16384逻辑节点/1MiB与累计type_work尚未接入本
checker（宿主JSON/Value资源界限和独立严格IR载入仍防止无限展开/无检查
执行，但这不等同Bind检查器的结构化E_RESOURCE）。下一波独立
`resource_meter.json` 已实现并实测计量及代换前预测，接入方案见
CHECKER-WAVE2-RESOURCE.md；保持第一波固定点源未改。

**此处的checker自检不是完整编译器自举。** 还需真实Bind lowerer/codegen、
生成独立目标产物、Stage1→Stage2→同源fixed point、独立held-out/突变负对照
及之后全部V1.1语义扩展。第一波成功仅是该受限子集的真实编译器组件证据。
