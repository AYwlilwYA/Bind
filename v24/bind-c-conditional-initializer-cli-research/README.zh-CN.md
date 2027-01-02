# C→Bind→C：明确可选的条件初始化命令入口（源码研究）

[条件初始化研究](../bind-c-conditional-initializer-research/README.zh-CN.md) 的真实 Clang AST 适配器现在有一个独立、可重复使用的转换命令。它采用原公开 `translate-language` 的标准、profile、C 方言与 ABI 参数。**不是替换正式 CLI，也不安装或迁移任何旧工程。**

原 V175 的 C 结构化项目包装器已经提供真实直接 PortID 构造、标准预检和反向 Clang 重导入。这里保留这些真实操作，只在明确选择本研究入口时绑定已公开的新 C AST 模块。安装中的原 `direct_translation_candidate`、标准预检、核心与原发出文件操作不变。不增加语言原语或 profile，不把 C 文本当作程序图。原 V186 的正常 `translate-language` 命令对这个合法 C 条件初始化例仍会拒绝 E_C_SCOPE；不能假称正式入口已经升级。

## 1. 准备现有可信环境

要求与你实际取得的 V186 Linux x86-64 fresh 工具包相同的已核验 scope/formal/receipt，以及固定的 libclang 19。另有完整公开仓库（含条件初始化研究），GCC/UBSan 用于独立运行证明。本入口不下载安装任何东西。

从完整仓库根目录执行，使用自己的真实安装路径。先在仓库和安装目录之外准备一个自己控制的临时目录及新的输出目录。以下 PATH 只是示例变量，不要照搬不存在的路径：

```bash
INSTALL=/actual/verified/Bind-V186
SCRATCH=/actual/private/scratch
OUT=/actual/new/conversion
mkdir "$SCRATCH" "$OUT"

translate() {
  PYTHONDONTWRITEBYTECODE=1 python3 -I -S -B \
    v24/bind-c-conditional-initializer-cli-research/c-translate.py translate-language \
    --repo "$PWD" --install-root "$INSTALL" --scratch "$SCRATCH" \
    --standard bind-0.1 --profile c-lp64-structured-switch-project-v1 \
    --source-dialect c11 --source-abi lp64-signed-char "$@"
}
```

这个短函数只是可选临时 shell 函数；不会改变 PATH，也不会与 Bash 自带的 `bind` 命令混淆。入口验证精确安装哈希、原 direct-constructor 导入目录中全部 Python 源组件（拒绝未知 Python 缓存和额外源文件）、固定公开 AST 组件、以及原 C 包装器的研究增量。它只接受明确给出的根、输入和目标，不依赖全局路径猜测。换版本须审查并更新明确绑定，不降级检查。

## 2. C → 可读可检查的真实规范图

```bash
EXAMPLE="$PWD/v24/bind-c-conditional-initializer-research/examples"
translate --from c --to bind --source "$EXAMPLE/project.json" \
  --c-struct-namespace Billing.ConditionInit --entry settlement \
  --target-package Import.C.ConditionInit --target-version 1 \
  --output "$OUT/program.bind.json" > "$OUT/import-result.json"
```

原适配器根据独立锁定的 .h/.c 清单调用真实 Clang AST。实际安装中原 Bind 标准直接构造器产生 `direct-static-v1` 规范程序图、真实稳定 DefID/PortID 及有序调用边；实际原标准预检返回 `standard_source_checked_not_business_accepted`。输出 graph JSON 和配套 `.origin.json`，并给出实际 canonical identity map SHA、检查后的 IR SHA。它不是项目 Store，返回的 program.store_id 为 null，不是已接受 Pin。图、来源元数据和回执不能当作接受或修改真实业务的授权。

## 3. Bind → C

反向转换需要原始规范图、当前待投影的规范图（可与原图相同）、实际 origin 和 import 返回的 map 摘要。不要把 raw 文件哈希误当 map canonical SHA。示例原样反向转换：

```bash
MAP_SHA=$(python3 -I -S -B -c 'import json,sys; x=json.load(open(sys.argv[1])); assert x["ok"]; print(x["identity_map_sha256"])' "$OUT/import-result.json")
translate --from bind --to c \
  --source "$OUT/program.bind.json" --standard-base-source "$OUT/program.bind.json" \
  --identity-map "$OUT/program.bind.json.origin.json" --expect-map-sha256 "$MAP_SHA" \
  --output "$OUT/reversed"
```

仅在 exact 原来源、规范 direct registry、实际 standard checked source、条件初始化 scaffold 异常不可读取且正确绑定、独立真实 libclang 重导入图/身份都一致时发布新 C 文件。不会覆盖原 C 或旧输出。错误 map、base、来源标记或不支持的图变更明确拒绝。输出是新 C 源码文件和清单/receipt，不是生成机器码，更不是被批准的业务修改。原图/编辑后的 detached 图均真实做到 exact 重导入。本入口不提供 `--apply-to`、工作区、Pin 或 commit。

所有输出须在明确给出的仓库和安装之外，父目录实际存在；原 Bind 发出文件算法原样使用：同目录先完整暂存、硬链接防覆盖，局部错误只撤销本次拥有的文件，不是跨文件崩溃原子事务。若失败或回执未知，不能将半成品视为成功。

## 4. 实际证明与未接入边界

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -I -S -B \
  v24/bind-c-conditional-initializer-cli-research/test-cli.py "$PWD" "$INSTALL" /actual/new/proof
```

这会新建独立 proof 目录，不碰旧工程。新入口额外实测70条命令，两TU/共享头真实导入、真实标准检查、原图及独立单叶编辑17→21（不经 Store 的 detached graph）反向 C，使用同一入口重新导入后两个 canonical graphs 精确一致。9个独立定义域输入分别经两个图的原 source 和独立 checked IR，36结果及调用轨迹相符；六条 GCC/UBSan 路径54结果相符。未定义的 MIN/-1 仅由原核心检查并4次拒绝，不执行域外 C。错误map、base、origin、自引用、改动内部零 scaffold 和旧输出均拒绝。旧正式 CLI 对例子的 E_C_SCOPE 拒绝保持不变。

本研究解决“实际 C 兼容入口生成规范图并可双向投影”的工程问题，不修改正常 `project plan` 路由，不赋予未接受图业务权限。此前原 raw/detached 图被普通 project plan 拒绝 E_SCOPE 的证据保持有效。若需被接受的项目，必须遵守现有真实新项目与独立规则审查入口；本研究没有证明其图在某个正式项目入口中可被接受，也不自动选择或放宽那个入口。与所有 C、完整 Linux 内核转换都有距离。

来源：V175 原 CLI 包装器来自公开 commit `a1284d90dc2ce4c8b31ab65446d4b445e23376ea`、Git blob `9e9f198969045f5e9f085b81d2fcee45b044ea9f`、SHA256 `397d0d3d4725a1fcf36b4b46a5d80af3201a81e01071fdb6c872391b0f71dbc8`；新 Clang AST 模块来自公开 commit `92cec1bede2a36bd5b3209cfb8af567d4cb0504b`、blob `5662becedac8f9d4b127a673a8ac1d053fc0b58b`。仅包装已有能力，正式安装不被更改。
