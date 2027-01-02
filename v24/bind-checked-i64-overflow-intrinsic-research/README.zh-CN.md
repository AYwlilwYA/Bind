# G09：checked i64 算术的更紧凑 LLVM O2 研究

这次不是减少原校验、跳过指令计费或修改业务图。针对实际 V159 纯值算术后端，发现原 checked add/sub/mul 把两个 i64 扩展为 i128、做宽运算和上下界比较；在已经验证过的 O2 产物里，LLVM 仍留下与高半部分相关的 adc/sbb/sar 机器指令。

[最小源码差异](intrinsic-lowering.patch) 仅把这三个 signed-i64 checked 算术展开换为 LLVM 19 的 [signed arithmetic with overflow intrinsic](https://releases.llvm.org/19.1.0/docs/LangRef.html)。该 intrinsic 同时返回低位结果及有符号溢出标记；在溢出分支仍返回原错误，只有成功路径使用结果。原输入、稳定参数身份、调用/错误顺序、每条原操作的 volatile fuel 检查和扣减、Gate 及 ABI 均不变，没有使用不检查溢出的 nsw 算术。

## 真实小型验证

同一已接受 V159 r2 的原 checked schema1 IR（SHA f1e926a98062bfcac4f0f8d010fb29a7eb6279b4f07609e0a06dc967438afc96），重新用原 core 独立 check-ir，原 LLVM lowering/真实 O2 重生成对象与历史通过对象逐字相同。候选和原版的逐原指令 lowering witness、所有 fuel/tick 行逐字相同。两者均经过原来未修改的 ELF 和独立 machine stack verifier；没有扩大机器指令白名单，最大栈证据均为 8 字节。

| 同一算例 | 原宽算 O2 | intrinsic O2 |
|---|---:|---:|
| 真实机器指令段 .text | 517 B | 431 B |
| 独立 GNU 解码行 | 166 | 142 |
| adc/sbb/sar | 4/1/4 | 0/0/0 |
| imul | 1 | 1 |
| jo/jno | 0/0 | 2/1 |

实际机器指令段减少 86 字节（约 16.6%）。这不是运行耗时：**本次没有计时，不能据此宣称提速 16.6% 或整体编译/运行更快。**

本次只取之前 1,750 输入矩阵中五个语义类别 × 十个预算的每格一条，冻结 50 条：5 正常、15 溢出、30 预算不足。原/候选真实 native 对同一原独立 checked C consumer 合计 100 次机器对照，状态、输出、剩余燃料以及缓冲哨兵全部一致；两者分别通过原 3 个无效载体控制。45 个正预算输入实际重新运行原独立 checked IR，结果/错误和步数一致；另外 5 个零预算输入只比较本来的 native/C ABI 行为，因为原 Core 命令外部预算参数要求正值。原 V159 已有独立业务 Gate 和旧版本的完整测试保留，不冒充候选在本次小验证中重新通过全套 1,750。

## 复现源码边界

只对自己已取得、真正由原 Core 独立 check-ir 验证的同一输入、精确原 [V159 lowering 源码](../bind-v159-ordinary-llvm-update/current-v159-source-overlay/llvm_lower_ordinary_i64_schema1.py) 使用该研究差异。其原 SHA-256 为 50fc28f98316c16cde35872934e47fc9cf93fcd0a50c28411ef3101492440d2d，差异应用后的 SHA-256 为 b3afc5eafbbc6620966b081451b1b3e05db6ae999339d4ea372a669614f944ed。把原源码复制到新的独立目录再应用 patch，不修改正在用的正式编译器。仍使用实际原独立 IR receipt、revision 2、固定 LLVM19.1.7、原 ELF/机器栈检查和原 C 调用对照；不要自行伪造 receipt 或放宽 verifier。

这只是低空间下的一次小型 detached O2 codegen feasibility proof，未测试候选 O0/O1/O3/Os、完整 1,750 样本、更大真实程序、所有错误优先级组合或运行耗时。仍没有纳入正式 compile 路线。后续需要有足够资源后完整原业务规则/矩阵及独立新业务程序测量，未完成前不得宣称已经具备普遍性能改善。本目录只发布原创源码差异及指南，不公开实际 checked IR、机器对象、私有原始证据、工作区或授权数据。
