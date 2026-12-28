# Bind VR：持久激活、过期上下文及独立外部效果账本

## 语义及实现边界

本组不是另一套支付解释器。支付业务条件全部位于 `examples/payment_vr.json`（`payment_graph.py` 仅构造 JSON）。每次持久事件由 `runtime.engine.Engine` 在固定结构版本中调用 `Payment.step`。普通绑定/激活表达式从显式 `state,event` 计算 `state,commands,reconcile`。`runtime/durability.py` 仅解释**外部持久宿主协议**的普通记录（不是新语言指令），没有支付状态或重试次数分支：

- `schedule`：登记有虚拟到期时间、优先级及上下文身份的持久本地事件。
- `open` / `expire` / `close`：管理同一根版本的子上下文身份及生命周期。
- `dispatch`：持久化外部 intent；键、参数、回包种类、晚到订阅及 lease 策略由图提供。
- `emit`：持久化本地输出。
- `resolve`：根据**当前已授权的明确终态外部回执**确认/拒绝一个操作，不能以超时、取消或非终态事件伪造终局；互相矛盾的终态或两个不同的成功收据进入 `conflict`，需要对账。

根上下文的显式 JSON 状态、版本、事件及 outbox 保存在一份 SQLite；独立模拟服务的请求、实际虚拟扣款余额、回执、lease 在另一份 SQLite。每次事件激活的本地事务原子消费事件、写状态、记录输出及 intent。外部调用在该事务之后，**没有跨两个数据库/真实服务的全局原子提交**。崩溃后使用原 transport intent ID 重新发送；跨重试的同一业务效果由独立服务的 operation key 且相同参数去重。关闭服务去重的负对照证明仅依靠本地上下文不能避免重复外部副作用。

`Active` 可发起新动作；`Expired` 只可按图声明接收特定回执，不能再发新请求/创建下一轮动作（正常当前轮超时处理时显式创建新轮）；`Closed` 不再发业务动作。过期/关闭后的非授权回包记录在独立回执账本但不驱动新轮。晚到成功在父请求活动时可由明确接线完成前台；根已关闭后只产生对账结果，不重复产生前台结果。TTL 到达关闭子上下文，释放本地等待关联；根关闭清除当前执行状态，只保留图显式提供的最小 reconcile state。未知业务操作及必要的版本快照、请求/回执身份仍存在，不把“资源已释放”误认为“业务失败”。

在版本层可以直接保存 `VersionStore.export()` 的完整 envelope（包含 transport hash），重启后 `VersionStore.restore()` 验证它并由旧版 Engine 执行。未结算 unknown/conflict 根持有旧版快照；终态且没有活动上下文后才可回收旧版图。历史小型审计行、余额及带未决业务的快照有意保留；本轮没有实现对无限审计历史的自动归档/压缩策略。

## Lease 与真实隔离进程

图的 `dispatch.lease` 记录指定 `watchdog_ms`、`retain_on_expired` 和 `watch_action`。本地上下文关闭与外部资源物理 stop 两回事。持久 lease 按 `stop_pending → stopping → terminating → released` 或 `quarantined` 演进，由独立服务的 stop/watch/ack 协议确认。孤立的非合作资源不可确认停止时，只标 quarantine，**不**声称物理释放。

隔离场景实际由外部适配器创建自己的本地子进程（独立 stdin 管道）；看门狗到期时仅对本适配器实际持有的 Popen 句柄调用 terminate 并 wait，记录真实退出码。重启后严禁根据一个持久 PID 盲目杀进程；若无可靠持有或退出确认，标未知/隔离。为匹配旧 V2 时间模型，观察到的 exit ack 在下一虚拟毫秒投递，而不是伪造实际等待时间。普通计时器是本地持久事件，不冒充独立 OS 计时器句柄。

## 实际崩溃及停机恢复

所有业务时间是虚拟毫秒。测试确实启动独立 OS Python 子进程，在虚拟 5000ms 用 SIGKILL 终止，另外在本地事务写入途中、独立 host effect 提交之后而本地尚未标记、回执事务提交前后用 `os._exit(71)` 突然退出。随后重新打开两份 SQLite，验证原操作身份、余额、回执、状态、输出。

立即重启时重续已落盘逻辑事件：第三轮 11000ms 收到确认，前台保持 9000ms 未知，对账变为成功。另测真实进程在虚拟 5000 退出、直到 11000 才重新运行期间独立服务回执已可用：持久 catch-up barrier 先接收回执、处理到期事件，再发送新 intent；第三 intent 在恢复当前时刻产生但因终态证据被抑制。实际外部发送仍只有 0/3000 两次，不补发到虚构过去。

执行的持久化单位是可重放的**显式图状态和激活输入**，并未序列化任意 Python continuation、任意 heap Ref 或进程栈。图需在每次持久激活结束时给出必要的下一态。测试平台为 Linux，文件 journal 由一个 dispatcher 持有内核 flock（实际 kill 会释放）；独立根运行在同一确定性事件队列。任务 4 的线程并行不是由这份 journal 单独验证。

## 独立验证

`examples/PAYMENT-ORACLE.md` 写明独立预期，`tests/test_durability.py` 按这些预期比较实际 Engine/持久 host/独立 service 两份账本。旧 V2 原始 flat graph 源未改动；迁移后的结构化 JSON 通过同一通用 Engine 真实执行，不声称旧 flat 表示可直接执行。200 次递归随机打乱完整支付 JSON 键，执行完整迟到失败的交易，不是只测 JSON parser。

```
python -m examples.payment_graph
python -m unittest discover -s tests -p test_durability.py -v
```

全部为本地、离线、合成业务数据；非真实支付、真实网络、生产幂等契约或跨进程分布式证明。
