# 母编译器的直接机器码：从你自己的程序图到原生 ELF

这是 [母编译器维护示例](MAINTENANCE.md) 的后续实测。与先前[母编译器生成 C++ 再由 GCC 构建四个目标](NATIVE-TARGETS.md)不同，这次直接用 Bind 已有的 typed 原生后端编译母编译器本体，实际运行 Linux x86-64 ELF。现在还从全新的、正常接受的普通图工作区，走通了原生编译的完整流程。

## 1. 建立你自己的程序图工作区

母编译器的公开源图包含 5 个包、118 个定义和 347 个端口。不要手改整个 JSON、版本票据或 SQLite 数据库。

- **本机源码学习版**：先按 [已有对象图入门](../bind-v172-multifile-typed-locals/OWN-GRAPH.zh-CN.md) 操作。你自己编出的本机核心、独立规则、稳定节点查询、局部修改与小提交都可沿这条路线使用。它不是正式安装，也不具备这里的安装版原生入口。
- **已有适用正式原生工具链**：可以使用以下已真实验证的普通工作区路线。实际测试环境为 Linux x86-64 的 V169 安装版；其安装版包含原生后端、精确运行时和独立检查器。公开源码仓库并非该安装包。

```sh
BIND=/path/to/installed/toolkit/bind-public-cli-release-v169-next/bind
EXAMPLE=/path/to/Bind/v24/bind-mother-compiler-maintenance
WORKSPACE="$PWD/my-mother-workspace"

mkdir "$WORKSPACE"
cd "$WORKSPACE"
"$BIND" project plan \
  --source "$EXAMPLE/mother.bind-graph.json" \
  --policy "$EXAMPLE/baseline.rules.json"
```

请先读 [三个独立规则](baseline.rules.json)，确认非法编译配置、访问不存在的已知字段、错误返回类型这三种情况都应返回预期诊断。上面的 plan 只检查真实源图和规则，不创建工作区、不批准任何东西。

**只有你明确认可这些规则后**，手动把 plan 返回的 `policy_sha256` 填到下面命令：

```sh
REVIEWED_SHA=填入你已经审核的规则哈希
"$BIND" project start \
  --source "$EXAMPLE/mother.bind-graph.json" \
  --policy "$EXAMPLE/baseline.rules.json" \
  --approved-spec-sha256 "$REVIEWED_SHA" --edit-graph

PIN="$WORKSPACE/pin.json"
```

现在你有自己的新 r1，和原独立 Gate、`workspace.json`、`pin.json`。需要修改时，回到 [图维护教程](MAINTENANCE.md) 查询局部节点，再以当前 Pin 小提交。

## 2. 从当前接受图直接生成机器码

```sh
NEW_DIR="$WORKSPACE/native-output"
mkdir "$NEW_DIR"
"$BIND" compile-large-workspace \
  --workspace "$WORKSPACE/workspace.json" \
  --pin "$PIN" \
  --output "$NEW_DIR/mother.elf" \
  --manifest "$NEW_DIR/mother.manifest.json"
```

原入口会对当前实际接受版本重新运行完整源/IR 检查、独立原 Gate、实际机器码链接和产物核验，并在原生 ELF 上运行原业务用例。两个输出都必须是新文件；编译不会提交源图改动。若原入口拒绝，按照真实错误处理，不手拼或替换 transport、规则、权限、安装清单。

本路线不接受本机学习版的 locator 代替正式安装工作区。不能从一个 source-local 工作区复制票据、数据库或真实安装凭据来制造正式工作区。

## 3. 实际运行刚才生成的母编译器

例如，用公开的 `add-field` 合法目标：

```sh
TARGET=/path/to/Bind/v24/bind-mother-record-put-research/cases/add-field.json
python3 - "$TARGET" "$NEW_DIR/args.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    source = json.load(f)
with open(sys.argv[2], "x", encoding="utf-8") as f:
    json.dump({"profile": "sync", "source": source}, f)
PY

"$NEW_DIR/mother.elf" --args-file "$NEW_DIR/args.json" \
  --budget 4000000 --revision 1
```

新建后第一次版本为 1；如以后按实际图版本测试，版本参数需对应你的真实情况。该参数也不是正式工作区写入许可。预期为 `ok:true`、`requested_mode:native-required`、`mode:native_direct_shared_activation`，并返回目标 C++ 编译描述，母编译器的业务输出本来就是这一描述。错误目标应返回规范诊断，而不是当成合法目标继续构建。

## 4. 实际验证结果及范围

| 项目 | 实际结果 |
|---|---:|
| 母编译器源定义 / 入口可达检查函数 | 118 / 115 |
| 已检查指令 / 调用 | 20,877 / 778 |
| 包 / 机器码分区 | 5 / 7 |
| 全新正式图项目原独立 Gate | 3 条 |
| 原生构建自动实际验证 | 3 条原独立规则 |
| 生成后另行运行 | 6 个原目标 |
| 另行通过正常工作区运行较大组合目标 | 1 次 |

这次未复制旧 Store：从公开源图和原规则真实创建全新 r1，编译前后新工作区数据库、Pin 和配置一致；fresh Gate 与存储 Gate 的完整身份一致，未使用 Gate 缓存。四个合法目标给出相同完整编译描述；两个非法目标按原先独立预期返回 `E_REF`、`E_TYPE`。原生运行均为 native-required 和实际原生区域。

先前另一个独立实验还直接使用既有被原工具链接受、独立检查的普通 bundle transport，经低层 `compile-large --profile typed` 实际编译 115 个函数；六个既有目标及三条独立规则通过新源运行、独立 IR、原生三路共 27 次验证。完整返回、步数及独立参考一致。两次实验生成的 ELF 逐字节相同。

## 性能：只报告实际样本

正式工作区从接受图开始的全流程编译，此次墙钟 42.777 秒，含原规则、独立 IR、实际机器码、链接、安全审计和原生 Gate 验证。低层直接编译另一次墙钟 6.964 秒，实际分区机器码生成 1.166 秒、独立 IR 检查 0.749 秒、实际链接 0.242 秒、映像检查 0.154 秒。两个入口的验证范围不同，不直接将两者相减当作可省时间。

低层实验的较大组合目标（549,392 执行步）实际源运行 0.973 秒、独立 IR 0.578 秒、原生 0.466 秒；另一轮刚生成的正式 workspace ELF 运行同一目标约 0.979 秒。这些是单轮含启动/加载/检查的墙钟时间，并非普遍的性能承诺。没有引入或发布新的加速方案。

**边界：** 这一实际较大母编译器已能从正常接受的普通图工作区编译成直接机器码并执行。不是完整自举、不是任意输入正确证明、不是全平台能力或新正式安装。真正用母编译器重新构建它生成的完整后继编译器，仍受原 2 GiB 空间要求限制未执行；未改变该要求。
