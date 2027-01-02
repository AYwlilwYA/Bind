# 用 Bind 读取分区配置（严格 INI 子集）

一个服务通常同时有开发、测试、正式等环境，每个环境下面有数据库、日志、接口等配置。与把整个文件当作一个字符串到处找不同，这个纯 Bind 库把配置变成“分区 → 键 → 文本”的两层 Map。先完整检查，再返回配置，重复设置、错误行不会悄悄覆盖已有值。

这是可显式锁定的独立源库 `Bind.Config.IniText@1`；**不是**完整 INI/TOML、现有正式安装目录的新增成员、宿主文件访问接口或通用安全策略。需要调用者先提供合法 UTF-8 文本，库不读磁盘、不访问网络、不展开环境变量、不解释任意命令。它不会把自己的解析结果当作业务规则的独立预期。

## 1. 先看懂输入

```ini
[dev.api]
endpoint = https://dev.example.invalid
timeout_ms = 500
use_cache = yes

[prod.api]
endpoint = https://prod.example.invalid
timeout_ms = 2000
fallback =
```

允许：

- 每个非空、非注释行必须是 `[分区名]` 或 `键=值`，键值必须在分区内。
- 分区名和键为 1–64 个 ASCII 字符：字母、数字、下划线、连字符、点。不区分语义前缀；**区分大小写**。不允许特殊的 `DEFAULT` 分区或同名分区再次出现，同一分区不能出现两次相同的键。
- 允许 LF 或 CRLF，也允许最后一行没有换行。空行以及以 `#` 或 `;` 开头的整行注释可以缩进；实际分区与键值行不得缩进，避免把续行误读成另一项配置。
- 键末尾和等号两侧、值首尾的 ASCII 空格或 Tab 被裁掉。值可以是空文本；不解释引号、反斜杠、`%`、`#`、`;`、第二个及之后的等号。它们在值里就是原样字符。UTF-8 的非 ASCII 文本允许出现在值里，不做 Unicode 归一化或 Unicode 空白裁剪。
- 输入开头的 UTF-8 BOM、孤立 CR、ASCII C0 控制字符（除 Tab 和行终止符）和 DEL 拒绝。不存在注释后的自动插值、转义、续行、自动类型转换或默认值继承。无效 UTF-8 字节不属于此 text API 的输入类型；需要先通过可信的文本/UTF-8 读取层。

有限输入：UTF-8 字节总量 ≤16,384，每行内容 ≤1,024 字节（不计 CRLF），物理行 ≤512（结尾换行不额外算一行），分区 ≤64。键名/分区名最多 64 字节。解析是字节扫描加有限 Map 更新，不保证在所有规模上常数时间或真正线性实际耗时；现有值型 Map 更新可能复制。没有流式、任意大文件的性能承诺。

## 2. 写一个查询程序

```python
use("Bind.Config.IniText@1::parse", "parse_ini")
use("Bind.Config.IniText@1::get", "lookup_ini")
```

完整、实际检查的查询程序见 `lookup.bind`；它先匹配 `parse_ini(text=text)` 的两个出口。

- `Ok`：配置完整解析成功，内部为 `map<map<text>>`；调用 `lookup_ini(sections=sections, section=section, key=key)`。
- `Error`：返回 `{kind, line, column}`，没有部分配置。例如重复键为 `duplicate_key`，行、列从 1 开始，列是 UTF-8 字节位置；非法名字和结构错误指向字段/行起点，不承诺定位每个非法字节。
- 查询成功时 `Some("")` 代表键存在且值为空；`None` 代表分区或键不存在，不能混淆。值均为文本，数字、布尔转换以及端口范围等业务验证应由应用显式完成。

JSON 外部表示保留 Bind 原 Map 类型和 `entries` 字段，不是把裸 JSON 对象当语言的 Map 类型。正式解析示例见 `parse.bind`；分别有对应独立规则和输入文件。

## 3. 从真实工具运行（适用于已安装且可运行的相容工具链）

以下命令应在这个示例目录的**副本**中运行，`BIND` 必须指向实际 CLI 可执行文件的绝对路径，而不是 Bash 的同名内建命令。源库不需要写入安装目录。使用现有普通显式库锁，不自行选 profile。

```sh
BIND=/absolute/path/to/toolkit/bind-public-cli-release-v169-next/bind
"$BIND" project plan --text-source parse.bind --rules-text parse.rules.bind \
  --library-dir library --library-lock lock.json \
  --text-package App.ConfigReview --review review.json
```

阅读计划和独立规则后，确认你同意的规则才执行工具返回的精确 `start_command`（含 `--accept-reviewed-rules`）。然后：

```sh
"$BIND" project run --pin pin.json --args-file medium.args.json
```

这个输入是实际验证用的虚构多环境服务配置：4 个环境、8 个服务、32 个分区、256 个键值；不含真实网络端点或凭据。查询版本使用新的目录/程序和 `lookup.bind`、`lookup.rules.bind`、`lookup.args.json`；不要覆盖已有程序数据库或规则。现有本机源码构建工作流还可使用实际已有独立 Core attestation：

```sh
"$BIND" project source-local plan --text-source lookup.bind \
  --rules-text lookup.rules.bind --library-dir library --attestation /absolute/path/attestation.json \
  --attestation-sha256 EXACT_ATTESTATION_SHA256 --review review.json --directory accepted
# 独立确认 review 和规则后，替换为真实返回的摘要：
"$BIND" project source-local start --review review.json --review-sha256 EXACT_REVIEW_SHA256 \
  --accept-reviewed-rules --directory accepted
"$BIND" project source-local run --locator accepted/locator.json \
  --local-pin accepted/pin.json --args-file lookup.args.json
```

该本机执行路径与正式安装的权限和 native 能力不同。不能借用此库声明已经正式收录、取得宿主访问许可或验证所有可能输入。两种实际工作流都需保留自己明确审查并批准的规则；不能因为解析成功就自动认定配置满足业务要求。

**实际范围：** 118 条实际命令、125 个独立核验输出通过；包含正式工程原 8 条独立规则与 32 次保存后运行，本机工程原 5 条独立规则与 8 次保存后运行，真实 32 分区/256 配置项和晚期重复错误。不是任意 INI 或任意负载的证明。
