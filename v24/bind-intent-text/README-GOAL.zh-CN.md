# 一个入口，从可读独立目标到真正的程序图观察

与现有根 bindlang 使用同一份项目 context（必须包括实际 locator 和当前 Pin），不必另建工作区或转换程序。这个入口适用于当前已验证的521 source-local 学习工具，不是正式安装，也不替代原 authority；旧根 bindlang 和其他版本路径不变。支持两种独立目标：

- flow：由用户声明调用、禁止调用、顺序，真正运行当前图并比较独立目标。
- search：由用户声明有限根输入域及独立期望，在已有实际模型证据基础上选择一次新的 test-only 根输入，再真实执行完整 Source/独立 IR。

用 [可读独立意图](README.zh-CN.md) 的例子开始：

    PYTHONDONTWRITEBYTECODE=1 python3 -B v24/bind-intent-text/goal.py observe \
      --context /absolute/project-context.json \
      --intent /absolute/fulfillment.intent \
      --output /absolute/new-evidence

内部自动依次进行原 bindlang tool-info 验证、目标文本解析、原 bindlang flow catalog、真实稳定 ID 参考绑定、原 bindlang flow observe。保留每一步原结果、稳定参考及完整真实观察记录。结果 CONFLICT 表示检测到与独立目标冲突，UNKNOWN 表示未得到足够证据；两者都不属于通过或授权，CLI 成功返回表示流程执行成功，而不是业务正确。

## 搜索：准备一次明确的实际模型证据 context

如果已有真实的旧局部观察报告、同一旧 Pin 根 test-only 观察报告、原 checked IR、独立 schema1 模型、两份 checked 闭包精确对照，先显式绑定它们的路径和 SHA：

    PYTHONDONTWRITEBYTECODE=1 python3 -B v24/bind-intent-text/goal.py model-context \
      --prior-local /absolute/actual-local-report.json \
      --prior-root /absolute/actual-root-report.json \
      --checked-ir /absolute/actual-checked-ir.json \
      --local-model /absolute/actual-detached-local-search.json \
      --closure /absolute/actual-closure-comparison.json \
      --output /absolute/model-context.json

这只是捕获明确文件路径与 SHA，不证明报告真值，不产生授权。真正运行时原搜索工具核对已检查图、当前 Pin、model/closure 对照及先前实际轨迹。不能自己拼伪报告；前置真实证据生成见 [G07 根观察](../bind-g07-root-witness/README.zh-CN.md) 与 [有限路径搜索](../bind-g07-root-witness/README-PATH-SEARCH.zh-CN.md)。

之后只需：

    PYTHONDONTWRITEBYTECODE=1 python3 -B v24/bind-intent-text/goal.py observe \
      --context /absolute/project-context.json \
      --intent /absolute/path-search.intent \
      --model-context /absolute/model-context.json \
      --output /absolute/new-search-evidence

统一入口从真实当前学习信息得到原 CLI 与 attested Core；不接受额外执行命令、变更批准或提交参数。只读调用原受验证的 path-search/test-only；每次检查原图身份及五份模型输入，保留实际执行报告。若证据不足（例如 --trace-limit 1）返回 UNKNOWN。任何不适配的工具集、错误 SHA、缺失上下文、过期 Pin 或非空 WAL 不会悄悄换路线；实际拒绝。

本次六模块采购旧图实测：统一入口 flow 从可读意图自动绑定 stable IDs，原完整8例 Source/IR 路径一致，5 MATCH/3 CONFLICT；search 自动执行一对真实根测试，确认新上下文/局部参数组合的来源冲突；截断实际为 UNKNOWN。旧 DB/WAL/locator/Pin/policy 不变，没有新 Store、自动审批或提交。当前只覆盖现有两个实际已验证有界工作流，不承诺其他工具版本或通用 schema5 全域搜索。

## 在现有 Studio 看同一独立流程目标

已有完成的 flow 观察结果时，不用重新输入另一份目标。用 [Studio 同图预览](README-STUDIO.zh-CN.md) 生成现有原 Studio 可装载的独立目标、实际稳定角色映射与图节点定位。保留原当前 Pin 的参考证据；当前图可能已变化，所以 Studio 必须重新读取真实目录并明确确认只读对照。此入口不进入图编辑模式，也不自动接受映射或批准；当前实际验证的是原 Studio 后端共享数据合同，不是浏览器渲染。
