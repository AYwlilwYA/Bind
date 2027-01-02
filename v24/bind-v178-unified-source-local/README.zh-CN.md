# Bind 统一公开本机开发工具：一套 CLI，不再切换三套版本

程序主体是经过类型检查的活体图。开发者或 AI 查询当前稳定节点、端口和调用关系，再依据独立业务规则预览和小提交。库来源验证、业务规则接受、程序版本、宿主权限不是同一件事。

本页统一了三个已实际公开复验的源码功能：跨模块参数显示名称修改、完整分支组合探索、跨核心纯源码接收。仍使用 Bind 0.1 原稳定底层和原 97 个核心构建输入；没有新增用户可选 profile 或授权。下文所称统一 CLI 是**公开源码本机开发路径**，不是新的正式安装包，也不是完整语言任意工程的证明。

## 1. 只选一套工具

统一源码投影器以真实公开 V177 的 515 文件投影为唯一基底，精确叠加 7 个现有文件，最终仍为 515 文件。它核验旧/新源码哈希、模式、公开 Git 对象和原公共库，不生成正式安装清单，不授予权限。 已从真实公开 Git 提交 `cd41da9816d1105ad9183d88aa2b7d6a711685a1` 全新独立投影，逐字节核验 515 个源文件及原 97 个实际核心构建输入，真实重跑 219 次工具操作（含正式归档生产与本机接收的不同 Core），另 3 次原正式归档发现、4 次独立本机 Core 检查或翻译及原 Studio 只读构造器。原五包 118 定义母图的 36 次完整回归在字节完全相同的统一候选上已实际通过，本次公开重投影未重复整套大图测试。

在已经得到真实本机构建证明且有精确 V177 投影的情况下：

```bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
# REPO 为完整公开 Git 克隆；V177 为实际公开 V177 投影。
# V178 为尚不存在的新目录；ATT 为自己真实本机构建的 attestation.json。
PUBLISHED_V178_COMMIT=cd41da9816d1105ad9183d88aa2b7d6a711685a1
python3 -I -S -B "$REPO/v24/bind-v178-unified-source-local/projector.py" \
  --checkout "$REPO" --base-projection "$V177" \
  --overlay-commit "$PUBLISHED_V178_COMMIT" --directory "$V178"
export BIND="$V178/source/bind-public-cli-release-v169-next/bind"
export LIBRARY_DIR="$V178/work/libraries"
test -x "$BIND"; test -f "$ATT"
```

首次从公开仓库构建时，可以用仓库现有学习入口取得真实本机核心证明，但它当前仍使用较早的源码学习版本；一条命令自动取得本页统一CLI的入口正在复验。不要自行拼装核心证明。此投影仍依赖对应原实际核心证明，不能代替真实构建。下面所有本机操作均用同一个 BIND，无需分别切换到旧 V175、V176 或 V177。旧教程中的专属投影步骤跳过，只借用它们的业务示例和原规则。

## 2. 改图：查询、预览、审阅、提交

[实际私有参数名称修改教程](../bind-v175-private-port-display/README.zh-CN.md) 和 [实际每个调用点独立指定新增参数教程](../bind-v174-explicit-site-signature/README.zh-CN.md) 用同一份十模块仓库业务案例。使用本页 BIND 和 LIBRARY_DIR，正常建项目并接受独立规则；此后：

- 查询 `standard-ports`、`standard-refs` 得到当前 PortID 和实际调用表。
- `standard_port_display_rename_v1` 仅修改人读名称，例如 a → quantity。稳定 PortID、调用关系、原机器语义均保持不变，原 ABI 名 a 不被偷换。
- 若要实际新增参数，用已存在 `standard_signature_add_v1`，按每个调用点明确提供来源。例如三个调用分别使用本调用者形参、常量 1、另一个形参。统一复制旧形参也有原 recipe 路线。
- `standard_signature_delete_v1` 仅删除已核实未使用且满足原范围的私有端口。不能随意删除入口、库接口、仍被使用的参数。
- 对所有修改，先拿当前 Pin，实际预览，独立规则 Gate 通过后再显式提交；不是改文本文件或把程序输出反推成规则。

