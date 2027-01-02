# 明确可选26项：整数双向进制

新增独立可选 radix-26，包含已经真实公开的 Bind.Int.ParseRadix@1（parse）以及原 radix-25 的所有包。原17默认、25目录、其它可选目录和已接受锁保持原样。新增清单固定公开127ee716d8f3f001ff342e3cc240b4fc0fa87655/treebe243f21032a9a31aafe2a4d07badacf75acfd20，原25行逐项字节/导出/公开Git blob模式匹配，新行的原始与canonical SHA796b6150…cb89；共26项、885934源码字节，低于原1MiB清单总界限。

候选普通统一入口：

    bindlang --context "$CTX" libraries --catalog radix-26 find Bind.Int.ParseRadix

实际两个独立当前helper候选调用原完整公开对象验证：原17和25项完整find分别与各自旧helper逐字节相等；新26项都真实返回同一完整输出，原25行保持、新行精确。尚未从新公开root实际回归（需先合并固定新helper、dispatcher SHA和根launcher SHA）。普通双库工程已有独立7规则真实通过；本次新增仅目录发现，不重新执行全目录prepare、不新建Store、不自动接受任何工作区或变更默认。

[正式公开根66实际回归](PUBLISHED-66-REGRESSION.zh-CN.md)：默认17、25、26及唯一 ParseRadix 查询实际全部通过，与候选输出逐字一致，原 branch/file 帮助不变；未执行新审批、创建工程或修改已有图。
