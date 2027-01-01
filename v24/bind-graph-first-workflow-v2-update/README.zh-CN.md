# Bind 0.1 图优先工作流：公开源码学习路线第二次合并

**程序图是真实程序，初始文本是草案，后来显示的文字只是投影。不要把 Bind 当成普通文件语言重写整个项目。**

此页仅用于固定 V145 公开源码学习路线，不是当前正式安装包，也不是旧项目/批准自动迁移。语言标准仍为 Bind 0.1。原图优先源码更新保留不变；本目录将已经过独立测试的图操作、创建恢复、语法体验和只读影响分析合并成一个 15 文件更新。原始 473 个源文件全部核对，结果 475 个文件。无需逐个下载更新。

## 从零使用

先按[唯一入门](../START-HERE.zh-CN.md)及[本机编译说明](../bind-source-local-bootstrap-draft/README.zh-CN.md)准备固定原始学习目录与真实本机核心构建证明。更新从原始 source 生成新的 source-graph-first-v2，绝不覆盖旧目录。

```bash
set -eu
export LEARN="$HOME/bind-learning"
cd "$HOME/bind-public/v24/bind-graph-first-workflow-v2-update"
python3 -I -S -B apply_source_update.py --source "$LEARN/source" --output "$LEARN/source-graph-first-v2"
export BIND="$LEARN/source-graph-first-v2/bind-public-cli-release-v145-next/bind"
"$BIND" --help
"$BIND" project source-local --help
```

新输出必须不存在。不要改清单绕过验证。用新的源码工具重新生成独立练习的 plan 并由真实使用者明确审阅规则；旧 review 和旧工具/工程身份不自动迁移。本地学习路线仍需要前文执行的实际构建证明和明确本地库目录，不可冒充官方预装核心。

## 日常开发：读图 → 预览 → 影响分析 → 显式提交

所有 LOC、PIN、NODE、TOKEN 来自实际工具结果，不发送占位符给工具。先查看精确当前版本的定义和节点：

```bash
printf '%s\n' '{"relation":"standard-definitions","cursor":0,"max_bytes":8192}' > defs.json
"$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" --request-file defs.json
```

选择真实 DefID 查询 node-list，选择真实 NodeID 查询 standard-edit-options；只使用返回的精确节点指纹和请求模板。当前比较运算符编辑仅支持应用自己的两个 i64 形式参数或常量操作数比较节点，其他结构请求明确拒绝。可读文本仍支持一个同型字面值，允许文件末尾 LF 差异；不是任意修改投影文件。

在提交前，可以请求同一候选的实际只读影响分析：

```bash
"$BIND" project source-local preview --locator "$LOC" --local-pin "$PIN" --request-file edit.json > preview.json
"$BIND" project source-local impact --locator "$LOC" --local-pin "$PIN" --request-file edit.json --cases-file cases.json
```

案例文件采用真实端口名。下面只演示格式，业务值和参考必须由独立规则或人类提供：

```json
{"cases":[{"args":{"qty":40,"tier":2},"expected":3720,"reference":"独立业务规则核对结果"},{"args":{"qty":20,"tier":2}}]}
```

实际旧规则最多重放 24 条，额外探针最多 16 条；仅当前纯、同步、无宿主调用范围、单个同型叶节点或比较编辑。纯 i64 输入也可显式给每个端口的 min/max，工具仅选取边界/中点，其他输入仍为 UNKNOWN。已有 Gate 全通过不等于普遍正确；无独立预期的变化不能自动断言错误；调用者填写的参考来源并非工具独立认证。影响分析不批准、不写 Store，不自动提交。实际提交仍使用同一现有 preview_token，由原 Gate/CAS 决定，成功后保存并使用新 Pin：

```bash
"$BIND" project source-local commit --locator "$LOC" --local-pin "$PIN" --request-file edit.json --preview-token "$TOKEN" --next-pin pin-next.json
```

初次创建若独立规则失败，在确认本次私有暂存从未被接受且为空权威时才清理；不覆盖旧工程。若状态不明，保留恢复位置，不能盲目覆盖或重复提交。E_VALIDATOR 返回有限的具体用例/期望/实际；超 4KiB 的值仅显示哈希和长度。

## 实测边界

先前合并学习候选实际完成 3 条 Gate 的比较编辑、错误分支拒绝、删除文件末尾 LF 的字面值编辑和真实运行。创建修复实际拒绝错误独立规则（期望99、实际2），确认私有暂存删除且目标未发布；重新审阅正确规则后同一目标成功创建、运行2；已有目标重试正确提示存在、不覆盖。后续语法学习测试实际包含 i64 局部类型、while、+=、条件表达式、/ // % 与 min/max。最终累计候选实际影响分析：3 条已批准规则全部仍通过，但新增未覆盖输入从3720变为3680，与调用者独立预期3720冲突；另一额外输入变化而没有独立预期，结论 UNKNOWN；重新读取并运行旧 r1，结果仍3720。旧图和批准没改。

这些是有限实际案例，不是全语言验收。正式安装版的普通项目路径和支持范围以其真实匹配的独立版本收据为准。源码学习更新不附带 Store、Pin、批准、核心构建证明或上述测试私有输出。

## 正式工具对应源码（不含二进制）

本目录 current-v153-source-overlay 与 V153-SOURCE-MAP.json 提供已实际集成到独立 V154 工具链的 16 个源文件，保留原 V153 源件身份。独立普通默认项目的 53 次真实 CLI 操作已通过：同一 N3 运算符 <→<=，原始 Gate2 允许并产生 r2；第三条独立边界规则使相同修改 E_VALIDATOR，旧 Pin 和图身份保留。独立源码路线亦通过新建、拒绝、图提交、文本投影单值提交、新语法与影响回归。V154 私下相邻更新全新实装通过（14,184 文件），四个导览、Hello 再次通过。不是全部历史能力重验，不提供公开二进制，不迁移旧项目。