统一候选真实复验：参数显示改名 52 次 CLI 操作，原 16 条规则在两个修订中全通过；每个调用点新增参数 59 次、私有未用参数删除 46 次，分别两个修订各 16 条独立规则和 5 次保存后运行一致。另有原 typed local 四模块报价 8 条独立规则、8 次后续运行，两类不正确类型仍拒绝。 原五包、118 个定义、347 个端口的公开母编译器图也完整复验 36 次普通工具操作：实际 r1→r2→r3、12 次保存后运行，错误候选被独立 Gate 拒绝、过期 Pin 拒绝，显示顺序与稳定语句插入正常；原公开母源和规则不变。独立针对本次参数改名 r1/r2 的实际 Core 两次 check 和两次 translate 证实，29,816 字节 transport 和 88,803 字节 checked IR 逐字节相同。

## 3. 查找没走过的完整分支组合

[实际六模块报价案例及完整操作](../bind-v176-source-local-branch/README.zh-CN.md)，从该教程第二节开始，仍然只使用本页 BIND。准备好正常本机 APP 和当前 PIN 后：

```bash
"$BIND" project source-local branch --locator "$APP/locator.json" \
  --local-pin "$PIN" --output "$ROOT/branch-catalog" > "$ROOT/branch-catalog.json"
python3 -I -S -B "$REPO/v24/bind-v176-source-local-branch/examples/checkout/make-request.py" \
  "$ROOT/branch-catalog.json" "$ROOT/branch.request.json"
"$BIND" project source-local branch --locator "$APP/locator.json" \
  --local-pin "$PIN" --request-file "$ROOT/branch.request.json" \
  --searches 1 --output "$ROOT/branch-exploration" > "$ROOT/branch-exploration.json"
```

请求生成器只对应示例，有自己的明确业务参考，不从程序输出中猜预期。统一候选真实 9 次 CLI：原四条业务规则值 106/312/199/119；48 个模型类别中原实际 4、预测可达未执行 12、给定范围内已枚举公式 UNSAT 20、求解预算 UNKNOWN 12。32 次查询后实际找到输入返回 204、70 步，原图和独立 checked IR 完整一致。它增加了一个完整分支组合、零条新单分支边；新见证没有独立预期，保持 UNKNOWN 和未批准。程序图和权威未改。

只覆盖纯标量、无环、无宿主导入的 checked IR schema1 有界范围，超范围/证据不足明确拒绝或 UNKNOWN。不是任意循环、复杂对象和整个软件的全路径证明。

## 4. 别人的源码包如何接收

[真实跨核心源码包接收及两个业务项目](../bind-package-source-receive-research/README.zh-CN.md)，只有本机接收和本机后续使用步骤以本页 BIND 代替该文的 LOCAL。旧发布者的正式工具、核心和归档不能伪装成本机证明。

```bash
"$BIND" package-source-receive --archive "$ORIGIN" \
  --archive-sha256 "$TRUSTED_ORIGIN_SHA" \
  --attestation "$ATT" --attestation-sha256 "$TRUSTED_LOCAL_ATT_SHA" \
  --output "$ROOT/new-local.package.json" --receipt "$ROOT/new-local.origin.json"
```

命令只重新检查源码闭包及纯静态入口，创建独立新归档及来源记录。检查后仍须正常 `package-install`，明确新归档摘要和本机 Core 的真实路径/摘要。来源摘要不代表发布者签名，也不代表业务认可、运行、迁移或任意权限。已验证原跨核心旧 install 仍拒绝、同一坐标不同内容拒绝、重复输出拒绝，旧归档和旧规则不被覆盖。

统一候选通过原真实 37 次 package 接收/安装/项目流程，其中生产归档的正式 Core 与消费用的独立本机 Core 确实不同，两份业务程序各 4 条 Gate 规则和 5 次保存运行（含 128 行），原共享依赖 5 个确切坐标保持一致。另 3 次归档 catalog 发现/检查在真实原正式工具复验；**本机统一 CLI 的 `project library find/inspect` 仍需正式安装清单，实际返回 E_INPUT；不能作为源学习路径使用。** 不造清单绕过。

## 5. 诚实的工作台和安装边界

V177 源投影的旧工作台身份常量仍引用 V176 CLI，原构造器会拒绝。统一候选精确重绑至最终 CLI，原构造器真实只读初始化通过，未关闭原 hash guard。此处仅证明原工作台验证入口恢复，**没有宣称浏览器渲染、正式工作台／本机另行增量 GUI 或安装界面均已集成。**

原 core、GraphMove、类型语义、业务 Gate、CAS、旧库锁与原独立规则保持。所有测试都是独立新合成项目或公开自制示例；不会为自己的新见证自动增加业务规则或扩大真实项目权力。

用户日常只需记住统一 BIND、真实 ATT、当前项目 locator 和当前 Pin。用实际图接口找对象、预览小改动、根据独立业务目标接受；不要为了修改一条语句而整体重写文件。
