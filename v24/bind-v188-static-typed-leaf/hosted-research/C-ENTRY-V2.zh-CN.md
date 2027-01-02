# C 兼容开发：一个明确入口，八条已实测路线

c_research_entry_v2.py 只负责选项、精确源 SHA、明确 manifest schema、重复键拦截和委托，不发明 C 语义，不自动猜测、降级、换适配器或放行错误。原正式工具和各自 proof/类型/输出路径边界完全保留。选错路线或该路径证明失败直接拒绝。

| 显式 route | 当前实际覆盖 | 输出 |
| --- | --- | --- |
| hosted | 只读 bounded span、原有循环/位移/固定偏移/静态 helper DAG | 研究候选目录 |
| byte-region-manifest | 原已注册 bounded byte-region 适配器，局部固定数组经已有 pointer add/read 等 | 原正式 standard.json 候选及 origin 文件 |
| array-ref-read-manifest | 新独立 root-local u8 固定数组直接 array_ref 读取，严格已证u64索引/边界/初始化/生命周期 | 原核心checked研究 source.json / map / compiler evidence 目录 |
| pure-record-manifest | 新独立纯 signed-long具名记录，实际 GCC+官方libclang字段/布局验证、非逃逸借用及初始化 | standard.json / origin.json 研究候选目录 |
| pure-record-reverse-manifest | 明确原 manifest + checked base + detached new，真实重验纯 record 的同一已存在字段单标量表达式编辑，再生成自然 C 并重新导入 | 新外部 C 项目及 research-receipt.json |
| mixed-record-manifest | 真实 GCC/libclang 混合具名 signed long64 / int32 成员，i32 字段保持原类型、显式 checked 宽化读取 | standard.json / origin.json 研究候选目录 |
| mixed-record-reverse-manifest | 同一实际混合记录原 manifest、checked base、detached new，精确同字段 i32 literal 单值编辑、自然 C 与实际再导入 | 新外部 C 项目及 research-receipt.json |
| ilp32-value-research | 明确原 GNU89/i386 ILP32 纯 i32/u32/Bool、严格源与原 guard、真实 GCC ELF32 relocatable / checker / natural C reimport | 独立 graph/map/IR/对象与研究回执 |

后六者仍未正式注册为普通 translate-language；新数组入口不是任意写指针、记录入口不是任意 struct/union/ABI。各路线都不签发真实业务批准，不自动创建Store或接受Pin。直接数组入口仍是研究核心图而非普通标准项目；纯记录输出标准预检仍需要独立用户规则/原 plan/start/Gate。

## 使用

脚本与六个精确委托源 c_research_entry.py、c_array_ref_read.py、c_pure_record.py、reverse_pure_record_manifest.py、c_mixed_record.py、reverse_mixed_record.py 放同一 hosted-research 根。固定既有 V186 kit/GCC14，纯记录额外需该原libclang19依赖；所有输出全新外部目录。

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/bind-c-routes.XXXXXX)"
    python3 -B "$R/c_research_entry_v2.py" hosted "$KIT" "$R/second.c" tally 64 "$T/readonly"
    python3 -B "$R/c_research_entry_v2.py" byte-region-manifest "$KIT" "$R/local-array/project.json" "$T/standard.json"
    python3 -B "$R/c_research_entry_v2.py" array-ref-read-manifest "$KIT" "$R/rejected-array-ref/project.json" "$T/array-direct"
    python3 -B "$R/c_research_entry_v2.py" pure-record-manifest "$KIT" "$R/pure-record/src/project.json" Pure.Record 1 "$T/record"

## 本次实际委托 smoke

实际重新运行两条新路线真实 compiler+checker：
- direct array_ref 新源码、图、map、compiler evidence raw AST/SSA 与原成功研究输出逐字节相同，wire SHA45ee0ff9cd1593aadb3eff7d3d27453b0ec16a51180d77937a33427c1e76800c；
- pure record 新 standard.json 与原成功文件逐字相同（raw SHA10adb071ead2f2e908ea758a5267c20aaf90c89073e47a89a91778125c92f166），实际字段身份/offset/record size/align保持，原正式预检 checked IR f505bd6b616195406693b9abc90f08d17b76d5843a438cc180efbcba71e9df69、非 business acceptance；
- 两 delegate 的真实 signed index/错误字段反例仍拒，无图；原 byte-region-manifest raw C 仍原 E_INPUT。交换两 manifest schema 或未知 route 在调用前拒绝。

