# 普通值任务：独立检查新数据与安全生成报告（源码研究版）

这不是另一门语言，也没有增加核心、执行引擎或工程模式。应用和独立检查器都仍然使用 **Bind 0.1**。这三个外围源码文件只负责把你明确选择的文件和结构化参数送入原本已经检查的 Bind 程序，核对两种真实执行的完整结果，并在允许时独占保存新报告。业务计算、需求与规则仍由 Bind 程序承担。

在任何原 V145 CLI 命令之前，先设置 `export PYTHONDONTWRITEBYTECODE=1`（包括下面的 plan、原返回的 start_command 和普通 run），避免在精确安装目录产生字节码缓存。若安装已经出现额外缓存，不要盲目删文件；使用经过精确校验的干净安装，或单独核验后修复缓存。

普通纯值程序不需要独立运行时验证时，继续使用原来的 `bind project run --pin ... --args-text ...` 即可。这个研究工具适用于每次换新数据仍需独立核验结果的场合；不是已安装的 `bind project job` 命令。

## 一、准备两个普通工程

- 应用工程：负责真正的计算。
- 独立检查工程：根据另行编写的需求，接收相同的原始输入和应用的完整结果，返回布尔值。它必须独立编写，不能只返回 true。

两者分别用原来的真实 Gate 验证并生成各自当前的 `workspace.json`、`pin.json`。独立检查器的原 Gate 必须包含正确结果返回 true 和错误结果返回 false 的真实样例。你必须阅读完整源码、政策和需求，并审核其适用性，不能把 Gate 通过、一个哈希或另一个人的判断当作普遍正确性的证明。

本研究工具使用精确 V145 Linux x86-64 scoped toolkit 的原普通 locked 工程（包括合法空依赖锁）。如果你从可读 Bind 文本开始建工程，可在该工程目录中使用原命令：

```sh
export PYTHONDONTWRITEBYTECODE=1
bind project plan --text-source main.bind --rules-text rules.bind \
  --text-package App.Example --text-entry main --review review.json \
  --library-lock library.lock.json --library-dir libraries
```

读完完整独立规则，再有意执行原命令实际给出的 `start_command`，它会用已审核的原规则创建新工程。两个工程分别审阅、启动；程序名和入口换成自己的。对零依赖工程，可在空的 `libraries/` 目录旁创建真正的空依赖锁：

```json
{"packages":[],"schema":"bind-library-lock-v1"}
```

显式提供这一对参数形成原 locked 权威，而不是手改已经存在的工程配置或迁移旧 Pin。若依赖库非空，使用通过现有工具准备的确切库锁与本地库目录。更多语言入门请先阅读 V145 的原有入门文档；这里不改变其语言语法。

## 二、写一个简单的任务定义

假设你的应用入口 `report` 接收字节列表 `readings` 和整数阈值 `limit`，返回闭合的 `Ok` / `Error` 结果；独立检查器收取 `raw_readings`、`limit`、`answer`，返回 `bool`。下面是说明用接口，不是随包预批准的独立程序。

把 `job.bind` 放在任务目录（该目录中有 app、check、inputs、reports 等独立子目录）。

```bind
application("app/workspace.json", "app/pin.json")
validator("check/workspace.json", "check/pin.json")
file_input("readings", check_port="raw_readings", directory="inputs")
value_input("limit", check_port="limit")
result(check_port="answer", emit="new-json-on-ok", directory="reports")
requirement("requirements.md")
bounds(input_bytes_per_file=4096)
```

路径相对于任务定义所在目录。应用和检查工程的参数使用实际 ABI 名称，不用手写 PortID、图 JSON 或猜测接口身份。文件只作为原始字节列表传入，CSV、JSON 或文本业务解释由 Bind 程序决定。

多个文件就是多行 `file_input`。没有文件的任务只声明 `value_input`；需要返回普通值而不是生成文件时，用 `emit="value"` 并省略报告目录。输入文件须分别明确选择，输入/报告与工程权威目录分离。大小上限只允许降低。

## 三、审核一次

三段 Python 源码放在干净独立目录；使用精确原 V145 scoped toolkit、可信 Linux 本地系统解释器。工具要求隔离、无 site、无字节码缓存、无自定义临时目录或动态加载器环境。示例：

```sh
( set -C; env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 /usr/bin/python3 -I -S -B /path/to/job_service.py review \
  --kit /absolute/path/to/V145/kit --definition job.bind > job.review.json )
```

只读 review 不执行应用或验证器业务，不产生报告，不批准。正常结果是 `ok:true`、`status:"review_only"`。它核对两份当前 Pin、完整先前独立 Gate、实际检查器和稳定端口、要求文件及明确定义的目录。

**检查两份实际源码、完整原规则、独立需求和审核结果。** 确认其适用后，将候选合同独占保存为新文件：

