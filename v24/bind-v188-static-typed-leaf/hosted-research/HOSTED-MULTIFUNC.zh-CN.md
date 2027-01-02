# 共同 C11 研究入口：两个私有函数的实际组合

此前原 hosted_leaf.py 连第二个 static 声明就拒绝。现候选 hosted_c_multifunc.py 保留已证单函数共同入口，只加一个有限分支：一个实际 readonly byte-span DAG root 经真实 GCC SSA 调用一个同translation unit的私有纯 u64→u64 helper。真实 source lexical static 数量必须精确等于 compiler assembly private function symbols（一或二），实际 AST linkage、SSA函数集均精确相同，入口显式选择，绝不把 static 伪作导出 C ABI。仅支持一个实际直接 call，参数及返回实际同型u64；helper 的全部声明均u64，DAG、无指针/内存操作、存储、调用及递归，只允许原已证 unsigned total scalar operations。root 仍用 actual n>offset 支配证明；只有先独立验证该确切 call 时，才允许它存在于 root proof。原 lower 自带稳定Def/Port、同unit直接call、checked memory carrier：helper 不读写它，实际 root/leaf 元数据核对。不是一般多函数、递归、共享状态、任意 C/ABI；不修改正式工具、不注册、不接受调用者 raw AST/SSA。

实际自写 combo.c：输入长度<=2返回0，否则实际读 p[2] 后调用 scale(x)=3*x+1。原入口真实拒绝 only one static function; no static local/global storage。新候选实际 C11 GCC AST cca4cb30385de307360a99d85f9ec2872c07769b948bfecfb22a8ad5b70071d4、SSA2ad14ba5b93257cda798458a8626c3e7e23287425c2ba2fc03cd1bf9a2265f99、21精确依赖。实际原lower呼叫同unit private scale，block4、stable target C.HostedResearch.source@1::def_a1e30b120fe6d0b55943577c9be33302、one_shared_memory_state=true；wire501e1c99d4fda18099a43e4a21e2cb1d765bcbdc08f37fcd241a57600b0722a5、checked IR9b7383e99b63eadea31ac23ae65d5109ca88709318a069768b20fb4e59568d8c、standard e42bae14553d29f082ca0c33e6c108cffcb983f7fbd3ccd6b661f0b54408b779，原core+独立IR+正式standard preflight GO effect0，非业务接受。同一324组输入×真实 C GCC/UBSan、Bind source/IR 四路线1296次与独立预期完全一致，Bind两路步骤相同；4实际未读地址未初始化成功、2实际读地址未初始化拒绝。独立 C 探针实际 -MM 依赖仅 probe_combo.c 与本例 combo.c（SHA d537271a…），C普通和UBSan编译及运行成功，无 stderr。C 对照为后续独立补验，未重新构造已证图或业务 Gate。

实际 bad.c 把 helper 改为 const byte pointer 并读 q[0]，真 GCC AST5414087d5cdc10423baa781fc7fbff778ce1ef61765fe8703a67e6bdeb5024f8 / SSA23ca40da2e880574e4d842a5adbf77b339f4cf7c341a08ce12d9df45c9755762；严格签名拒绝 exact private u64->u64 helper required、未生成 graph。未声称这段 C 本身有UB；只是超出新研究范围。最终另加强词法static计数与真实 compiler function symbol数精确相等，真实正/负两捕获均只读核对2={scale,combo}（词法、assembly、AST、SSA同集）。最终严格入口重新执行真实捕获 proof/lower，正例两个实际函数定义与之前已检查 wire 完全相同，负例仍以相同 helper 类型错误拒绝。首次实现有源码锚点匹配失败，保留初版原件并修正；完整正例/负例编译时使用了不带最终计数收紧的同一候选，最终额外计数在真实捕获上再次核验，未重复大图。

## 调用
保持 hosted_c_multifunc.py 在 hosted-research 根，两个 fixture、probe_combo.c、test_combo.py、test_combo_c.py 放 multifunc/。正常固定V186/GCC14/头锁环境：

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/bind-multifunc-test.XXXXXX)"
    python3 -B "$R/hosted_c_multifunc.py" "$KIT" "$R/multifunc/combo.c" combo 64 "$T/new"
    python3 -B "$R/multifunc/test_combo.py" "$KIT" "$T/new"
    cp "$R/multifunc/probe_combo.c" "$T/probe_combo.c"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -I"$R/multifunc" -MM "$T/probe_combo.c" # 必须列出本例 combo.c
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -I"$R/multifunc" "$T/probe_combo.c" -o "$T/gcc"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -fsanitize=undefined -fno-sanitize-recover=all -I"$R/multifunc" "$T/probe_combo.c" -o "$T/ubsan"
    python3 -B "$R/multifunc/test_combo_c.py" "$T"
    python3 -B "$R/hosted_c_multifunc.py" "$KIT" "$R/multifunc/bad.c" combo 64 "$T/bad" # 预期拒绝

受临时空间限制，本轮真实编译复用既有已锁20个只读系统头 staging，实际21依赖核对与原下游全部执行，成功真实 graph/IR/standard 逐字可解压校验后压缩保留；没有在新环境再次完整复制普通目录。只公开原创源码、fixture、测试与说明，不公开原始捕获、图/IR、头文件、凭证/Pin/DB/批准。
