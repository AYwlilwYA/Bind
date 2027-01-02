# 封闭i64输入、Bool返回谓词DAG：独立原生研究

这是一个明确的未支持语言类型扩展，而不是正式后端已接受新能力。
公开自写 `source-i64.json` 为两函数：eligible(input:i64,limit:i64)
通过稳定端口绑定调用 compare(amount:i64,threshold:i64)，两者
返回 Bool，计算 input < limit。原已实际合法物化的 unified524
ordinary detached LLVM O2 对它真实拒绝 E_TARGET_UNSUPPORTED，
原 signed DAG root ABI 白名单只允许 i64返回；先前i32输入试探
也拒绝，本实验不启用i32。原真实Core check、translate、独立
check-ir均接受该i64/Bool图，真实schema4 IR SHA
e8d5c82a69c37218265e17b6158dea8b7a9cdb2e068358b4b4ea89d56e4eb280，
含8条指令和稳定调用边[1,0]。

`bool-return.patch` 仅用于**独立研究副本**的原 lowering 文件。
增加极小的全Bool返回、全i64输入、封闭load/lt/call/end范围，原
schema4独立mixed admission、稳定边、原fuel计费、原端口/帧边界及
机器检查均保留。没有修改原引擎或正式ABI，没有输出新权威、注册或
接受图。其他类型、Bool输入、复合Bool操作、外部C ABI都未开放。

实际原LLVM19.1.7 O2优化前/后verify、原ELF审计无undefined及不可
执行栈、原signed optimized机器栈检查8B通过；对象744B，所有真实
IR opcode/path/稳定边逐一核对。原Source与独立IR分别实测49个
64位极值数学输入对，另4对燃料边界，共106调用全对；独立研究
机器码执行49对×10种fuel，490条完整状态/剩余fuel/Bool 0或1/
输出及左右canary均一致，另2个可访问对齐重叠carrier正确拒绝且
保持原字节。完整期望/实际记录SHA
14d062e459b2a66f036b05edfb199e3c689251d6d0f428055d3ea708a0fdc8d7。
本试验仅O2，不是全后端或所有Bool程序已支持。

## 独立复现边界

原公开文件为 `v24/bind-public-cli-release-v152-next/llvm_lower_signed_i64_schema4.py`
固定公开commit 22b7d37208e35e9fce59a37318be923aa86e28fa、blob
abe11e3b1ce0575b28b4b60cfcd262ff3f7c6b76，SHA
b8b8309474756a3541674e284c684d4a09c329f93d966fa4e2851bf024c29d23。
使用固定精确源码及原真正已验证Core、统一524源、正常LLVM19.1.7。
对 `source-i64.json` 先行原正常checker check、translate，按原
canonical JSON取得 checked.json，原check-ir精确核对SHA，保留
check-ir.json；原独立lowering读取此真实check-ir而非假造receipt。
复制原lowering至独立空目录，严格patch无fuzz生成研究副本（新SHA
de8172c9a34d79861e4afa2b28df2aaea2c391d4eb8a767e02e73d9e5f6deff6），
在同一独立工作目录运行 `python3 -I -S -B <研究副本> <真实源根> <IR_SHA>`，
然后原 `llvm_build_one.py O2`、原 `llvm_call_dag_elf.py O2.o <symbol>`、
GNU objdump -dw --section=.text、原 `llvm_signed_i64_optimized_stack.py`
审计实际机器码。仅当全部校验通过，在独立目录以 GCC -shared
-Wl,-z,noexecstack 链接 O2.o，再运行公开验证脚本
`python3 -B verify-bool-return.py --core ... --source ... --ir ... --lib ... --output ...`。
绝不能替换正式原lowering/关闭旧guard/生成假descriptor。一切真实
审计原始证据保留在本地，没有在GitHub发布私有收据、IR或ELF。
