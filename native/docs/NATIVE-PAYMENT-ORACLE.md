# Native v1 independent oracle mapping

The following independently authored business/timing expectations are preserved verbatim from the frozen VR oracle, not derived from native outputs. Native test `tests/test_native_durability.py` supplies the exact unchanged JSON graph to the actual C++ worker; its process/recovery checks also independently query the two SQLite ledgers. The original Python engine is not executed for these tests.

# 独立支付时序及持久化 oracle

协议从原 V2 `legacy-v2-original/extracted/verify.py` 的外部行为重新写成独立预期，而非通过运行新图来填 expected。交易额为虚构 1200 整数单位，初始独立模拟余额 1,000,000。单轮 3000ms；安全重放最多三轮，不安全仅一轮；暂态 `network` / 明确同键处理中 `pending409` 等待 250ms，其他普通错误不是终局失败。取消优先于同刻成功，成功优先于同刻超时。以下时间为虚拟毫秒。

| 独立输入计划 | 外部提交时刻 | 唯一前台结果 | 独立账本 / 后续预期 |
|---|---|---|---|
| 每轮 4000ms 成功 | 0,3000 | paid@4000 | 扣1、余额998800；第二回执 late@7000 |
| 首轮3300ms failed/network/pending409/declined，第二轮900ms paid | 0,3000 | paid@3900 | 首轮旧失败不能打断新轮；扣1 |
| 三轮 paid 无回执 | 0,3000,6000 | unknown@9000 | 扣1但不能确认；未知对账键保留 |
| 不允许重放且 paid 丢包 | 0 | unknown@3000 | 扣1，未确认 |
| 10ms 明确拒绝 | 0 | declined@10 | 无扣款；终局失败 |
| 20ms 普通 charge failed | 0 | unknown@20 | 无扣款观察到，但客户端不能据普通失败认终局 |
| timer 错误且800ms paid | 0 | unknown@0 | 扣1，late@800 对账确认 |
| network100 + pending409 200 + paid20 | 0,350,800 | paid@820 | 扣1 |
| unsafe pending409 1ms | 0 | unknown@251 | 无下一轮 |
| 3000ms paid 与取消同刻 | 0 | cancelled@3000 | 扣1、同刻晚到付费只对账 |
| 3000ms paid 与超时同刻 | 0 | paid@3000 | 不多发一轮 |
| 4000ms paid + 900ms paid，取消3200 | 0,3000 | cancelled@3200 | 扣1、晚到只对账 |
| 第三轮 t11000 才 paid | 0,3000,6000 | unknown@9000 | 同键扣1，late@11000 对账确认；前台不变 |
| 回执 key 伪装为 different，第二轮4110到 | 0,3000 | unknown@4110 | 独立provider确実扣1，客户端身份不符不得确认 |
| 首轮已扣却丢包，第二轮仅称 declined | 0,3000 | unknown@3100 | 不允许已扣款的账本被普通拒绝错误判终局失败 |
| 首轮不合作，第二轮3100成功（非隔离） | 0,3000 | paid@3100 | 首轮timer于3000被消费；charge stop3100/watch8100后quarantined，未确认release |
| 同上，第一轮隔离实际子进程 | 0,3000 | paid@3100 | watchdog8100真实terminate并观察SIGTERM退出，虚拟ack8101才release |

## 额外独立属性

- 共用一个 journal 的不同业务键请求 a/b 的回执只能进入本根：a@4000、b@4600，各扣1。
- 同一 transport delivery ID/内容再次投递不增加已处理回执、输出或扣款；不同 attempt 同业务 key 由外部去重。关掉 operation 去重（负对照）：三次丢包 paid 请求实际扣3、余额996400，前台仍 unknown；两个不同终态收据实际扣2且 operation ledger 进入 conflict，而不是冒称重复同收据。
- 图中 limit=2 时丢包 6000ms 未知；撤掉过期 paid 订阅则4秒回包不能完成前台；仅调同刻成功 priority 可反转取消结果；仅改 backoff=500 后 1+500+2=503ms。新图用通用解释器运行，不由 Python 另写这些测试分支。
- 过期图恶意尝试发新 effect 时必须拒绝整个本地事务；独立服务请求量不增加。
- TTL 关闭已过期 child、清理本地资源关联，不删除未决 operation 及其旧版本；真实 provider 确认后才可回收不再持有的旧版。closed late receipt 可对账，前台不再重复成功。
- 实际进程 kill / write fault 的六类测试：虚拟5秒SIGKILL重启；本地事务提交前退出；外部effect后本地标记前退出；回执事务提交前与提交后ack前退出；实际停机直到receipt已可用；版本源store回收后持久快照恢复。精确 transport identity / operation key / 余额 / 唯一输出及旧新版本行为必须满足上述契约。单文件journal dispatcher锁在真实SIGKILL后由内核释放。

**验证边界**：独立模拟服务真实写另一份 SQLite，虚构扣款不涉及钱款或实际付款；虚拟时钟不是现实秒表。旧 flat graph 的业务行为被显式移植到新 Bind JSON，不声称旧 flat 源未经迁移即可运行。外部隔离进程的 terminate/wait 是真实的本地 OS 操作；不可合作的非隔离资源只记录 quarantine 和未确认释放，不假称实际物理释放。
