# Bind 0.1 / V116 日常开发收敛：源码冷启动和精简回执

同一冻结标准，不创建新语言 profile。两项直接面向真实使用摩擦：

- 源码本地核心从普通 Bind 文本、独立规则文字和本地库目录启动。自动形成真实完整锁与原审阅；不手写应用/规则/锁 JSON，不手算源码和规则摘要。真实现有不同核心与 Interval/Ordered 两库原 Gate3、数据返回 8/Ok10；旧官方安装/Pin 不迁移，GCC 12.2 尚未在本环境验证。
- 普通工作区 text 预览/提交支持显式 `--receipt compact` 和 `--full-receipt NEW_FILE`，原全文默认不变，实际新 Pin、预览令牌、Gate 状态、失败情况优先准确呈现。真实一次提交 14,264→3,637 B，之前两库的实际完整回执投影预览 213,080→2,262 B，提交 226,619→3,396 B。字节数，不是 Token。晚期归档失败不会伪称原提交已回滚；该边界以真实收据组件复验，不是额外真实提交故障注入。

[零基础第一程序](../bind-v116-docs/START-HERE-V116.zh-CN.md) · [源码文本双库](../bind-v116-source-local-text/README.md) · [精简回执](../bind-v116-compact-receipt/README.md) · [原14目标](../bind-v116-docs/GOAL-MAP-V116.zh-CN.md) · [V115 已完成的原能力](../bind-public-cli-release-v115-next/RELEASE-V115.md)。

源码本地文字编辑仍需实测；规则时期内普通同Store编辑、多轮大型软件维护、跨平台、广泛语言兼容与完整IDE仍在推进。底层标准、原目标与许可证原文不变。

## 公开源码校验
python3 v24/verify-v116-source.py 校验所选原始源文件身份，不声称已安装。公开仅自有源码与合成练习。
