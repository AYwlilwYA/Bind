# URL Reference 完整显式锁补充（不改语言核心）

V113 原示例锁覆盖所选入口的执行路径，但 Percent@1 的另一个未被该入口调用的导出 percent.decode_text 静态引用 Std@9::bytes.decode_utf8。原普通项目生成直接 PortID graph 时会检查所有提供的包定义，因此原三依赖 app lock 实际 E_REFERENCE（exact static target definition），不是 URL parser 或语言核心缺失。原 V113 源包、原锁及拒绝证据均保持原样。

本补充明确添加原精确 Std@9 一项：review.complete.lock.json 是原示例三项原行完全不变+Std9，Reference.complete.lock.json 是原直接库两项+Std9，与已经实际成功的 V113 ordinary project library plan Bind.Url.Reference@1 --entry resolve 的锁一致。四项 app lock 是 Percent1/Std9/Url1/Reference1；直接库锁三项，无新库坐标或原语、无修改旧批准。实际原无 Store 的标准 locked formation/PortID direct→wire 精确逆变换已通过，原三项仍实际 E_REFERENCE。既有 V37 typed source check/run 使用完整锁的中型24项结果17成功/7拒绝，checked IR及461132ticks与旧选中入口完全相同。隔离独立合成项目现已原普通 Gate9、实际源及独立 IR9、原生 Gate9 和独立原生运行9全部通过；错误同类型业务预期 E_VALIDATOR 实际拒绝，未产生已接受的错误项目。中型24项 461132 步，最大32项 719020 步，均无 host。

使用原 Example.DocumentLinkReview@1.json 和新的 review.complete.lock.json，DIR应实际含四个精确包；普通开发阶段可用原 project library prepare detached 或直接原 standard init 携带新独立业务策略与显式已审查 digest（本版已在独立合成示例中实际复验）。不要在历史 Store 中替换锁，不猜规则，不修改原批准，不联网。
