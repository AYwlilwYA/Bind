# JSON Patch（有限纯 JSON 文本子集）

`Bind.JSON.Patch@1::apply(target_text, patch_text)` 将 JSON 文本按顺序执行
`add`、`remove`、`replace`、`test`，成功返回规范 JSON 文本和操作数，
失败只返回 kind/operation/step/token，不返回部分修改结果。

例：输入 `{"qty":[10,30]}`，操作
`[{"op":"add","path":"/qty/1","value":20}]`，得到
`{"qty":[10,20,30]}`。这只是示例，不是独立业务批准，也不会实际修改文件。

支持对象字段、严格数组索引、最终 add 的 "-" 追加、空指针根替换/测试、
RFC6901 的 ~0/~1 转义。不存在的上层路径不会自动创建；存在的 null 不等于
缺字段。test 按规范 JSON 文本比较（对象键序无关，布尔和整数不同）。
不支持 move/copy、根 remove、多余操作字段、浮点/非 i64 JSON 数字，
不声称完整 RFC 6902、任意 JSON 或完整协议兼容。
每份输入及每次中间/最终输出≤16384 UTF-8 字节，≤32个操作，
指针≤1024字节/16个 token/每个解码 token≤256字节，每个访问的对象≤256键，
数组≤1024项。实际引擎自身预算/栈/解析限制仍有效，不吞引擎硬错误；
纯函数没有文件、网络、宿主权限或真实配置部署。

## 用法（已有 V145 原工具链）

先在本库目录运行以下命令。把 KIT 变量的目录改为你实际已经安装且验证过的
V145 工具链目录；不下载、不自动安装或更换核心。这里使用已经核验的 V37
原解释核心（不是生成 C，不是额外语言版本）。旧 CLI 包装层可能在安装目录创建并删除临时目录，改变其目录修改时间。
如果必须严格保持封存树的目录元数据，不要对该树执行下面示例；请另用已经独立验证的安装，或采用下文实证对应的原核心直接源码/已检查 IR 路径。
环境变量仅禁止 Python 字节码缓存，不保证临时目录元数据不变。三个依赖文件来自仓库既有普通
库，按下面精确版本放入本地 `deps/`。目录不存在就先创建；不要覆盖已有文件。

```sh
export PYTHONDONTWRITEBYTECODE=1
KIT=/your/verified/Bind-V145
BIND="$KIT/bind-public-cli-release-v145-next/bind"
CORE="$KIT/bind-v37-flow-fix/bind-core-flow-fix"
CORE_SHA=72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
mkdir deps
# 从已有本地仓库 v24/ 中复制以下三个原始库文件（不要改其内容）：
# bind-v107-stdlib-json-pointer/library/Bind.JSON.Pointer@1.json
# bind-v46-stdlib-json-schema/library/Bind.JSON.Schema@1.json
# v15-standard-library/stdlib/Bind.Std@9.json
# 把文件直接放入 deps/（文件名仍为 Bind.JSON.Pointer@1.json 等）。
"$BIND" check --package library/Bind.JSON.Patch@1.json --package-entry apply \
  --library-dir deps --library-lock library/Patch.lock.json \
  --core "$CORE" --core-sha256 "$CORE_SHA"
"$BIND" run --package library/Bind.JSON.Patch@1.json --package-entry apply \
  --library-dir deps --library-lock library/Patch.lock.json \
  --core "$CORE" --core-sha256 "$CORE_SHA" \
  --args '{"target_text":"{\"qty\":[10,30]}","patch_text":"[{\"op\":\"add\",\"path\":\"/qty/1\",\"value\":20}]"}'
```

`library/Patch.lock.json` 按原工具链要求记录三库排序后的规范内容 SHA-256；
原始锁检查器确认精确依赖，不授予权限。实际 `run` 的返回是带类型的 Sum，
不是直接文件改写。上述普通 package/run 入口使用同一依赖构造机制；当前49条
执行证据为直接原核心的源码/独立 checked IR 两路，不把这段完整命令示例或
从零安装当成另一次实测。

独立参考脚本（不会运行 Bind）：
```sh
python3 oracle/independent_reference.py fixtures/base.json fixtures/pointer-extended.json
```

## 实际验证范围

49 个独立合成用例均已实际验证，并经独立复核通过：原始 V37 源码路径 + 独立 checked IR
路径各执行49次（98次真实调用），13个成功、36个明确预期错误完全一致；
最大实际步数37,369、峰值栈帧5、无宿主授权/端点、静态效果0。它们仅覆盖
上述有限子集，不是所有潜在输入的完备证明。

