# 有限的同源 URL 相对引用解析（纯文本）

Bind.Url.Reference@1::resolve(base,reference) 解决文档、资源链接和 Web 应用里相对路径、根路径、查询和片段引用的日常文本拼接。使用原普通 Bind.Url@1 的严格 HTTP(S) 绝对 URL parser/formatter 和其明确 Percent 依赖。仅允许相对路径、单 slash 根路径、query-only、fragment-only 和空引用。保持旧 base scheme/authority；不接受任何 scheme 或 authority reference，包括相同来源的显式绝对引用和开头 //。不解析 DNS、重定向、浏览器地址、文件路径，不访问网络或系统，不授予真实主机访问能力。它不是 SSRF/浏览器/服务器路由沙箱，不负责目的端如何进一步解码。

有限规则：
- 原 base 必须由现有严格 parser 接受；base path 要求本来就是规范路径（无字面 dot/parent、重复 slash、编码 dot segment 等）；允许原 parser 接受的空 path。
- 非空相对 path 按 base 所在目录合并；字面 . / .. 规范化并保留合适的最后 slash；越出根拒绝而非擅自钳位。任意重复 slash 拒绝。整个 path segment 以 %2e / %2E 混合字面 dot 组成 . / .. 时拒绝，不解码并重新解释路径。
- 空 path 继承 base path；有显式 query 则替换（空 query 也保留 ?），否则仅在空 path 时继承原 query；非空 path 未有 query 则不继承。fragment 总是来自本次 reference，未声明则删除（空 reference 也删除旧 fragment）。
- 原严格 ASCII parser 拒绝非法 raw 字节、空白、非ASCII原文、backslash、非法 percent、非法 URL authority。此新层另外拒 percent 编码控制字节和 backslash；正常 %2F、%3F、%23 等保留原始字面编码/大小写，允许合法 %E4... 字节序列，不做 Unicode/保留字符解码，也不承诺任意后端 URL 语义。若业务需要更严格路径白名单，另写独立规则；没有网络行为。
- base、reference、输出各≤4096 UTF8字节；路径最多64个非空 segment，每个≤512字节。旧 parser/formatter 拒绝时报告 typed Error(kind,offset)，旧语法阶段概括 base_url / reference_url / output_url_or_bytes（-1表示此阶段无公开局部偏移）；新增规则错误有对应扫描位置（base/reference 原字符串或合并 path，按错误种类）。容量超限及任何歧义拒绝，不猜结果。不是完整 RFC3986 通用解析。

Example.DocumentLinkReview@1::review(base,references) 显式批量有限审阅，最多32条引用，重复 base+引用字符字节预算16384，输出每条原 reference 与独立 Result、resolved_count/refused_count；不能把拒绝项或空批次当作有效 URL/业务批准。合成文档24条链接含 ../、query、fragment、编码保留、重复、明确跨源错误等，真实独立参考验证结果。结果仅文本，不执行跳转或下载。

开发候选使用原已存在的精确 V37 typed source 引擎，因原 Url@1 内有 break（旧 Bare direct default 确有 E_OP；当前真实 ordinary project library plan Bind.Url@1 --entry parse 已使用原 V37 exact pin 成功）。这不是新增语言版本或放宽原核：显式已有 --language-profile pure-typed-exits-v37 的 bind check/run --package examples/Example.DocumentLinkReview@1.json --package-entry review --library-dir DIR --library-lock examples/review.lock.json，run加 --args-file examples/example.args.json；DIR含原 Url1、Percent1 和新增 Reference1，原锁精确。待新库正式安装后用现有 project library find 'Url.Reference'、inspect ... --export resolve、plan ... --entry resolve 查询实际支持（尚待正式 current 复验）。真实直接61、组合9的 source/独立 IR 值与 ticks 一致；暂无新增原生或业务 Gate。
