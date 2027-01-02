# 混合 C 记录的已存在 i32 checked 算术操作数反向研究

原 mixed arithmetic forward 已支持同宽 signed int32 +,-,* 写入字段，但原混合记录逆向 emitter 对 fresh GCC/libclang 导入的真实算术 wire 实际 E_SCOPE: exact supported checked pure C expression。

本独立 reverse_mixed_record_arithmetic.py 锁定已公开精确上游 mixed reverse、arithmetic forward；沿原 manifest fresh C 编译/原 checked base/独立 checker IR/完整 registry 及 canonical reimport。不信任 caller origin。唯一新增许可为同一既有 i32 字段赋值的最外层 checked int_binary add/sub/mul 的一个 typed i32 literal 直接操作数（不是更改整个表达式）；原有操作符、overflow:checked、全部其它图字节和身份不动。严格原 signed int32 十进制 literal 范围；自然 C 仅生成同宽算术、原显式 (long)field 和真正 int32 literal。原 forward strict 同宽，无任意 promotion、窄化、任意指针/ABI、正式注册或业务接受。C 的 signed overflow 不定义结果：Bind E_OVERFLOW；自然 C 溢出负例仅 UBSan 检查，不运行普通 C UB。

实际公开 Mixed.Arithmetic 源 fresh 编译，base canonical a846c173864efebc42920786683a9416ddc48f2aea612cc2c4a80251bcf2eed4、IR fa6be11dc0372ae471da4ceaef4916d2cb41d730b8f7a705a2f4ca966f91c4a1。真实原 field F_7f2c0622cb2e7a835a905eff，合法 x=3..9 分支 count=count+1 改同型操作数1→4；新 canonical 3e546daa66f911b396d0d7285f3a2523f08285e6da7a6cfda79473c8178c0812，IR 9663020e53370a35cd66ea6c49a1ea6a84949899ad7ed66a0151811675caa7dd。生成自然 C 后实际 GCC/libclang reimport完整 wire/canonical/IR/field/function identity 精确相同。actual wrong typed i64 operand 被候选精准 delta 拒绝且原 core E_TYPE fixed integer operand width/signedness mismatch（同一次检查早先误用 standard wire 非 core transport 得 E_SCHEMA，未当成类型证明）。

实际新8合法值（i64两端及-128,-1,3,4,9,10）在 Bind Source/IR、真实生成C UBSan共24次，与独立 x<0?7:x<10?19:17 精确相同；x=0/1/2 三种原加减乘溢出各 Source/IR E_OVERFLOW，总6；真实新C UBSan 3次rc1、有真实 signed integer overflow 诊断、无stdout。没有普通C执行或重复之前1296次。

## 复建

本文件及 reverse_mixed_record_arithmetic.py 放 hosted-research 根，复用原公开 mixed-record/arithmetic/src 与精确前置三个研究源码、原 V186 kit/GCC14.2/libclang19：

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/bind-i32-reverse.XXXXXX)"
    S="$R/mixed-record/arithmetic/src"
    python3 -B "$R/c_mixed_record_arithmetic.py" "$KIT" "$S/project.json" Mixed.Arithmetic 1 "$T/base"
    mkdir "$T/edit"
    python3 -B - "$T/base/standard.json" "$T/edit/standard.json" <<'PY'
    import json,sys
    s=json.load(open(sys.argv[1]));p=s['packages'][0]['defs']['adjust']['body'][0]
    for _ in range(4):p=p['else'][0]
    f=p['body'][0]['value']['args'][2]['fields']['F_7f2c0622cb2e7a835a905eff']
    assert f['operator']=='add' and f['args'][1]['bits_hex']=='00000001'
    f['args'][1]['bits_hex']='00000004'
    with open(sys.argv[2],'x') as q:json.dump(s,q,sort_keys=True,separators=(',',':'))
    PY
    python3 -B "$R/reverse_mixed_record_arithmetic.py" "$KIT" "$S/project.json" Mixed.Arithmetic 1 "$T/base/standard.json" "$T/edit/standard.json" "$T/derived"

仅公开原创候选和说明，不公开实际图/IR/receipt/ELF/Pin。旧失败原样保存。