初始原始 V145 `package-lock`、普通 `check`、原始核心 translate 与独立
check-ir 均实际返回成功且锁/源/IR 身份一致，但整轮完整性护栏最终 HOLD，
原因是单个安装目录的修改时间变化（全部文件内容及文件元数据不变）。
原 CLI 使用安装所在目录的临时目录创建/删除机制与此情况相符，但没有进行
进程级归因，不能将整轮称为完整性通过。随后四批直接原核心双路验证均通过
完整文件、目录、原身份和 ctime 前后核验；没有改写原安装或补写时间戳。

本候选仍是普通标准库源研究组件，未纳入正式 catalog；无 native、目标语言
后端、完整 RFC、Gate、Store、生产授权或全量套件安装承诺。

## 后续独立原生复验（仅代表性 3/49）

上文“无 native”是原 49 个源码/独立 IR 双路证据的历史范围。后续使用原始 V37 真实 Linux AMD64 native ELF 路径，对同一组 49 个独立合成用例中的 3 个代表性输入实际执行并经独立复核，均与对应原源码及独立 IR 的完整类型化值、步数和峰值调用帧一致。没有解释器回退；每例实际原生 regions 均大于零。

| 原用例编号 | 覆盖 | 实际结果 | 步数 | 峰值帧 | 原生 regions |
|---|---|---|---:|---:|---:|
| 0 | 连续操作 | Ok | 2,499 | 4 | 55 |
| 47 | 异构数组 | Ok | 2,979 | 5 | 57 |
| 5 | 后续操作失败的原子性边界 | Error（missing_member） | 748 | 3 | 17 |

其余 46 个用例没有本次原生执行证据；全体 49 个仍仅有此前已核证的源码/独立 IR 双路范围。原包装层静态完整性 HOLD 保持原状，不能因本次原生代表性验证改称通过。该库仍是待验收的标准库源码候选，未进入正式目录；无完整 RFC、其他平台或任意 ABI、Gate/CAS、生产批准或新完整工具安装承诺。

## 后续独立原生复验（完整覆盖已定义 49 项，不是完整 RFC）

上节的 3/49 是先前代表性验证的历史快照。此后以**同一个**已经验证的原始
V37 Linux AMD64 managed native ELF，直接执行其余 46 项，不重新编译、不重建
或转换源程序，也没有再次安装工具链。四批实际原生执行均经独立复核：

| 实际原生批次 | 用例数 | Ok / 预期 Error |
|---|---:|---:|
| 代表性首批 | 3 | 2 / 1 |
| A | 16 | 4 / 12 |
| B | 16 | 4 / 12 |
| C | 14 | 3 / 11 |
| 合计 | 49 | 13 / 36 |

49 个独立合成用例的源码、独立 checked IR、原生三路完整类型化返回、步数
及峰值调用帧逐例完全一致（147 次真实值调用：49 + 49 + 49）；
单例步数范围 13–37,369，49 例步数合计 102,955，最大峰值 5 帧；
原生 regions 单例 1–57、合计 633，每例均大于零，无解释器回退。
无宿主端点/授权、静态效果 0；原生运行前后同一 ELF 及完整安装文件、
目录、ctime 身份均保持不变。库本身只处理数据文本，不执行用户文件写入、
网络、HTTP PATCH 或部署。前述原包装层静态完整性 HOLD 仍保留，不能追认为
通过。没有声称完整 RFC 兼容、其他平台或任意 ABI、正式 catalog、Gate/CAS、
Store、生产批准或新完整工具安装。

## 严格成员约束：AI 生成补丁也必须明确审核

本库有意采用比 [RFC 6902 §4](https://datatracker.ietf.org/doc/html/rfc6902#section-4)
更严格的操作对象形状：RFC 要求忽略该操作未定义的成员；本库则拒绝额外成员，
返回 `Error(kind="operation_shape")`，不返回部分修改结果。例如给 remove
额外附上 value 会失败。这是已实际验证的有限数据接口差异，不是通用 RFC
兼容行为。不应把此接口宣传为可直接接受所有标准
`application/json-patch+json` 请求的 HTTP 实现。

AI 为人类生成的修改理由、风险说明或审阅意见应置于补丁之外，作为单独可读
材料明确审阅，不能偷偷混入操作对象。如果输入出现额外字段，应明确报告差异
并由提出修改的人确认，不得为了通过检查而静默删除字段。补丁纯值验证既不代表
AI 已获得业务批准，也不赋予任何宿主操作或自动提交权限。