首次 record smoke 在公开推送前使用实际同一SHA原创候选文件；公开4fd7a6e后另以普通CLI参数、精确公开候选源码和正式公开的 pure-record/src/project.json 重新真实编译/核验，标准源与首次逐字完全相同、IR f505bd6b…，无测试路径覆盖。array smoke 始终使用精确公开源码/正常委托参数，其正常CLI交叉manifest也已真实拒。CLI只读取同一目录中的精确候选，无提供覆盖路径的CLI。已在之前单项实验完成实际运行/错域矩阵；本次只重复两真实 compiler/checker smoke，无重复四路线全测试，无正式注册或core改动。公开仅这个薄入口和本文，原各自语义候选、fixtures、测试照旧。

另见[实际纯 record 图修改→自然 C→真实再导入](PURE-RECORD-REVERSE.zh-CN.md)，仅固定已验证 fixture 与单表达式编辑，不是通用反向转换。

[可复用纯 record 的实际 manifest 重验和反向转换](PURE-RECORD-MANIFEST-REVERSE.zh-CN.md) 新增第二个独立结构体闭环，不信任 caller origin；限定同一已存在字段的单标量表达式编辑，当前仍属研究。


## 同一入口的反向路线

    python3 -B "$R/c_research_entry_v2.py" pure-record-manifest "$KIT" "$R/reusable-record/src/project.json" Box.Record 1 "$T/box-base"
    mkdir "$T/box-edit"
    python3 -B "$R/reusable-record/edit_box_demo.py" "$T/box-base/standard.json" "$T/box-base/origin.json" "$T/box-edit/standard.json"
    python3 -B "$R/c_research_entry_v2.py" pure-record-reverse-manifest "$KIT" "$R/reusable-record/src/project.json" Box.Record 1 "$T/box-base/standard.json" "$T/box-edit/standard.json" "$T/derived"

反向 CLI 无 caller-origin/自动推断/fallback，精确 child SHA06e834e19f1f8fec1e5a5f26350d9b5df36e6276557eb89f1cd414955d403b3f。显式 manifest schema、重复键、两个真实 regular 输入先由入口核对，实际源/图身份、类型/单字段限制、检查器与重新导入全由原 child 保留。

实际正常CLI以公开 Box 原源和已真实验证的新旧标准输入重新运行完整 GCC/libclang、原 checker、独立 IR 和 canonical reimport。由此新生成的四个 C项目成员及 research receipt 与此前真实成功逐字相同；新 canonical 标准 SHA17f783da8791acb42b0aca3f3132c21eef6234daceb627107591e99f6c9df862、独立 IR SHA93e8356c12aae2ae0a5cd0f22e17ce6aa9792a2a4931561dc6c54ec819eb7c0e。原 manifest 配旧 Pair base 实际重编后拒绝；错 manifest schema 当场拒绝；都未产生输出目录。旧四 route 在真实现有参数上的委托命令逐字一致，此轮没有重复其运行矩阵，也没有重复 Box 的1944实际执行。不是正式注册、任意C兼容或业务接受。

## 同一入口的混合宽度记录路线

    python3 -B "$R/c_research_entry_v2.py" mixed-record-manifest "$KIT" "$R/mixed-record/src/project.json" Mixed.Record 1 "$T/mixed"

[独立 C11 混合宽度记录研究](MIXED-RECORD.zh-CN.md) 真实保留 signed int32 / long64，严格同宽字段写读及显式 checked 宽化。精确 child SHA12f73766c2851fbf1dd6b2502d43f80b9998eeba78456468bf177d58a0ce4e20。显式普通CLI使用实际公开 Mixed source-set  fresh GCC14/libclang19/原checker，标准文件及 origin 与原成功逐字相同；标准SHA40d826d0175c3fba564b8efb2fd03e934546584d33985f8f2bd83e2c37a7f35c，独立IR SHA5cbf10ef8ec81d4f5c80bcac371bf74dd613dce43a2be76b2af7ba1d108d022a。错误 manifest schema 在入口拒绝；同 schema 纯 long Pair 经真实编译后被原 mixed child 拒绝，均未建输出目录。原五路实际参数委托argv逐字一致，未重复1296四路线执行。无自动推断或fallback，该前向路线不执行反向翻译；不支持任意C算术、i32窄化、正式注册或业务接受。

[混合宽度记录反向路线](MIXED-REVERSE-ENTRY.zh-CN.md)：第七显式入口已真实重新编译/检查/再导入，结果与上次实际成功逐字一致；错误 i64 替换拒绝，原六路委托 argv 不变。

第八 [独立 GNU89/ILP32 纯值入口](ILP32-ENTRY.zh-CN.md) 的精确 child 位于公开 V180 研究目录，真实普通CLI原和反向对象/图/IR与先前实证逐字相同，错误 GNU11/LP64 拒绝，原七路不变。未执行 i386 原生，不是 Linux/full C 正式兼容。
