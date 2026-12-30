# 从真实错误草案自动定位两个消费端口连接

命令：
`bind standard-locked-observed-connection-repair --workspace WORKSPACE --pin PIN --request REQUEST --request-sha256 RAW --draft DRAFT --draft-sha256 RAW --output NEW`

REQUEST schema=`bind.standard-locked-observed-connection-repair-v1`，仅
workflow_goals、final_goals、family=`two-current-draft-distinct-record-receivers-cartesian`。
独立已经批准工作流目标选择明确的直接消费函数和 i64 输入端口，独立最终
值目标另外明确。DRAFT 是既有完整错误程序对象。用户不用填写 NodeID /
PortID、旧值、正确引用或预选赢家。

从草案自身的两条静态调用和记录字段读取、当前稳定索引唯一定位两个
receiver leaf。两个已有不同引用自然形成四个显式候选组合；原权威
仅用于确认同一稳定结构、允许的两叶编辑、库锁和原 Gate，不作为已知
正确结果，不运行原权威来推导期待。完整草案必须只含上述受支持的局部
变化，否则停止并返回 UNKNOWN。

先冻结家族，实际运行错误草案，以原独立工作流目标对齐真实 source、
独立 checked IR、同一实际调用端口及发生顺序。当两处实际稳定消费
位置各自有独立期望冲突，且独立最终值与原 Gate 也拒绝草案，才用原
有限候选检查器验证所有四组合。恰好一项通过完整独立目录及原 Gate，
并恢复全部真实冲突锚，才给只读草案。弱工作流即便金额错误，但若所见
价格相同、不能识别两处位置，就 UNKNOWN；不声称未测候选已经多解。

AI 可读 alignment-view.json 与本地静态 alignment.dot/svg 来自该次
真实观察及独立已批准输入。实线只代表真实调用发生先后，虚线是期望
和实际比较，不是任意数据因果。不同输入的独立最终金额测试在另一区域
（带 goal ID / input hash），不连接到上方调用链。候选未执行用灰色。
不自动批准、提交、不返回出版 token，不改变原程序权威或独立 GoalStore。

实际范围：8包152定义、9907稳定节点的订单收货结算程序。两个既有
同型价格记录引用连接交换；强8次调用目标识别第3/4次独立期望冲突；
另一个32PO64receipt月结输入的精确独立金额目标与原25 Gate实测。
四候选中仅一项全部通过。不是任意字段、任意并发、动态调用、完整流
程或所有因果关系；不存在全局唯一改法的保证。
