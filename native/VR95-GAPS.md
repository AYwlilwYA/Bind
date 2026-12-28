# V1.1 原生行为映射：关闭原V1六项缺口

原V1的84直接行为、5安全接口不同、6缺口见 VR95-GAPS-v1.md。本轮 VR95-MATRIX.csv 更新为90项直接行为对应（E）、5项 native 防线已验但接口不同（I）、0项原定义未映射缺口（G）。这是一张**行为追踪表，不是95个独立原生测试全部通过的计数**。封版通过与否以根任务统一clean build与测试日志为准。

## 六项直接闭环、实际证据和边界

1. **嵌套事务/回滚/再入**：native SDK实际嵌套savepoint，子提交只合并父，不提前发布；子失败/读取集回滚，外层失败/取消/冲突不漏；不同store同线程再入拒绝。test_nested_transactions.cpp 的 original_nested、nested_conflict、cancellation_and_deadline、parallel_savepoints。语言层nested atomic继续像原VR一样明确拒绝，而静态检查后的helper在同一个外层事务执行，VM/AOT保持一致。不把宿主SDK嵌套回调误称新Bind语言嵌套atomic语义。
2. **真实OS线程期限join**：native ThreadGroup.join(timeout) 实际等待非终态期限，超时后可继续操作任务/取消/再次join；seal、注册producer、边界100次竞态不伪造完成。test_nested_transactions.cpp 的 timed_join。不能强行停止不合作OS线程。
3. **真实有类型宿主callback**：同一 checked BindEvent request_i64→wait graph；本地C provider实算3×7=21并实际跨线程调用typed SDK，真实scheduler/AOT续跑；time4。test_event_bridge.cpp（builtin/typed/cancellation_deadline）及 test_v11_tooling.py、test_aot_v11.py。独立授权、错误type/令牌/context/version/event、重复、期限、取消、普通post伪造保留event、atomic外效拒绝；provider对象SHA固定。不是任意不受信任函数指针或任意代码注入。
4. **外部验证器**：独立可信只读候选callback，结构lower之后、实际CAS发布之前验收；拒绝/抛异常、协作期限/取消、回调再入、并发候选各自验收但唯一CAS胜者。业务例明确143个有限输入对，cap6→4有效，cap9/3尽管静态良构却实际拒绝。test_validators.cpp 和 test_v11_tooling.py。保护ID携带policy指纹；删receipt重算SHA保留同ID拒绝，外部--expect-store固定原身份后改ID拒绝，可信policy重新验证；单纯hash不是敌对来源签名认证。非合作validator不强杀。
5. **原完整复杂闭包链**：test_v11_legacy.cpp closure_chain 直接读取原图SHA 69b440474fd490693139b414f96bbe6d703b366e47d115a09087f71c7fc8ec94，不增加wrapper definition。Demo16/26；两真实Make并发返回Ref，a兄弟共享真实cell、b独立cell；a.f(3)16→set20→26，b.f(3)106；n500/n20两个原native closure激活，q1实际40 dispatch切断（各20指令、递归进入F），x终态取消不继续、y310；a.f(0)仍20。最后同Scheduler同Heap quiescent切换q1000以避免无意义逐tick大深度alias刷新，n10000真实50005020、峰值10001；保留result期间heap8，释放全部11个root结果后heap0，实际closure/cell无存活。Python原40 AST tick与native40 lowered dispatch是不同计数，不声称内部暂停完全同一条表达式，但相同输入、双根仍活、实际取消及完整后续值精确对应。
6. **原精确Scan**：test_v11_legacy.cpp scan_chain 原同图、原4个输入与reason/value、1000项Scan原中途取消、独立Scan found、原独立错误边替换，旧图fault仍error/新图from-handler、found不变。独立Python原20 AST tick暂停于内层 len(row) 进入前，row_index=0、row长1000、cell_index=0，item未绑定。native真实 debug/roots显示语义等效18 dispatch停PC20（row参数load前，operand[0]），另精确native20停PC22（len已得1000，operand[0,1000]，首item未读）；两个直接VM均实际取消后不再执行，真实Scheduler精确20 dispatch后取消同一个Scan实例、另一根仍正常、终态不被改写、heap0。不是用其它递归测试代替。

## 原5项接口差异仍明确
- native封闭内建primitive目录与显式typed imports，不能动态注册任意Python语义。
- 真实受信任C状态/非法返回/C++ adapter异常变为 E_FFI_CALL、E_FFI_ABI、E_HOST；底层防线证据齐，旧Python E_RUNTIME非相同码。
- C能力有界独立marshal buffer与immutable Value，不把任意Python容器callback接给程序。
- heap边由不可变Value/closure捕获导出，不允许独立手工可变edge数据制造第二权威。
- 新合法语义对象/null解除overlay实际验证；未知任意顶层map创建不属于合法原生program。

## 保持诚实的范围

AOT异步编译续跑、旧70 CLI/6 C++、19原生durable、10万动态图、BindC已编译机器码复用、小范围源迁移、mini自举都需要根统一回归。V1.1只完成第一阶段剩余能力，不等于完整自举、大规模C++/Python迁移器、完整包管理器、BindAndroid/Windows/Web平台实现，也不等于任意活栈透明持久化。外部生产环境/设备/未信任二进制不在验收范围。
