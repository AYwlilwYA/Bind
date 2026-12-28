# Bind Native V1.1 — 第一阶段原生运行时收尾
任务书 TASKBOOK.md。原生V1 与冻结Python VR保留独立未修改。本轮专门关闭之前6个原定义差距，不将不同宿主安全API误称为逐字兼容，完整自举、广泛平台适配与源语言翻译仍下一阶段。C++20/C11、GCC、Linux x86-64。

## 六项实际关闭证据
1. Native SDK CellStore 嵌套同store事务savepoint：child成功只合并暂存写而非提交，child异常只回滚自己且观测read保留；外层cancel/timeout/conflict不能漏更新。原始跨store/token/deadline/reentry及过期view拒绝，实际8 OS线程1000嵌套事务无丢失；1261 native SDK断言。语言层nested atomic仍明确 E_ATOMIC（旧VR语言行为），不是把所有嵌套语义都拒绝；同原子区helper以及真实AOT跨cell outer rollback另验。
2. 真OS线程 ThreadGroup限时join：真实deadline非终态E_TIMEOUT；开放producer reservation即使seal且零任务也不提前汇合，晚登记、后续cancel/join、结果完整、100次真实竞赛；不强杀任意OS线程，不假称超时任务已终止。见 docs/NESTED-CELLS-TIMED-JOIN.md。
3. 真实C11 callback事件进入Bind：受控typed SDK注册，实际C线程计算7→21、在虚拟4被激活，精确token/context/version/event、one-shot、虚拟和墙钟deadline、取消/重复/late、型错和超界、外部调用事务拒绝；普通emit/post不能伪造，C线程只复制到线程安全mailbox。ROOT-TESTS.log 实际33/33断言。VM/AOT共享原始ForeignCall，独立ELF运行实际callback，实际机器码/对象hash核验，无解释step循环；AOT/VM同结果与错误位置。事件SDK不保证任意自注册不受信任pointer、未来墙钟自动等待或任意外部线程强杀。
4. 独立业务validator：候选snapshot不可变，结构lower成功仍需可信独立validator；合法capacity6→4过，cap9和cap3即使类型正确仍拒，独立143个输入oracle；真实错误/异常/超时/协作取消/CAS并发唯一赢家、旧head保持。实际审计发现旧保护回执被剥离并重算hash会降级；修复为p:policyHash:nonce身份，要求matching policy和receipt，宿主expected_store_id pin拒绝篡改身份，合法restore fresh校验。legacy无保护快照保持兼容且显式adopt新身份。SHA非签名；宿主须自己固定可信identity/revision/hash，非合作trusted回调不承诺立即返回。见 docs/EXTERNAL-VALIDATOR.md 和 experiments/VALIDATOR-IDENTITY-HARDENING.md；保护validator policy未注册的durable恢复明确拒绝，不自动授权。
5. 原冻结legacy_combined图完整双Make共享闭包序列：16→26、独立106，40 native dispatch时两递归根各20步，取消一支另一支310，保留closure20，10001实际深层结果50005020，11结果释放、heap0。原图SHA69b440474fd490693139b414f96bbe6d703b366e47d115a09087f71c7fc8ec94。
6. 原1000项Scan精确取消：Python参考20 AST tick语义位置为内层len(row)前、item未bind；native18真实dispatch对应PC20（load row），并额外在真实native20 dispatch PC22（len后、首item前）取消；两位置row_index/cell_index均0，取消后不再推进，独立Scan found、原扫描四输入与错误边改动均通过，heap0。不同引擎tick不能伪造等同物理步骤，已同时验证语义位置和真实20 dispatch。

## VR95逐项映射
VR95-MATRIX.csv包含原冻结Python全部95个行为ID，最终90直接行为对应、5安全接口差异、0个原定义缺口。不是95个独立native测试全过；多行为可能由同测试覆盖，保留5个安全设计非1:1接口的真实约束证据，见VR95-GAPS.md与第一阶段原差距文档VR95-GAPS-v1.md。

## 根冻结实测（已有执行记录）
clean build成功；根6项SDK和原图见 ROOT-TESTS.log 的C++阶段（33回调，1261事务等断言、真实旧图完整序列、validator和旧引擎回归）。根独立综合 build/composite-frozen/summary.json complete=true：10031动态注册、8真OS线程10037注册/9888实际提交、结果和598787；版本/回收、已完成值+snapshot真实SQLite持久交接、真实故障/重启、1笔独立模拟扣款，0/1/100/10k/100k任务及热改5k+5k通过。真实同图非挂起线程worker与异步scheduler分开；非任意线程/栈透明恢复，无真实支付。本阶段完整CLI、mini自举和AOT两类100k最终记录在对应ROOT日志。

## 下一阶段
原生运行时六个原定义缺口已关闭。正式自举仍需逐步由Bind重写完整前端、校验、IR与编译器核心、文件与ABI、构建；Stage1/Stage2独立重建和held-out行为，不能用已经有的mini bytecode固定点冒充全原生自举。新的平台能力库有条件接入，不宣称Android等SDK已完成。

## 最终根独立验收记录
2026-12-28：ROOT-BUILD、ROOT-TESTS、ROOT-COMPOSITE、ROOT-BOOTSTRAP、ROOT-AOT-PRESSURE 全部退出0。CLI unittest 实际运行96次全部通过（88个唯一测试，因旧导入发现重复8个既有测试；最终包仅修复测试发现方式，实际发现88个；原完整测试文件保存在 evidence，修正后18个含旧8与新10的独立测试在 experiments/aot-v11-tests.log）。另有 C++ SDK、旧图和71个 VM 断言。mini 自举固定点650条指令/26槽，Stage1=Stage2 SHA f1eeb06879fcf112cc7ab6a64366daafd7e752e7776ccc18b8c70b6e8748e52a；实际held-out 5050、改程序2500、改规则固定点f5a88f26f00e5839b80050a91edd6945e3997bd5a735ed1ccbba043199bef315 且63→7，非完整编译器自举。
原生独立异步 ELF 100000 普通/100000 等待任务逐条验证（q1，768MiB/120s上限）：3.445s/6.596s实际墙钟，1.428s/3.096s执行段，峰值349600/357480KiB，2300018/2500018实际native ticks，结束 active/ready/scheduled=0；首次编译66.27s/61.87s。最终打包前无运行时源码改动。