```sh
python3 -I -S -B - <<'PY'
import json
with open('job.review.json', encoding='utf-8') as f:
    r = json.load(f)
assert r.get('ok') is True and r.get('status') == 'review_only'
assert r.get('approval_granted') is False
with open('job.contract.json', 'x', encoding='utf-8') as f:
    json.dump(r['contract'], f, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    f.write('\n')
print(r['contract_sha256'])
PY
```

这一步只是保存候选合同，不表示接受。不要使用别人的摘要来批准自己的业务。只有你对精确规则、当前程序和允许的目录作了独立明确审核，才能在运行命令中传同一个审核摘要并显式接受。

## 四、用新数据运行

在 `values.bind` 写：
```bind
args(limit=80)
```

```sh
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 /usr/bin/python3 -I -S -B /path/to/job_service.py run \
  --kit /absolute/path/to/V145/kit --definition job.bind \
  --contract job.contract.json --approved-contract-sha256 '<审核生成的摘要>' \
  --accept-independent-review --file readings=inputs/today.txt \
  --args-text values.bind --output reports/today.json
```

每次运行不要求新数据已被列入旧有限 Gate 样例，也不需要重新批准同一规则。应用和独立检查器分别执行真实原始路径与独立 checked IR；完整返回值和步数各自一致，独立检查器实际返回 true 后，才可以进入约定输出阶段。

可以沿用完全相同的已审核摘要处理后续新合法输入，但程序、原规则、Pin 或库锁发生变化时，必须经现有 Gate/CAS 或适用的新工程接纳路径产生当前已接受权威，再明确审核新合同；仅独立需求、任务声明或授权路径/目录身份变化时，若程序与原规则没有变化，只需重新审核合同，不需要无故改 Gate。SQLite 只读连接附属文件的物理身份若变化也可能安全拒绝；不得手工删除日志或伪造旧批准。

多个文件重复 `--file PORT=PATH`。没有普通值参数则省略 `--args-text`。纯值任务使用结构化参数文件，例如：

```bind
args(budget={"total_ms":500,"reserve_ms":100},work={"unit_cost_ms":120,"requested_tasks":5},allow_partial=True)
```

其中名称和类型必须对应实际已检查程序。纯值模式不传 `--file` 或 `--output`，从正常回执取 `value`。

## 五、看结果，不盲目重试

- `published` 且 `published:true`：新文件已经独占发布并核对字节；保存完整 typed Ok JSON，加一个换行。
- `VALIDATED_ERROR_NO_REPORT`：独立检查器认可这一 typed Error，只返回诊断，无报告。
- `VALIDATED_VALUE`：已独立核对的完整普通值，回执中直接返回，无文件。
- 其他拒绝、超时、两种执行不一致、旧 Pin、输入变更或独立检查失败不产生正常报告。

目标文件不得覆盖。若进程中止、终端没收到完整回执，或发布后核对失效，先查指定目标文件与真实回执；发布状态可能未确认，不能盲目重试、删除或覆盖。独占文件发布不是分布式数据库事务。

## 六、实际边界

原 V37 纯普通 locked 当前权威；闭合 i64、bool、text、unit、list、record、sum 在原 checker 实际支持的范围内。最多 8 文件，默认每文件16KiB、总量128KiB，报告256KiB、值文本1MiB；原核心1,500万步／120秒限制不变。不支持自动授予宿主/网络/DB访问、任意历史 Store、强行迁移、任意目标语言或所有输入语义的证明，也不是对恶意系统的 OS 沙箱。

独立复核的实际研究结果：单文件延迟统计加标量阈值，应用原 Gate18、独立验证器原 Gate28 实际通过；一次审核后换6组未出现过的新合成输入，三个完整报告正确，两个业务 Error 无报告，一个超上限由外部文件边界拒绝，未进入应用/检查器运行。零文件的结构化预算计算也已实际通过应用 Gate17 和独立验证器 Gate27；一次审核后6组未见的 Record/Bool 输入得到完整普通 Record 值，其中包括状态选择、i64 边界及经独立认可的非法输入结果，不产生报告。这两个场景都使用相同的外围源码和同一语言标准，没有生产数据，也没有证明任意数据的业务规则完整性。 另有五项真实前置拒绝对照：缺少明确接受合同、错误合同摘要、整数冒充布尔值、目标已存在、输入不在指定角色目录。均在应用和检查器业务执行前拒绝（可能仍进行静态权威检查），未生成新文件或覆盖既有报告；不代表任意路径攻击或并发环境已验证。

## 七、升级空间提示

V136 → V142 → V143 → V144 → V145 四段 checkpoint 压缩包下载合计约27 MB；每段都会构造新的完整安装目录，不是原地覆盖或硬链接。若保留四个中间/目标安装，预留几 GB 磁盘空间。请按相应版本发布说明中的**精确基线、包哈希与目标路径**操作。先运行对应 helper 的 `apply --base … --archive … --update-sha256 … --target … --verify-only` 查看完整目标字节 `target_bytes`，再去掉 `--verify-only` 应用；每一步校验其真实目标。不能只根据目录名或启动器哈希判断基线。不要为了新版本删掉能工作的旧工程。
