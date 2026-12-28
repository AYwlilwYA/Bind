# Bind Native V1.1 第一阶段收尾工具

从 V1.1 源码根工作，原 V1 和冻结 Python VR 不修改。完整源码需要 C11/C++20 编译器、Linux、SQLite 运行库。所有外部服务示例均为本地模拟；无网络/支付依赖。

## 真实 C callback 能力
事件适配由显式授权的本地 C provider 提供，非图自授权、非 Python callback 预设值。图内 BindEvent request_i64 是有类型的外部调用；同一 graph 随后 wait 到受保护的 event ID。

    make -j3 all
    build/bind run examples/native_callback.json --args '{"input":7,"timeout":10}' --allow-callback builtin-c.i64
    build/bind compile examples/native_callback.json build/event-example --scheduler
    build/event-example --args '{"input":7,"timeout":10}' --allow-callback builtin-c.i64

预期 actual event 21、虚拟时刻4；即使已有普通 builtin-c grant，不单独授权callback也失败。图外普通 --post 无法伪造保留 callback event。跨线程C callback通过类型/身份/令牌/期限桥进入真实调度器；普通C与event provider.o 各自真实 SHA 固定，AOT不重新翻译已认证对象。取消、超时、错误类型、跨上下文、重复及释放证据另有SDK/ELF负对照。

## 独立业务验收与受保护版本
    build/bind snapshot examples/validator_inventory.json --validator inventory-capacity-v1
    build/bind bind examples/validator_inventory.json --path '["defs","reserve","body",0,"value","value"]' --value 4 --expect 1 --validator inventory-capacity-v1

第一条建立正确候选，返回包含业务验收凭证的 snapshot 包络。第二条独立演示有效 cap4；cap9 虽能通过普通类型检查，违反独立业务oracle，必须E_VALIDATOR_REJECT，不发布候选。实际命令里希望接续同一store：保存第一条输出的 snapshot 对象为base.json，再从它bind（保留原 store_id 与修订链），并显式传原外部可信 ID：
    
    build/bind bind base.json --path '["defs","reserve","body",0,"value","value"]' --value 4 --expect 1 --validator inventory-capacity-v1 --expect-store ORIGINAL_ID

受保护包络读取/编辑均需显式匹配 --validator，不能将包络里的ID视为授权。--validator-timeout-ms 为协作期限，最大60000；没有强制杀死非合作validator。--expect-store 才是调用方外部身份pin。保留同一protected ID却删掉receipt并重算transport hash必须拒绝；若攻击者任意改完整ID/内容，它已是不同身份，纯hash不是签名或敌对来源认证。不要把候选自带元数据当外部信任根。旧9字段普通snapshot保持旧行为，显式adopt到受保护政策产生新的身份。

## 原精确闭包链、Scan
    make build/test_v11_legacy
    python3 -B experiments/v11_legacy_oracle.py
    build/test_v11_legacy

冻结源 legacy_combined.json SHA256 69b440474fd490693139b414f96bbe6d703b366e47d115a09087f71c7fc8ec94；需要相邻 ../bind-vr-frozen-1241 或 BIND_VR_REFERENCE 绝对路径。Python 前者只执行原两个未修改测试并观察原20 AST tick，不计为native行为。后者不启动Python，实际C++ checked native Scheduler/VM执行同一图、同样值、真实上下文取消、共享capture及完整回收。原20 AST tick 与 native指令数不可等同：native18是源语义等效的内层len(row)参数前，native20已经完成len(row)尚未读首个item。两点都实际调试/取消，独立Scan正常found。

## 全量封版命令
    make -j3 all build/bind-mini-run
    make -j3 test
    python3 experiments/native_composite.py --tasks 10000 --workers 8 --output build/composite-v11
    python3 experiments/bootstrap.py --output build/bootstrap-v11 --try-aot

test 通过实际 native CLI、C++ SDK/VM、编译ELF和独立耐久worker编排测试。记录精确结果和失败，不将95行为映射当95个独立pass。正式整语言自举属于下一阶段；现有mini自举仍只说明小范围闭环。
