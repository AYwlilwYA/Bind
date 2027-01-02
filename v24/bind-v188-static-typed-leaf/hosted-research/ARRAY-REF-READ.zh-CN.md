# 实际 C 局部 byte array_ref 读：严格研究修复

已有正式 c-gcc14-byte-memory 支持固定局部 byte stack array（此例仅一维）、显式有限区域与写/读；正式原 adapter 实际拒绝直接 a[idx] 的 GCC array_ref，指针加法后 mem_ref 写法才已验真。新的 c_array_ref_read.py 仅独立研究候选，不修改原正式工具、标准或注册。原 exact memory_ingest/SSA/scalar-dependency/core 锁、真实GNU11 freestanding GCC输入与完整闭包/类型/CFG、原 bounded-memory检查均保持。对真实 SSA array_ref assignment，仅当处于原已证拥有本地 byte stack region 的 scalar root、目标u8、明确已声明的固定数组 extent、actual index为u64（或实际非负合法常量）时，复用原 ptr_operand 的 checked region add 和原 checked byte read；同时扩展原 clobber 后 memory continuation检查到 array_ref。其它 shape、签名、未证区域、逃逸、外部地址/host/ABI一律不新增许可。

实际正例原已公开 rejected-array-ref/local.c 与其原 manifest：正式原 adapter 拒 unsupported actual typed GCC memory assignment array_ref；新研究候选用真实相同源码/manifest重新 official compiler，实际 SSA gimple_assign <array_ref, _4, a[idx_11(D)], NULL, NULL>，随后真实 CLOBBER(eos)。ASTa69436a6589387c25c5c4c076aa379f8d7ea38984b15f5506798c6368244ad51、SSA4b2def7669a6e3f59bda325c499000cd0f19da48e2ac6558c71c7e03674d641c。实际原 core check GO；实际 2 byte stores / 1 read / 0 explicit pointer add / 1 terminal lifetime / a extent2；独立 IR check GO 48a67ec28eed654e14bd3a719e2554611578e266cd20c95bb405a3c3deb7e3db、wire45ee0ff9cd1593aadb3eff7d3d27453b0ec16a51180d77937a33427c1e76800c。不同 SSA 与之前 pointer syntax 路线不宣称图/IR hash相同或普通正式入口已自动修复。

同545组定义域输入，直接 a[idx] C GCC/UBSan 和新候选 source/独立IR四路线2180次，与独立 (x+idx)%256 全一致，与先前指针写法同oracle，Bind steps一致。未初始化与越界4组×两Bind路线8项E_BOUNDS，故意非法的 C 输入不运行。实际 -MM只含直接 array_ref 源和固定 kit driver.c。新错误shape signed long idx 同样真编译 array_ref，实际 SSA9dc134f97cea20b11ec5107aa4f42105af11d4fc79179c63e22c8229302c8942，被严格新guard actual unsigned64 direct array read index required 拒绝，无图。真实原失败/新正反compiler evidence保留；成功编译二进制逐字解压核验后保留gzip。本次没有创造新正式标准项目、业务批准或 C ABI。

## 复建
准确原 kit/GCC14，c_array_ref_read.py 位于 hosted-research 根；原已发布 rejected-array-ref/ 正例目录不变（对正式旧入口仍拒）。本研究 bad-signed-index/、test_array_ref.py 放 array-ref-read/。使用全新外部输出路径。实际候选CLI末尾额外 research_candidate/formal_standard_registered=false 是明确标注，不变更原编译证据 receipt。

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/bind-arrayref-test.XXXXXX)"
    python3 -B "$R/c_array_ref_read.py" "$KIT" "$R/rejected-array-ref/project.json" "$T/new"
    DRIVER="$KIT/bind-c-gcc14-byte-memory/authored/driver.c"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -MM "$R/rejected-array-ref/local.c" "$DRIVER"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 "$R/rejected-array-ref/local.c" "$DRIVER" -o "$T/gcc.elf"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -fsanitize=undefined -fno-sanitize-recover=all "$R/rejected-array-ref/local.c" "$DRIVER" -o "$T/ubsan.elf"
    python3 -B "$R/array-ref-read/test_array_ref.py" "$KIT" "$T/new" "$T"
    python3 -B "$R/c_array_ref_read.py" "$KIT" "$R/array-ref-read/bad-signed-index/project.json" "$T/bad" # 应拒绝

实际完整 original ingest/core/raw evidence 后，独立IR与source/IR运行借 memfd小内存文件，无新正式Store；定义C和Bind按同一输入集分别执行。错shape只保留失败，未执行。只公开原创 candidate、错误shape fixture及小测试/说明；原正例已公开，不复制源树。不得把研究输出混称正式批准或任意 C 支持。
