# 原生O2审核：严格 SHLD64 imm1 + flags 全覆盖证据

原正常统一524对自写常量/重复算式/恒定分支i64 DAG的O2真实拒绝
E_TARGET_UNSUPPORTED，唯一机器decoder失败在0x20a、
`49 0f a4 c8 01`（shld $0x1,%rcx,%r8）。原拒绝对象及证据不改，
不执行原被拒对象。本次只验证独立新三组件审计，不修改原正式工具。

## 精确限制和实测

只支持REX.W、寄存器形式、无REX.X、imm8恰为1、不同的非RSP
64位源/目标。源寄存器不变，目标为
`(old_dst << 1) | (old_src >> 63)` 模2^64。CF=旧目标最高位，
OF=新最高位xor CF，SF=新最高位，ZF=结果为零，PF=低8位偶校验，
AF未定义。完整定义的5个flags在独立128位输入数学/具体与符号
oracle中1145组实际通过，原transfer精确目标更新及其他GPR不变
也逐项核验。包含12个坏编码/内存/其他count/CL/RSP/文本不一致等
实际拒绝。

原symbolic facts只追踪ZF，不将其余flags假定为任意正确：新完整
机器CFG证明每处SHLD必须立即fallthrough到实际64位寄存器ADD，
ADD不读旧flags并覆盖全部算术flags；其他情况一律拒绝，5个实际
flags liveness负控通过。原全部机器字节/operand/分支/CFG/ELF/
栈及独立除法证明仍必须成功。实际新完整审计207条指令，SHLD
pc522→ADD pc527，最大机器栈8B。独立重新生成的O2物理对象（不同
inode）在真实原Core/独立IR、原lower/LLVM before+after verify、
原ELF和新完整审计成功后，才在同一真实数学oracle执行146次，
24正常/21溢出/101预算，status/fuel/out及canary与原O0及期望
全部同SHA 1dc99ec4b4af412d0b334960a752315a9efa5373cc01267e608103dc4757e37b。
原拒绝仍保留。不是通用x86审核、任意SHLD形式、全正式O2范围或新注册。

## 三组件复现

固定公开commit 22b7d37208e35e9fce59a37318be923aa86e28fa下
`v24/bind-public-cli-release-v152-next/` 三件原源：

| 原文件 | 原SHA | 独立新SHA |
|---|---|---|
| machine_cfg.py | 47ae456df7c9307f3cc6e5f4c17f63c0b3fbe822e4306fdd39d043325030eeb8 | 2abf7009bcd0e4051cf3e70ae7f385c4cba8c11905f74b0e67df46c16ba6014c |
| machine_facts.py | 7f9f3fce942e1a0ea20fe630ee9bf86ec860c3b61e4db29172f434a8d900fc75 | 9526eb6360e55dd62c1efbbc4cccf6c637471bb2ec0bc21a67f96e994c6152d0 |
| llvm_signed_i64_optimized_stack.py | 6be422b227360219291a85d5ac52c9ed8fc5488af4229410636349068fd52d80 | 0e53a20b6e4d17485ce4dca5bf4306ee5f7c8dc49846593faf7a5c0b9829bbdc |

独立空目录复制以上三件精确原源，执行
`patch --fuzz=0 -p1 < shld-audit.patch`（只改独立副本）。用
`python3 -I -S -B verify-shld-semantics.py` 跑全部新语义/负控。
从公开
[常量优化源](../bind-llvm-constant-optimization-research/source.json)
用真正原Core fresh check/translate/independent check-ir，保留
真实canonical checked.json/真实check-ir.json；原lower
llvm_lower_signed_i64_schema4.py与原llvm_build_one.py O2
重新在独立目录生成新对象，同一原ELF审计、GNU objdump -dw
--section=.text；再用**新独立**三组件执行
`python3 -I -S -B llvm_signed_i64_optimized_stack.py O2.o dag-elf.json dag-disasm.txt`。
仅实际成功的新审计结果才能保存为 NEW-AUDIT.json，之后
`python3 -I -S -B verify-admitted-o2.py --object <fresh O2.o> --audit <actual NEW-AUDIT.json> --output <new result.json>`。
若任一原资格或新审计失败，停止，不链接执行。原正式loader不变，
本研究不安装或注册；首语义harness遗漏upper处理/首次独立原
loader导入路径不足的实际失败已保留，修正后真实测试通过。

后续同一独立小图的 O1/O3/Os 也真实生成、完整审核后执行，各146条；原 O0、新 O2 与它们合计730条一致。见 [五档真实结果](../bind-llvm-shld-five-levels/README.zh-CN.md)，原正式拒绝仍保留，未替换正式工具。
