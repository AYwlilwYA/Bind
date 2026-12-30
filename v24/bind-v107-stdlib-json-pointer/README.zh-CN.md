# 普通 JSON Pointer 文本型路径（只读）
Bind.JSON.Pointer@1 是普通纯库，明确依赖已有 Bind.JSON.Schema@1 与 Bind.Std@9，不新造 JSON 解析器。处理调用者提供的 JSON 文本，不读文件/环境/网络、不修改原数据，不赋予权限。JSON Pointer（RFC6901 的文本形式）以空字符串表示根，以斜杠分隔 token，~0 代表 ~，~1 代表 /；其它 ~ 转义拒绝。保留空 token、UTF8 和原精确键，不做 URI/百分号解码、片段形式、大小写/Unicode规范化、通配符、查询语言、JSON Patch或更新。

- tokens(pointer) → Result<List<text>,Error>：独立严格拆解 token。
- select(text,pointer) → Result<{kind:text,json:text},Error>：通过原严格解析器找出一个值，以原标准 JSON 编码返回文本及实际类型（object/array/text/i64/bool/null）。对象键始终按字符串精确匹配，包括数字形状的键。数组索引必须是0或非零ASCII数字开头的整数，不接受前导零、符号、空索引、'-'。索引表示最大2147483647；超过明确 index_range，合法但不存在为 missing_index。
- select_many(text,pointers) → Result<List<Result<{kind,json},Error>>,Error>：先校验明确资源边界，原 JSON 文档解析一次（现有 checked IR 的唯一 parse 调用在 batch 循环之前），同一只读值逐项查询，保持请求顺序和重复。单项坏路径、缺项或类型问题作为单项 typed Error，不让其它真实项丢失；文档解析失败和全局资源边界错误为外层 Error。原编码返回 canonical JSON，不保留旧 JSON 文本的排版；null 是存在的值，与缺失不同。原严格解析器支持范围保持：不扩展任意浮点数或超 i64 整数，不容许重复对象键。

真实边界：文档输入16384 UTF8字节、pointer 1024字节、最多16 token、每个解码 token256 UTF8字节、batch最多32项。实际测试边界及下一位拒绝；错误 {kind,step,token}，step 是从0开始的 token 序号或全局错误0，token 是发生错误的明确 token（某些全局/转义错误为空）。字节边界与 Unicode scalar 数不同。仍受原运行预算与严格解析器限制，不能保证任意边界形状都在某固定时间内完成。

Example.ServiceJSONProjection@1 是合成配置查看：固定检查 /service/host(text)、/service/port(i64)、/service/enabled(bool)、/storage/mode(text)、/features/0(text)，逐项显示预期类型、实际 Result、matches。它不猜缺失字段、不填默认、更不自动执行服务或授权修改；matches 仅类型匹配，不是生产 schema/业务审阅。example.args.json 为明确文本，example.expected.json 为独立期待。

已实际 source VM 和独立 checked IR 共64例（tokens21，select30，select_many7，应用6），值与步数一致：空root、空键、编码转义、~01顺序、Unicode、数组严格索引、重复键/浮点/超i64解析拒绝、document16384/16385、token256/257、pointer1024/1025、16/17 token、32/33 batch、混合缺字段/错误类型。原 batch checked IR 的唯一 parse 调用不在循环，实际 mixed/32项执行通过；未声称计时性能优势。独立 Python JSON 标准库参考只生成期望，不参与 Bind 执行。当前 source/IR，不主张新原生/Gate或正式目录复验。
