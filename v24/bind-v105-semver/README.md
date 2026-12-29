# Bind.Version.SemVer@1（普通 Bind 0.1 纯库）

仓库或应用需要判断版本先后、展示版本标签或明确的兼容区间时，不能直接比较整个字符串（例如 1.0.0-rc.11 应晚于 rc.2），也不能丢失构建标签。这里是有容量上限的 SemVer 2.0 语法及优先级比较；不承诺 npm、Cargo、Maven 或其他包管理器的 range dialect，不改变 package lock 的 exact coordinate/SHA256 授权或安装规则。

- parse(text) -> Result<Version,Error>：严格 ASCII 的 major.minor.patch[-prerelease][+build]。数字保留为规范十进制文本，不强行转 i64；Version {major:text,minor:text,patch:text,prerelease:list<text>,build:list<text>}。core 与纯数字 prerelease 标识符禁止前导零，build 可有前导零；不接受 v 前缀、缺失字段、空标识符、空格/非ASCII。允许标识符中的 ASCII 字母、数字、连字符。
- format(version) -> Result<text,Error>：检查字段容量，构造 canonical 版本文本，用同一 parser 重新确认结构完全一致；不允许在一个字段里注入分隔符后偷偷改变标识符数量。正确输入保存整个 build metadata 和每个原始标识符。
- compare(left,right) -> Result<i64,CompareError>：-1 / 0 / 1。core 数字按数值，build 不参与 precedence；release 晚于 prerelease；prerelease 由点分标识符序列逐项比较，数字早于非数字，数字按数值、其他 ASCII 字典序，相同前缀短序列在前。两个 build 不同的标签可以 precedence 相同，**不是同一 package 字节或相同身份**。
- between(version,lower,upper,include_lower,include_upper) -> Result<bool,CompareError>：调用者显式给两界和含边界规则；反向界拒。只按 SemVer precedence 比较，范围是否包含 prerelease 由给定界产生，例如 [2.1.0,3.0.0) 包含 3.0.0-beta（若业务不允许 prerelease，应独立明确规则，不从其他包管理器猜）。

限制：所有版本文本最多512 UTF-8 bytes（合法版本仅 ASCII），每标识符最多64 bytes，prerelease 和 build 各最多32个。SemVer本身并无这些数字上限，这是普通库明确受限范围。格式化中超出总文本上限时返回首次跨越阈值的已扫描前缀长度；无截断结果。Error: Syntax(offset,reason)，Limit(kind,actual,limit)，Structure；CompareError: Operand(side,error), Range。offset 为零基 UTF-8 字节位置。纯 graph，未新增核心 primitive/provider/权限，不下载包、不自动择版本、不修改 package lock。

示例：检查现有用户明确输入的版本是否落在示例声明 [2.1.0,3.0.0)：

    bind run --package examples/compatibility.json --package-entry run \
      --library-dir library --library-lock examples/compatibility.lock.json \
      --language-profile pure-typed-exits-v37 --args '{"version":"2.5.0+local"}'

返回 Ok true；这只是通过一个独立版本判断，绝不批准安装或升级。另有 release 比较、tag 解析样例。库自身零依赖。
