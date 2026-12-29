# Bind.JSON.Validate@1 — 显式 JSON 输入结构校验

用于设置文件、表单和订单数组等普通输入。已有 Bind.JSON.Schema@1 提供严格解析、基础类型辨别和 JSON Pointer 转义；本包组合这些真实能力，让一组明确写出的规则检查多个字段并返回所有已检测问题，而不是为每个应用重写 JSON parser 或临时字段判断。没有新的底层规则、宿主导入、默认权限。不是通用 JSON Schema 规范的完整实现，也不是业务批准、类型自动推断或异常值自动修正。

## 普通接口

validate(text:text, rules:list<Rule>) -> Result<Validation,Fatal>

每条 Rule 是 {path:list<Step>, required:bool, check:Check}。Step 和 Check 是普通 typed sum，命名 JSON 参数采用 {"case":...,"value":...} 表示。

- path 从根 [] 开始，Field("key") 选择对象字段，Index(n) 选择明确数组元素（零基），Each(unit) 选择每个直接数组元素，然后继续下一个 Step。最长 8 steps；可组合。
- required=true：任何路径步骤缺失时报告该准确位置；false：缺失路径的那一支跳过。存在的 null 不是缺失。存在但错误容器类型，无论 required true/false 都报告 type。Each 对空数组零个元素，不凭空制造 required 错误；长度规则另写。
- Check.Type("any" | "null" | "bool" | "i64" | "text" | "array" | "object")；any 允许 parser 接受的任意值，但路径 required 仍有效。
- Check.I64Range({min,max})：包含边界，不把 bool/字符串转成整数。
- Check.TextBytes({min,max})：UTF-8 byte 长度，包含边界；不是 Unicode 字符数或 grapheme 数。
- Check.ArrayLength({min,max})：数组项计数。
- Check.ObjectKeys(list<text>)：仅允许明确给出的直接字段，报告未知字段，空列表允许空对象；必填键用另外的 Field required 规则声明。
- Check.TextOneOf(list<text>)：区分大小写、逐值精确比较，不做字符串归一化；非空列表。选择项重复属于配置错误。
- 所有规则预验证；非法约束配置返回 Fatal.Rule（规则索引和路径 step 索引，-1 为整个 check），不从数据猜规则，不接受未知类型字串。

结果：外层 Error 代表无法完成校验（Fatal.Decode / Rule / Limit）。外层 Ok 内的 Valid 返回同一个解析得到的动态值，不自动改值、不转业务类型；Invalid 返回明确问题列表，不返回部分可用值。每条 Issue 含零基 rule、实际 JSON Pointer path、kind、expected、actual、detail。规则顺序及数组顺序确定；对象未知键按现有 JSON 对象键序处理。JSON Pointer 使用已有 field_path/index_path，根为空串，/ 和 ~ 按原既有规则转义，例如名为 a/b~c 的键路径为 /a~1b~0c。JSON 解析失败原 parser_location 字节位置、原错误 code/说明不重写。重复对象键、非整数 JSON 数字、超 i64、非法 Unicode surrogate 均由同一个旧严格 parser 拒绝；仅支持该 parser 的整数 JSON 子集，不是浮点 JSON 通用实现。enum 错误遇到超过 256 bytes 的长文本不复制全文，actual 为其 byte 长度说明，detail 为 omitted_long_text。

边界：JSON 32768 bytes、64 rules、每条最多 8 path steps、Field/choice/object key 256 bytes、Index 0..32768、choice 64、每次 Each 或 ObjectKeys 最多 128 项、路径 frontier 128、结果 issues 128、累计逻辑 work 8192（访问路径、展开边和终端检查计数；VM 指令 budget 仍另行有效）。超限返回明确 Fatal.Limit，actual/limit，不发部分结果或冒称完成。旧 parser/runtime 自身的资源边界也仍有效。验证只处理显式传入的 text/rules，不读文件、不发请求。

## 示例：设置、订单与表单

三个真正的普通 Bind 示例，分别检查已明确写在源图中的约束。settings 检查 name、port 必填、可选字段类型/枚举与 tags 每项；orders 检查订单号、items 数量及每行 sku/qty/price；form 检查嵌套联系人、固定数组两个答案、同意字段、JSON Pointer 转义键。它们复用同一个 validator，无业务宿主。示例不是用户真实业务数据或批准。

准备一个明确本地 library 目录，在其中使用本包及旧原始 Bind.JSON.Schema@1（canonical SHA c2df5d90e963e2262115763d9ccce377fc05edde3626c3e2a13ddb48dca62255）各一份，后者在已有安装 bind-v46-stdlib-json-schema/library 下。以下不下载、不发宿主权限。

    BIND=/path/to/install/bind
    LIB=/path/to/your/local/library
    DEMO=/path/to/install/bind-v98-stdlib-json-validate/demo
    "$BIND" package-lock --package "$DEMO/settings.json" --package-entry run --library-dir "$LIB" --output /tmp/new-settings.lock.json
    "$BIND" run --package "$DEMO/settings.json" --package-entry run --library-dir "$LIB" --library-lock /tmp/new-settings.lock.json --language-profile pure-typed-exits-v37 --args '{"text":"{\"name\":\"demo\",\"port\":8080}"}' --budget 50000000

故意输入 {"text":"{\"name\":\"\",\"port\":0,\"verbose\":null}"} 时，普通程序返回 Invalid、具体 /name、/port、/verbose 三条错误。直接通用入口可把明确规则作为业务参数，示例：

    {"text":"{\"port\":0}","rules":[{"path":[{"case":"Field","value":"port"}],"required":true,"check":{"case":"I64Range","value":{"min":1,"max":65535}}}]}

以本库文件为 package、validate 为 package entry、demo/validate.lock.json 为相应旧依赖锁即可。无自动猜测输入 schema。规则是普通类型化程序数据，静态示例中 Rule、Step 和 Check 都是普通 graph 对象与独立类型，不把另一份文本当执行源码。

## 真实范围

55 个通用规则用例、15 设置、14 订单、12 表单、3 紧邻上界正例，全部由独立 Python strict decode/显式规则参考与实际 source、独立 checked IR、Linux AMD64 原生一致复核。原生四个入口都是真 ELF，纯无 host。独立合成设置业务原批准13例经实际工作区 Gate 与原生执行；同型 required true→false 候选预览成功，原独立业务 Gate E_VALIDATOR 拒绝，旧 head 不变；这不是用户生产业务批准。旧原 Schema 错误完整字段用原 source/IR 4 个独立实际回归，旧包及语义不改。
