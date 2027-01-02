# C11 共同研究入口：有限无环私有调用图

在已公开的一/二 static 函数候选上增量扩展。之前 2500ed4 中的原候选对同一个三 static 源真实拒绝 one/two static declarations; compiler must prove exact private function set。新的 hosted_c_static_dag.py 对已有1/2函数严格委托旧判定；真实 retained single/double AST/SSA 再检验，新旧所有 checked wire 对应函数定义逐结构完全相同。3..8 函数为新明确研究范围上限，不是八函数所有语义都已验证。

新分支要求每个实际 static 函数都属于同一 translation unit、词法 static 数精确等于 compiler assembly private symbols、实际 AST 和 SSA 私有函数集一致，当前 root 可达所有函数。root 仍为原 readonly byte span + LP64 length/scalar return、实际 CFG DAG、真实 length>offset 支配每次指针加法和读取。helper 必须全部实际 u64 标量、单 u64 入参/返回、实际 CFG DAG、仅已证 unsigned total expressions、无数组/implicit extent、指针/内存读写或外部效果。所有调用基于真实 GCC SSA direct call，参数和结果实际 u64，已知私有 helper，不调用 root、无未知/递归；全 call graph 通过DFS无环且全可达，最多16个实际 call sites。原 memory_ssa lower 生成稳定 Def/Port 并共享受检 memory carrier；逐函数核对实际 metadata、确切 call graph、helper 不触及 memory、root 无写。原核心、独立IR、源类型检查、业务门禁不更改，不注册普通正式转换入口。不支持 arbitrary C、指针 helper、外部 C ABI、递归或不受证控制流。

## 实际三函数与反例
自编 dag.c 实际 root combo 检查 n>2 才读取 p[2]，调用 scale，scale 实际调用 step，step(x)=x+1，scale(x)=3*step(x)。真实 C11 GCC AST998978e0841d5048499d60b016b40400739aafa7268d018e3fb55ace0477a56a、SSAd33270398ff47a73f458075a3014e75cbc6e1e98f42afa97b6d7fe8990da24d0，21精确依赖。actual call graph combo→scale→step，三个 stable def，原真实 call carrier 保持。真实 core check、独立 IR、正式 standard preflight均GO/effect_mask0：wire53c355e52b90131bee9dc8af0f951fd8b569c72522db81f78d90f53ecc32fa6e，IR6f247fa4b928ad14ea95ab6d6fa0ea70a90cb3cefc34356be64094bf823f9abc，standard a32447d0f1159a3bf29d0e0d87689da6edabfa8b1710d085d827a80d74ad0627。非业务接受。

同一324组输入（0/短/all256单字节值组合/0..64随机）×实际 GCC C/UBSan/Bind source/独立IR四路线1296次全部与独立长度判断+3*(p[2]+1)一致，Bind source/IR steps相同。实际 -MM 确认 C 探针含本例 dag.c，不误用旧 combo。真实未读初始化控制4次通过，实际读未初始化2次E_BOUNDS拒绝。实际 recursive.c 编译后 SSA 真实存在 step self-call（gimple_call <step,...>），新候选在完整 call graph DFS 精确拒绝 recursive/cyclic actual private call graph，无图，未执行该反例。原拒绝、反例、所有真实捕获留存。无全 C 匹配、任意 helper/ABI、8函数穷尽或业务 Gate 成功声明。

## 新环境普通单入口
保留 hosted_c_static_dag.py 在 hosted-research 根（原共同入口及锁定上一阶段候选原位），dag.c/recursive.c/probe_dag.c/test_static_dag.py 放 static-dag/。仅使用准确 V186 kit/GCC14/头锁；输出外部新目录。

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    D="$R/static-dag"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/bind-static-dag-test.XXXXXX)"
    python3 -B "$R/hosted_c_static_dag.py" "$KIT" "$D/dag.c" combo 64 "$T/new"
    cp "$D/probe_dag.c" "$T/probe_dag.c"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -I"$D" -MM "$T/probe_dag.c" # 必须列出本例 dag.c
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -I"$D" "$T/probe_dag.c" -o "$T/gcc"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -fsanitize=undefined -fno-sanitize-recover=all -I"$D" "$T/probe_dag.c" -o "$T/ubsan"
    python3 -B "$D/test_static_dag.py" "$KIT" "$T/new" "$T"
    python3 -B "$R/hosted_c_static_dag.py" "$KIT" "$D/recursive.c" combo 64 "$T/recursive" # 应拒绝

成功 receipt 记录 actual_call_graph；仍需用户独立业务规则/原 plan/start/Gate 真正接受程序。本次真实实验用已锁20头只读 staging、核对实际21依赖，原 core/独立IR检查后立即逐字可解压验证并保留成功 graph/IR gzip 副本以节省临时容量，实际标准检查仍执行；旧正负原件、失败与真实 AST/SSA全部留存。新环境正常入口完整 pinned staging 和输出复制仍需足量空间，未额外重复整个新目录工作流。

只公开原创候选、fixtures、探针和测试说明，不公开捕获、系统头、程序图/IR、二进制、Pin/DB/业务凭证。
