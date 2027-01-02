# C11 固定偏移读取：窄研究候选

新例子 offset_scan.c：长度<=2返回0，长度>2才读取第0和第2字节并求和。真实 GCC C11 AST/SSA 下原 hosted adapter 拒绝 direct readonly byte induction pointer only。候选准入的是一个严格 DAG（非循环）、单私有 readonly byte span + 明确 length 的 scalar 叶函数；每个实际指针加法和真实 byte load 都必须有实际 length>offset 的唯一条件边支配，同一 const 基址、明确0..63常量偏移，无指针逃逸/别名、栈数组/隐式 access extent、调用/写入/宿主效果。现有 lower 与 core 不改；原准确 adapter hash锁、系统头锁、真实 compiler、原 AST/SSA/type/CFG/core/独立IR/标准检查流程不改。不是任意数组/指针或普通 ABI；仍是研究外围，不注册正式 C11 入口。

新候选真 GCC证据 AST04fd04a5c9319f8f668d641f814853ec3398cfea9570cf05013daf5d7655074f，SSA0699b9037b41e468e6416b4cec359ea930c4ba1482830a67112898f611c1cffc，21依赖精确。实际 BB2 false edge BB4 length>2 同时支配两个读（offset2、offset0）；effect_mask0，原 core+独立IR/正式standard preflight 真GO，仍未经独立业务接受。wire632ad6bb029fb7100d59e46111dd449d131623019ff78ba9c2da2ae888ba154e，IR82b8b3670d9b1046e04cc2637b2bac8ff35e4acd14c2eccc1cb5970d1a409056，standarde929339350ecd33544db0a2b2c446c6397027ffc02c58687e4a4bd2885a8a222。

独立324组（空/短长度、256种字节边界值组合和0..64随机数据）原C GCC/UBSan和实际新 Bind source/IR四路线1296次与独立长度判定和加法一致，source/IR steps相同。未读取的未初始化字节4 route成功，真正被读的未初始化字节4 route E_BOUNDS拒绝。反例 bad.c 把 n<=2 改成 n<=1，p[2] 的实际访问支配边不再可证明，被实际新候选拒绝 fixed read lacks actual dominating length>offset edge；未运行该UB输入。原拒绝/反例真实 compiler raw和失败证据保留。本正例成功图/IR/standard仅逐字可解压且核对SHA后保留gzip副本。

## 新目录复建
以下为固定 V186 kit/GCC14/头锁环境下的普通命令，原研究目录 hosted-research 内新增 guarded-offset/，将本例与测试放入该子目录。实际本轮为节约空间沿用了精确已存在的20个只读系统头 staging（前后核对内容与21依赖闭包）；未重复写整个输出目录，使用原候选准入/下游原链执行到真实标准预检，原程序输出与真实 C/UBSan 分别按同一独立输入集执行。新环境正常候选命令仍采用原完整 pinned staging；需足量空间，未另全量重跑。

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    D="$R/guarded-offset"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/bind-offset-demo.XXXXXX)"
    python3 -B "$R/hosted_leaf.py" "$KIT" "$D/offset_scan.c" offset_scan 64 "$T/original" # 应拒绝
    python3 -B "$D/guarded_offset.py" "$R" "$KIT" "$D/offset_scan.c" offset_scan 64 "$T/new"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -I"$D" -MM "$D/probe_offset.c"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -I"$D" "$D/probe_offset.c" -o "$T/gcc"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -fsanitize=undefined -fno-sanitize-recover=all -I"$D" "$D/probe_offset.c" -o "$T/ubsan"
    python3 -B "$D/test_offset.py" "$KIT" "$T/new" "$T"
    python3 -B "$D/guarded_offset.py" "$R" "$KIT" "$D/bad.c" offset_scan 64 "$T/bad" # 应拒绝

不得把拒绝试验源编译后执行。只公开原创候选、fixture、参考探针、测试和本文，不公开 raw compiler capture、Graph/IR、系统头内容、二进制、任何 Pin/DB/权限/批准。测试不是任意 C 语义或产业级兼容证明。
