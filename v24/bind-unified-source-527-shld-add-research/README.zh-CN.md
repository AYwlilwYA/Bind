# 同一527件源码候选：再收敛 checked-add intrinsic

不新增语言profile：在此前单一527+SHLD历史源码闭包上，仅引入
已独立证明、原机器审核通过的 signed-i64 checked add 下沉源码，
其余6件变化仅为实际依赖SHA更新。总仍527件（7改、520完全不变，
无新增文件）。这是完整内存源码闭包，不是注册或已物化工具。

实际历史锚点：旧61 dccfa9b7590a5f4f96d50009f6403a4fa850b8f1，
tree e69e2f34322eaf98a44aafc74c4cc6f4e31f6173；新72
7b0bc54b496e54732f118fcb2dcd5aa05b71198e，tree
d1452e69f68bda27bbf5bd274f1428ea9d23b4de。原固定Git源码、原
代码图与全部SHA均真实独立核验。旧工作树README更新后原
61 helper 的当前文件校验真实拒绝；没有修改旧helper或声称
旧校验通过。此次只使用历史固定Git对象及其公开纯merge函数，
不把历史源码证明当作当前安装验证，不执行setup。

实际新聚合 d33c914b1932df49020ed5e88504ec4062360698725b96dcd11d308f0b8d6927，
CLI SHA 4b0e04d129278cfdfb6c74c487dbe076fa997a980eee4d9de250a2b9ca5f455d。
原527+SHLD聚合 2302e8f… 逐件恢复，与原公开map、独立第二算法
全部527件 bytes/mode完全同。新闭包层级：
llvm_lower_signed_i64_schema4 → ordinary_llvm_compile →
local_llvm_compile / project_llvm_schema1 → bind / project_quickstart →
studio。每个旧/新SHA列在 SOURCE-MAP.json；两种独立拓扑实现
新源码完全一致，全部旧变更SHA在新源码里无残留，无依赖循环。

历史第一次重建在“两个拓扑层级也必须一样”的过强比较拒绝：
原pure闭包将已预绑定新SHA的三件作为同层；原历史保守依赖图将
旧、新引用都计入，从而分两层。实际两个输出完全相同且变更
map完全同，历史独立保守层级与已发布61完全相同。保留该首次
拒绝；第二次同时要求完整相同源码、旧map和保守层级真实一致，
不要求不同拓扑算法将已预绑定新SHA划到同层。

原 batch/source-local 结构、Bool 的两个组件、三件机器审核、
Builder及其输入表逐字不改；其旧普通项目行为并未重新测试。
[独立实际新下沉的原正确性与定向性能](../bind-llvm-checked-add-intrinsic-research/README.zh-CN.md)
仍为局部同一图真实证明，不是这个合并工具的整体验收。

## 复建核对

已有合法真实[独立524源码](../bind-unified-source-524-research/README.zh-CN.md)
及公开Git仓库的固定历史对象，用如下只读内存核对，不产生工具树：

    python3 -B merge-add.py --checkout <公开Git仓库绝对路径> \
      --base524 <实际独立524源码根绝对路径>

可选 --map-output <新外部文件绝对路径> 保存新map，不覆盖文件。
若任一固定Git对象、源文件、模式、SHA或拓扑核对不符，停止；
不是新版setup/注册，不替换旧工具或已接受工程。
