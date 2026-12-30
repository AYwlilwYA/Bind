# 同一工程的普通修改与独立业务规则更新

这是原 Bind 0.1 项目和原 Gate/CAS 的扩展工作流，不是额外语言标准。

假设某个程序原先使用业务规则 A。你可能修改程序让它更简明，但并没有改变公司的业务要求，就应该在同一个规则时期内提交；不应因为重新运行或更换代码而制造一条新规则历史。只有明确独立审阅业务规则 B 的内容，才使用原 policy-epoch-transition 流程。

旧规则时期的完整历史仍能用原只读恢复入口核对。想在旧定位文件对应的当前工程接受普通编辑，必须有精确的旧 locator、当前 Pin 并明确选择采用：

    bind project policy-epoch-adopt --locator <旧时期定位文件> --pin <当前Pin> --directory <新的定位目录> --allow-ordinary-edit

此步骤不修改原数据库与业务规则，不是暗中迁移。第一次明确规则变更时原 policy-epoch-transition 也支持显式 --allow-ordinary-edit；已存在的时期不得通过重复转移命令偷偷获得额外权限。

经明确采用后，原高频普通命令支持显式时期定位：

    bind project run --locator <精确定位> --pin <当前Pin>
    bind project preview --locator <精确定位> --pin <当前Pin> --request-file <明确编辑请求>
    bind project commit --locator <精确定位> --pin <当前Pin> --request-file <明确编辑请求> --preview-token <实际预览令牌> --next-locator-directory <新的目录>

只有实际原完整 Gate 与 CAS 均通过才产生下一版代码和新的准确定位；同一规则时期的业务批准及历史不改变。旧 Pin 不得用于当前写入。若提交已生效而新定位/Pin 输出冲突，依据原真实回执和 policy-epoch-read 读取确认为准，不重复提交。其他普通及明确批量项目的原入口不变，不得把恢复定位用作编辑权。

实际独立合成工程已经完成同一 Store 四个代码修订、三个独立规则时期：[1,2,2,3]。其中 r2→r3 普通编辑执行原完整 Gate5，没有增加规则时期。真实历史恢复、错误业务结果、旧 Pin、前置材料变更拒绝；另一个独立工程在实际普通 CAS 和后续规则变更 CAS 后注入 Pin 输出冲突，两次均恢复同一真实已接受版本，原冲突文件保留。

这是有界真实工程证据，不是任意规则自动批准或任意业务证明。
