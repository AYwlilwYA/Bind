# V126：有界无环 Bind 图 → 可读 C

在 V125 两个固定示例的反向转换之外，增加独立的、带实际逐路径证明的无环转换器。不要求拿旧 C 函数或旧 origin 证明作模板，不增加 Bind 0.1 语言规则，不修改 V125 接口。

## 可以转换什么

精确普通无副作用单入口图，两个只读字节列表、一个 u32 seed、u32 返回。初始范围最多 32 个可达控制块、最多一个条件分支、无循环；固定 256 字节 table、0–4096 数据长度，明确稳定 DefID/PortID 和 C ABI 对应。每条路径独立证明变量先赋值再读取、实际 phi 前驱、类型、整数范围、长度/偏移关系和严格字节访问边界。原工具检查整个当前 Bind 图与独立 IR；随后新工具还须证明生成 C 所需条件，缺证即拒。原图仍是唯一权威。

输出使用普通 if/else 和局部变量，不代表原 Bind 的错误/fuel/status ABI。调用者负责提供初始化、真实可读且整次调用不变的有效内存，两只读输入可重叠。不能验证任意地址是否有效。

## 如何试这个自编例

本目录是附加源码，不是完整安装。需真实原 V116 CLI（精确 SHA）、原独立 V37 核、V123 admission 两模块以及 V125 精确结构解码工具。后者只用其结构解码，不使用旧图白名单、旧来源证明、旧语义渲染或旧 C 函数体。正向导入和重导入还需原 V123 固定 GCC14/cc1；见 [精确依赖](DEPENDENCY-SCOPE.json)。只有源码 checkout 的机器不能假定拥有完整物理工具链。

本目录 fixtures 附自编 C、精确前向 manifest/有限 C 契约、原未接受图、一个最终 add→xor 同型修改的未接受候选、独立事前预期与修改计划。都不是批准、真实 Store 或原业务权威。可以直接使用这些精确图，也可用前向工具生成全新原图：

```bash
python3 "$FORWARD/ssa/import_readonly.py" --kit "$KIT" --cli "$CLI" \
  --manifest fixtures/project.json --output ./head-tail-candidate
```

KIT、CLI 是真实安装根和原 V116 入口，FORWARD 是已核验 V123 源码目录，BASE 是 V125 精确 reverse_readonly.py 路径。查看实际生成的 source.json 和 origin.json 的 canonical_port_ids；本例端口确实是 data:1、seed:2、table:3，并非上个示例顺序。明确选择实际当前图与契约，不凭位置猜端口。

例如在本源码目录使用已附精确编辑版，SOURCE_SHA 和 CONTRACT_SHA 来自实际 canonical 文件原始 SHA256（工具依然独立检查所有语义和 ABI，不因为有 SHA 就认定正确）：

```bash
SOURCE=fixtures/edited-source.json
SOURCE_SHA=6494181434d872a8e354267cb4265ffe4bf920220bf602d0f8f8c7d1ac0efddd
CONTRACT_SHA=4e0da32b4a02421729d3f2cf90df982231c23cc3f580a9d377a2a1cb0c8d9c87
python3 reverse_acyclic.py --kit "$KIT" --cli "$CLI" \
  --base "$BASE" --borrowed5 "$FORWARD/borrowed5" \
  --source "$SOURCE" --contract fixtures/contract.json \
  --expect-source-sha "$SOURCE_SHA" --expect-contract-sha "$CONTRACT_SHA" \
  --output ./new-head-tail.c
```

改为原图可用 fixtures/original-source.json 和原图 SHA ca8538aa0887f86baf19c05e391a0ee35a2de4ca0f4c2fffca4fd796aaf9603e。新导入的图若不同须核对真实 PortID 和契约，按新图的实际原始 SHA；不能沿用不匹配的身份。输出必须是安装根外全新路径；不更新旧工程、源码、目标或批准。要再次导入新 C，用 V123 importer 和新的 manifest（原项目/单元/入口/六项契约保持，修改文件名指向新 C），输出到另一新目录。新图不代表原工程 NodeID 无损迁移。

## 真正验证了什么

- 真实自编 head_tail：空输入返回 seed；非空读取头/尾数据后查询 table，再执行 u32 运算。原图与最终 add→xor 修改均通过实际原 source/独立 IR 检查，新工具逐路径证明后生成自然 C，再由 GCC14 实际解析导入。
- 原版105个固定有效布局/长度/seed：原 C、独立模型、生成 C GCC14+UBSan、原 Bind VM/独立 IR、重新导入 VM/独立 IR，七路线精确 typed u32 结果一致。
- 编辑版105个对应输入：独立事前修改模型、生成 C GCC14+UBSan、编辑与重新导入图各 VM/独立 IR，六路线精确 typed u32 结果一致。真实比较两版90项变化、15项不变。
- 实际 one-past 变体通过原普通图检查与独立 IR，新反向证明仍拒绝未证明严格字节索引范围（unproved strict byte index bound: [2, 4, 5] data），返回码1、无 C 输出，未执行无效 C。

不是通用无环 C 转换器：未知表达式、未证明分支/类型、多分支、循环、任意指针、宿主效果和未证明算术错误等拒绝。没有跨图 fuel/ticks/错误陷阱等价、原生机器目标、项目 Gate/Store 提交、Linux 移植或完整 V126 安装的证据。旧 V125 精确示例循环入口独立保留。
