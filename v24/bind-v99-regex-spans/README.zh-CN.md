# Bind.Regex@2 — 现有正则语法的查找、替换、分割

新标准库版本，同一 Bind 0.1 语言，无宿主调用、默认权限或新增底层语义。原 Bind.Regex@1 的源文件、包身份和版本锁保持原样；旧代码锁定 @1 不自动升级。@2 复用原 ASCII parser、字符类/atom 匹配和原工作量边界，增加同一组原语组合出来的完整匹配区间及常用字符串操作。没有通用正则捕获组、反向引用、分组、选择、懒惰量词、lookaround、重复花括号或 Unicode regex 扩展。

## API

原有 search(pattern,text,work_limit) -> Result<bool,Error> 和 fullmatch(...) 保持原值/错误语义。新：

- find(pattern,text,work_limit) -> Result<Option<Span>,Error>，最左第一个匹配，None 表示没有。
- find_all(pattern,text,work_limit,match_limit) -> Result<list<Span>,Error>，不重叠、按输入顺序。
- replace_all(pattern,text,replacement,work_limit,match_limit) -> Result<{text:text,count:i64},Error>，替换全部匹配，返回结果和实际数量，replacement 是纯字面文字。
- split(pattern,text,work_limit,match_limit) -> Result<list<text>,Error>，只移除匹配的分隔符，保留边缘/连续分隔符产生的空字段。

Span = {start:i64,end:i64,text:text}。start,end 是零基 ASCII byte 偏移，end 不含在内，start==end 是零宽匹配。原模式/待匹配文本仅 ASCII（0..127，NUL 等有效控制字节可作为原始文字）；不猜测 Unicode 字符语义。replacement 可为任意合法 UTF-8 文字（包含中文），反斜线和模板字样如字面 \1 保留，不执行任何替换模板或捕获插值。

原有字符语法包括字面、点（不匹配 LF）、范围/否定字符类、已支持的 ASCII \d/\w/\s、已支持的转义、单atom 0/1、0+、1+ 的贪婪量词、首位 ^ 与末位 $。既有 $ 的语义包含输入末尾或最终 LF 前的位置；没有 multiline 模式。空 pattern 合法。最左优先，原量词按贪婪匹配；零宽命中后推进一个 ASCII byte 边界，非空命中后从结束边界继续（该边界可以有后续合法零宽命中）。使用一次反向滚动 DP 计算每一位置的贪婪选择结束点，然后线性扫描，不为每个潜在位置重解析、不进行递归回溯。

原边界：pattern 128 bytes、text 256 bytes、64 atoms，work_limit 1..32768。共用旧逻辑 DP 估计为 (N+1) × (1+ Σ(1+range_count))；工作量不等于 VM 指令 tick，调用时另有正常 budget。find_all/replace_all/split 的 match_limit 必须 1..257，是完整结果硬上限（不是只返回前 N 项）；更多匹配返回 Limit(matches,...)，不改成静默截断。find 专门返回首个，无需执行后续搜索。replacement 最大 4096 UTF8 bytes，replace_all 结果最大 4096 bytes，在构造之前精确检查。split 最多 258 个片段。无指数回溯，资源有限；旧 parser 的明确 Syntax/Unsupported/Limit 错误保留，不猜未支持语法。

## 普通操作

    BIND=/path/to/install/bind
    LIB=/path/to/install/bind-v99-regex-spans/library
    DEMO=/path/to/install/bind-v99-regex-spans/demo
    "$BIND" package-lock --package "$LIB/Bind.Regex@2.json" --package-entry replace_all --library-dir "$LIB" --output /tmp/new-regex.lock.json
    "$BIND" run --package "$LIB/Bind.Regex@2.json" --package-entry replace_all --library-dir "$LIB" --library-lock /tmp/new-regex.lock.json --language-profile pure-typed-exits-v37 --args '{"pattern":"ID=[0-9]+","text":"INFO ID=12 x ID=3","replacement":"ID=***","work_limit":32768,"match_limit":64}' --budget 50000000

返回 Ok {text:"INFO ID=*** x ID=***",count:2}。其他三个示例可按同一普通 package-lock/run 工作流使用：
- redact.json：只把明确 ID=数字的独立合成日志标记替换成 ID=***，不宣称可识别所有秘密或生产日志脱敏。
- fields.json：用逗号/分号及其后空白分割普通文本字段，不冒称 CSV parser（现有 CSV 专门库）。
- extract.json：查找 REF-两位大写字母及数字标记的真实匹配位置，用于普通工作记录定位；不是正则捕获组。

## 真实验证

179 个新用例（90 find_all、19 find、23 replace_all、18 split、10 redact、10 fields、9 extract）由独立 Python re ASCII 在完全等价的语法范围内和显式错误/容量参考与实际 source、独立 checked IR、原生 Linux AMD64 ELF 三路一致验证。包括零宽/最终 LF、字符类、literal backslash、UTF8 replacement、4096 output、257 matches、原工作量正负边界。旧 @1 search/fullmatch 230 个原用例：真实旧 source+IR 与新 source+IR+native 五路值/完整类型化错误完全相等。新 @2 共用 preflight 和成本函数后相比旧指令数中位增加 22 ticks、最大 27 ticks，原工作量界不变；不冒称零成本。独立合成 redact 原业务 Gate10/native10 通过，稳定同长同类型 replacement ID=***→ID=??? 候选原 Gate E_VALIDATOR 拒，旧 head byte exact 不变。这个批准不是用户的真实生产日志审批。
