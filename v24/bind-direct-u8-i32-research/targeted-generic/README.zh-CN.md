# 固定宽度整数补充边界：30 项原生研究

本目录包含自有 Bind 图、独立预设数学输入及预期、独立 C 测试调用者。使用上一级已经公开的同一 direct AMD64 生成器；不修改 Bind 0.1、原正式工具或其他项目。独立测试调用者不是由 C 替代实现 Bind 程序。

## 已实际验证的范围

真实原 V37 check、translate、独立 check-ir 已通过，实际生成 ET_REL 机器对象并独立检查符号、重定位、栈和 ELF，随后一次无 libc 的独立测试调用者实际完成全部30个预冻结用例。15个函数含14种显式数字选择分支和对应调用点，8个稳定参数端口；25项成功、3项溢出状态1、2项移位越界状态5。每次失败保留输出哨兵，实际 fuel 消耗与静态 checked IR 路径计算一致。该静态计算不是原 source 或独立 IR 的实际运行；本组30项没有执行后两条运行路径，不能计为三路一致性。上一级既有16项完整三路验证不与本组混算。

本组针对 byte/i32 常量及转换、位操作、checked 有符号乘法、wrap 字节运算和移位等有限边界。宽域73项事前计划仍未完整验证。没有第三方原 C 或其派生程序，没有 Linux BCD 直接原生运行、一般 C ABI、整系统链接或启动结论；不新增业务 Gate、Store、批准、正式安装或性能保证。

## 如何复现

先阅读上一级 README.zh-CN.md 的真实原工具身份、checked IR、入口符号、原生载体和失败语义。对本目录 aggregate-source.json 使用同一精确原 V37 check→translate→独立 check-ir，再用实际 canonical IR 和真实 SHA 调用上一级 freestanding_emit.py，所有生成文件放在工具包外的新空目录。不要修改 IR 或猜入口符号；从新 manifest 的 entry 对应 symbols[entry].symbol 生成 entry.h。调用者用与上一级相同的 freestanding GCC/assembler/linker 参数，直接复用 ../examples/start.S（没有本目录的第二份）。生成物须核对实际符号、重定位、ELF 栈与依赖；实际调用者输出30条二进制记录，每条32字节（编号、状态、64位输出载体、剩余 fuel，均为 Linux AMD64 小端64位）。用 CASES.json 对照编号、状态、完整载体与失败哨兵；成功或失败已消费 fuel 的独立静态检验另需基于真实 checked IR，不能从调用者输出倒推预期。CASES.json 是预冻结输入和数学预期，不是实际回执。

仅提供自有源码研究与自有合成案例；不提供机器对象、ELF、私有执行回执或权威。沿用原 MITNC 许可。
