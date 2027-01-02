# 单一527源码候选：原统一524 + 原子表达批次 + Bool原生谓词

不是542，也不是新语言标准或新profile。实际文件数为527，基于已
真实物化核验的统一524源根。将已公开525批次源码与526受限Bool
源码候选合并到一个源身份，避免分别再造两个工具。当前只完成
**完整内存源码合并与身份闭包**，没有物化新527、注册、修改默认
根工具或重新尝试被原保护拒绝的正规525 setup。

固定真实公开Git commit bbe11a3d897a1fb0e48ff99708da13ba8912b455，
tree ab2994f4f96af7177e4eed45af5ac0ae0e2f9412，合并输入为：

- `v24/bind-expression-batch-registration/` 五件固定公开源码/补丁/映射；
- `v24/bind-llvm-bool-dispatch-research/` 六件固定公开源码/补丁/映射。

先原样重建两支独立源码身份（525 a1a700…、526 862b6e…），各自
全部源闭包与原公开map核对。合并仅3件互相不覆盖的真实作者修改
（source_local_locked.py、source_local_workspace.py、
local_llvm_compile.py）与3件唯一新模块；两支共享派生变化为
local_llvm_compile.py、bind、studio.py，于每支仅反向规范该支
经验证的完整SHA字面量后，证明不存在互相覆盖的真实代码修改。
合并重新构造全图依赖闭包，按拓扑验证，无循环、歧义或遗留旧
SHA，全部14件新摘要独立计算。对每支和最终候选逐文件反向核对
非SHA代码字节仍精确等于各自作者修改/原始源；无未授权变更。
原正式ordinary compiler、旧signed lower、Builder及其原输入
文件逐字节保持原样。

| 参照 | 改变现有文件 | 新增文件 |
|---|---:|---:|
| 真实524 | 14（510原文件不变） | 3 |
| 独立525批次源 | 3 | 2 |
| 独立526 Bool源 | 14 | 1 |

最终527 aggregate
`d7e7f0d015d7b065ebe931b3e60be40fe452e7e70dc351ac6d5a93eb1a3b6013`；
新CLI SHA
`57ae538aae60e0614dc447e04b8dffbbf7430f2c4bcef95352f5cf1e0c76ed2a`。
`SOURCE-MAP.json`逐文件给出原/最终SHA、三源身份、两个独立分支
差异和完整有序闭包。

## 独立重建验证

```sh
python3 -B merge-source.py --checkout /absolute/public/Bind \
  --base /absolute/verified/unified524/source
```

脚本仅在内存重建，默认不写任何文件。可显式提供
`--map-output /absolute/external/new-map.json`（新文件、不得存在、
不得位于原源码或公共checkout内），生成精确映射供独立审核。
固定Git源、实际文件字节/模式、旧/新内容摘要全部校验。不读取或
生成私人图、Pin、Store或descriptor；不写原工具。
首轮真实固定旧HEAD cc720d3 缺尚未提交的Bool源对象而正确拒绝；
待实际公开锚点 bbe11a3 后使用精确固定对象重新验证成功。

未来需要一棵合法独立新源码树与真实完整原Core/IR、普通项目Gate、
批次CAS、旧/异Pin拒绝、Bool后端原生、旧i64与普通库接口等实际
验证才可称为合并工具资格通过；旧正式根和旧接受项目保持不变。

**同一527候选的进一步收敛：** [严格 SHLD 审核十件依赖闭包](../bind-unified-source-527-shld-research/README.zh-CN.md)，源文件数仍527，原 batch/Bool/signed lowering 保持；两已有机器对象原证明字段逐项同，仅新增空 SHLD proof，未物化正式工具。
