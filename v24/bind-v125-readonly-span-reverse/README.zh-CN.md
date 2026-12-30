# V125：从 Bind 图生成可读 C，再导入 Bind（限定实验）

Bind 0.1 核心和原正向 C 导入/四、五载体 ABI 都没有改动。这里增加一个独立反向工具，实际从当前 Bind 图重建普通 C 的 while、变量、只读字节访问和运算，而不读取原 C 函数体或原 GCC dump。原 C 不是当前实现的第二份权威。

## 这次能反向转换什么

目前只接纳已独立核验的两个精确自编图：上版两段只读字节示例原图，以及将 u32 乘数 33 改为 35 的一个明确 detached 候选。用户自己提供 SHA 并不能让其他图获得这个资格。这里没有建立 Store、审批新需求、提交程序或迁移现有 NodeID。

可读 C 保留原函数与参数名，两个只读数据段（查表固定 256 字节、输入长度 0–4096）和 seed。C 的有效调用域要求所有输入内存真实有效、初始化且在整次调用不变；只在范围内读取。Bind 检查的错误、fuel、状态码仍属于原 Bind/直接机器接口，普通 C 函数不会重现该接口。不得据此宣称无效内存或任意输入安全。

## 怎么试这个已有例

这是增量源码，不是完整安装。反向入口锁定真实原 V116 CLI 的确切 SHA 和原独立 V37 核（见 DEPENDENCY-SCOPE.json）；还需已核验的 V123 两个 borrowed5 admission 源模块和其原依赖。正向再次导入需要原 V123 实际锁定的 GCC14/cc1。后续版本 CLI 不能仅因命令名相同而替代。没有这些精确且真实独立准备的原物理组件，则不能直接运行；GitHub 源码不自动提供原物理安装或完整独立核心构建。

本目录 `fixtures/` 已附三个精确自编、未接受的复现输入：`original-source.json`、`original-origin.json`、`edited-source.json`。origin 只含该合成示例的类型/端口/原独立预检信息，没有原 C dump、真实 Store 或审批。另附 `EDIT-PLAN.json` 和 `INDEPENDENT-PROPOSED-EXPECTATIONS.json`；前者是 detached 修改计划，后者是 105 条自编独立预期，不是实际项目审批。

也可以尝试用上版 V123 的 `ssa/import_readonly.py` 对同一个自编 `fixtures/project.json` 生成新的原 graph 和 origin（见上版说明），但不保证其他环境会生成精确同字节结果。检查原始 SHA 是否**完全**等于下表；若不同必须停止，而不是改 pin、改 origin 或伪造旧证据。

| 精确输入 | SHA256 |
|---|---|
| 原图 source.json | b628cd502d150a5cd1f9ee9a8b19e295b496280ac9ee2b472e035811f448a3f7 |
| 原 origin.json | 226b025aba9b8728c40af3731bee4c4ccfa627623dd5f2234b57caf36a1afc85 |
| 33→35 的候选 | b3341b67f2b0a1ba850018434030675e3e4a42825146207f15d7524dc57d2373 |

具体命令中 KIT 是真实原安装根，CLI 是该根下的原 V116 精确入口，BORROWED5 是已核验 V123 源码 borrowed5 目录。在本源码目录，直接使用下面自编复现文件生成改后的 C。反向命令不写原图，输出路径必须不存在。这三个输入必须不同路径；如果要生成未改的 C，将 CURRENT 换为原图的同字节独立副本，设置 CURRENT_SHA 与原图一致。

```bash
python3 reverse_readonly.py --kit "$KIT" --cli "$CLI" --borrowed5 "$BORROWED5" \
  --original fixtures/original-source.json --current fixtures/edited-source.json \
  --origin fixtures/original-origin.json \
  --expect-original-sha b628cd502d150a5cd1f9ee9a8b19e295b496280ac9ee2b472e035811f448a3f7 \
  --expect-current-sha b3341b67f2b0a1ba850018434030675e3e4a42825146207f15d7524dc57d2373 \
  --expect-origin-sha 226b025aba9b8728c40af3731bee4c4ccfa627623dd5f2234b57caf36a1afc85 \
  --output ./new-transform.c
```

修改版的 CURRENT_SHA 为上表候选 SHA。实际反向生成前还会调用原标准检查器、原 transport/translate、原独立 checked IR/readonly5 admission，要求原 origin 中的原预检证据与重新计算的原实际证据完全一致。成功输出 `new-transform.c` 可读 C；它是生成投影，不是新批准的原生 Bind 工程。要再次导入，可用 V123 importer 和独立的新 manifest（保留原自编 project/unit/entry/contract，只修改源文件名以指向新生成 C），输出到另一个全新目录。

## 真正测了什么

- 实际老图与改图都生成自然 C，两个生成的 C 文本严格只差一个 `33u` → `35u`。未读取旧 C 函数体。分别由原固定 GCC 解析并重新导入、原标准检查和独立 IR 检查通过。
- 原 DefID、真实稳定端口对应均一致：table 1、data 2、seed 3。重新导入会产生新图/新的 SSA 和节点身份，不是现有 NodeID 的无损迁移。
- 两个图各 105 个有效域用例，总共210：实际生成 C 的 GCC14+UBSan、独立模型、当前 Bind 源和独立 IR、重新导入的 Bind 源和独立 IR，各路线都与其对应的精确 u32 预期一致。87/105 用例独立预期确实改变，不是原 C 函数体复制。有效域零 trap。单图内源/IR ticks 一致，但旧/current 组累计9,809,325、新重导入组10,645,725，不能说不同图的 ticks 等价或性能相同。
- 四项实际拒绝：错误 SHA、伪造 origin、未经核验的 36 候选、覆盖已有输出。

这次只提供这个实际限定反向入口；没有实际 native/项目 Gate/Store 提交、任意 C/任意图/任意字面量反向转换、Linux 或无效域的 trap/fuel 等价验证，也没有 V125 完整安装复验。原旧功能和标准保持不变。
