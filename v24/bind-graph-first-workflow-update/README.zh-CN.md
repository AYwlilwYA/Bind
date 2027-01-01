# 图优先工作流源码更新（已实测本机源码路线）

这是针对实际使用问题的源码更新。语言标准仍是 Bind 0.1，没有增加用户需要选择的编辑 profile。**先查询图，而不是重写源码文件。**

新增本机图接口：

- `standard-definitions`：分页列出真实函数、定义摘要、端口数和是否属于本应用；不要猜 DefID。
- `standard-edit-options`：针对当前真实 NodeID 返回可用比较运算、节点指纹和最小请求模板；不支持的节点说明原因。
- `standard_replace_operator_v1`：仅限本应用中有两个 i64 形式参数或常量操作数的比较节点（eq/ne/lt/le/gt/ge）。保留操作数、端口及节点身份；预览仍待执行，提交仍由原独立规则和 CAS 决定。
- 原 source-local 计划和文本编辑生成的命令使用真实绝对 CLI 路径；首屏帮助直接说明图优先。文本投影仍是单一同型字面值编辑，允许仅文件尾 LF 的差异；其他差异继续拒绝，并指明第一处差异位置。

## 已经通过实际执行的范围

从全新公开完整 Git 克隆，原 GCC14.2 源码学习构建实际成功；在其固定 V145 源码投影上使用本页提供的 14 文件更新器，原始 473 个源文件精确核对，输出 474 个源文件，不复制工作区、批准、Pin 或数据库。

新建独立三个规则的算数练习，真实目录查询、真实 12 节点查询、节点编辑能力查询后，原始预览及 Gate3 接受比较 `<` → `<=`，节点身份保留，产生 r2；提出 `<=` → `>` 后提交被 E_VALIDATOR 拒绝，没有产生失败候选 Pin。随后真实文本投影单值修改（同时删除末尾换行）经原文本预览及 Gate3 接受 r3，运行结果为 6。生成 start/commit 的首个 argv 均为真实 CLI；修改投影运算符的另一次实际测试被拒绝并指出差异位置。不是全输入等价证明或所有结构编辑。

## 使用（仅固定 V145 公开源码学习路线）

先按[第一份入门](../START-HERE.zh-CN.md)或[源码学习说明](../bind-source-local-bootstrap-draft/README.zh-CN.md)完成真实本机编译与 Hello。更新只复制精确源码到一个新目录，不会覆盖原工具或建立工程，也不自动迁移旧 Pin/旧工程。使用新 CLI 时另建新练习工程，复用实际构建证明。已有已接受项目仍使用它自己的旧入口，正式升级和迁移须另行验证。

```bash
set -eu
export LEARN="$HOME/bind-learning"
cd "$HOME/bind-public/v24/bind-graph-first-workflow-update"
python3 -I -S -B apply_source_update.py --source "$LEARN/source" --output "$LEARN/source-graph-first"
export BIND="$LEARN/source-graph-first/bind-public-cli-release-v145-next/bind"
"$BIND" --help
```

新输出必须不存在。若源码身份不匹配，停止；不要修改清单去通过验证。新工具的正式安装能力不成立。

建立并接受新本机练习的方法见[入门的源码学习章节](../START-HERE.zh-CN.md#6-只有-github-源码先走本机学习路线)。创建后用实际 locator 和当前 Pin（以下 LOC、PIN、DEF、NODE、TOKEN 都从真实操作中取得）。不需要打开整个程序文件：

```bash
printf '%s\n' '{"relation":"standard-definitions","cursor":0,"max_bytes":8192}' > defs.json
"$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" --request-file defs.json > defs-result.json
```

选真实 DefID，再使用普通 node-list 查询。对选中的确切节点：

```json
{"relation":"standard-edit-options","node_id":"<实际 NodeID>","max_bytes":8192}
```

保存为 options.json，用同样的 query 调用取回节点信息。只在 `operator_edit_supported:true` 并确认当前运算和业务意图后，从返回的 `request_template` 填入一个受支持的 `new_operator`（例如 le），保存为 edit.json。不能将占位符发给工具。

```bash
"$BIND" project source-local preview --locator "$LOC" --local-pin "$PIN" --request-file edit.json > preview.json
```

核对实际变化后，明确接受自己的独立练习才使用本次原预览返回的 `preview.preview_token` 提交：

```bash
"$BIND" project source-local commit --locator "$LOC" --local-pin "$PIN" --request-file edit.json --preview-token "$TOKEN" --next-pin pin-next.json > commit.json
```

实际成功才转到新 Pin。旧 Pin、旧提案、失败规则都不是可以绕过的障碍。

`current-v153-source-overlay/` 和 `V153-SOURCE-MAP.json` 是保留的活动源码合并候选：对应当前公开原始活跃 V152 实现（V153 的选定正式工具继承它）。完整原 V153 实物安装及回归尚未执行，不要将此目录冒充已安装更新，不修改封存工具包。原源历史及语言标准不变。
