# 新输入的真实结构化独立观察（非 Gate）

复用之前实际接受的订单批次 r1，不修改已有6条具体案例。独立写下一个尚未出现在原案例的新输入及预期：[2,2,1] → values=[2,1]、counts=[2,1]、first_indices=[0,2]、inverse=[0,0,1]、duplicate_count=1。

公开 Git5b2f5cffcb4a0cefe2df6740a61bd44022d3aab3 的原正规current521 context下，用真实 bindlang 指定既有 locator/Pin、从新 args 文件运行原保存图。原 checkedIR 临时副本此前已清理；此次从保留真实 translate gzip stdout 的完整原哈希验证后 canonical 重建同一确切IR SHA9eb9585dd6414118b69cd487562addf4b2ecb721590ec36bf83b73666703dd52，再交给实际原Core独立 run-ir 执行同一输入。两次原真实机器执行均得到上述完整独立预期和224步，effect0、无宿主权限。

使用已公开 structured_relation.py（SHA3709d1…a996）和原手写 order-relations.json（SHA7f4ce6…ae43）分别观察两次实际结果，均 MATCH，关系求值452步。原数据库、Pin、策略、locator在此次新观察前后逐SHA不变。成功临时IR可由原保留真实translate回执逐字重建，核对后释放，其重建来源及实际原运行压缩回执均保留。无新Store、无业务新批准、未执行完整Gate或回放旧六例；只能证明这一明确新观察，不是所有输入证明或已集成普通统一观察命令。
