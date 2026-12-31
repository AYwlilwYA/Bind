# Bind 0.1 V153：导览声明修正及有限实测范围

V153 是工具实现版本，不是新语言标准。本次改变的是导览**声明**：将四个已有本机 signed i64 字段移入同一 start 主题的 `ordinary_local_closed_native` 组。原本 28 字段的 `source_local_ordinary_development` 变为 24，新接收组 9→13。导览解析器、24 字段上限、核心、CLI、Studio 和原有业务权威不变。这里公开的只是该精确声明以及作者原候选文档；既有产品源码参见 [V152 公开源码映射](../bind-v152-unified-toolchain/SOURCE-MAP.json)，不是完整物理工具包。

## 本次真实有限验证

- 普通目录真实返回 105 项，其中 38 项精确选定源文件标记；一个纯 `Bind.Net.IPv6@1::parse_network` 原检查；独立合成 subnet inventory 一条规则 Gate 和一次保存后普通解释运行，完整结果一致：`2001:db8:1234::/48` 包含 `2001:db8:1234:1::/64`，重叠为真。17,304 steps，峰值 4 帧，无 host/effect。不是独立应用 IR 运行或原生运行。
- signed i64 仅代表性 O2：安装与精确 GCC 12.2 源本机路径各两份真实对象，均与此前对应对象原字节一致；各一项真实 wrap 不支持拒绝。旧路径另三项实际控制，包括 schema5 两条和无优化旗标旧路径。
- 使用本次对象真实新链接两个 freestanding 可执行文件，每条路径实际 2,287 条原生结果，合计 4,574 条；结果、错误状态、剩余 fuel 与调用守卫符合独立冻结预期。无新计时，非全语言优化或通用 C ABI。
- 本次匹配收据及 13,615 个物理文件、1,209 个目录（含根）独立核验；真实 verifier、doctor、library、native、start 五条只读命令 rc0，14 项本次类型事实准确投影，原 V149/V151/V152 保留不变。首次封包收据文件权限 0600 拒绝原样保留，此后仅纠正为 0644，内容未变；不称首次成功。
- V152 的五档 20 对象、6 拒绝、3 项旧编译、10 次真实新链接、22,870 原生结果和 IPv6 六入口、Gate8/普通8运行属 [历史有界证据](../bind-v152-unified-toolchain/README.zh-CN.md)，不计入本次。V152 导览 28>24 导致投影 HOLD，未运行 native/start；本次不改写旧版本实物或历史。

## 用户和 AI 如何开始

目前 GitHub **仅提供源码**，没有公开完整机器安装包，也不能把本目录或源码 ZIP 当作已安装工具链。V153 更新包、辅助脚本与说明已私下交付，但尚未验证全新目录实际应用；V151 是已交付的历史版本。持有真正核验过的 V153 Linux x86-64 工具包时才使用：

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
export KIT="$PWD"
export BIND="$KIT/bind-public-cli-release-v153-next/bind"
python3 "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
"$BIND" project guide --topic library
"$BIND" project guide --topic native
"$BIND" project guide --topic start
```

核验失败先停，不修改清单或拼装假安装。读指南不授予运行和修改权威。独立业务规则需明确审阅，真实初学者路线见 [第一次写程序](../START-HERE.zh-CN.md)。[原十四目标证据](../docs/GOAL-MAP-V153.zh-CN.md)。原 [语言目标](../bind-v120-docs/LANGUAGE-GOALS.md) 与许可证不变。仍是有界实验工具链，不是成熟的通用跨平台语言。
