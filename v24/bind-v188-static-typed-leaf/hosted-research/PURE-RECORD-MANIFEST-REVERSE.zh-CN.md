# 纯 signed-long record 可复用的研究反向入口

reverse_pure_record_manifest.py 不再固定此前 Pair fixture 或信任 caller 的 origin。用户明确提供原 C project manifest、命名空间/版本、真实 checked base 和 detached 新标准图。每次以精确原纯record adapter重新实际 GCC+libclang 验证完整原source set、字段类型/布局/稳定身份，原 direct constructor 产生的 canonical 标准必须逐字等于 supplied base。原 checker、独立checked IR也真实验证 base/new。没有 caller-origin 参数。

严格准入唯一改动：枚举实际原已存在 memory put 的具名 record field 赋值，只允许同一现有 field 的一个受支持标量表达式子树改变（scalar ref、合法 long literal、add/sub/mul 与精确已有 region 的 constant named-field get）；全部其它 canonical wire 字节、原 registry/labels/field tombstones 不变。原 checker 拦截类型不合法，原 Emit 确认支持的表达式和身份。真实 generated C 再通过原 pure-record adapter GCC/libclang，新的 wire、registry、field/function身份、canonical标准及 independent checked IR精确一致。原 graph/manifest 永久不修改，未开 formal adapter、未授予业务批准，不支持任意 record/表达式/指针或 C ABI。

## 真实非fixture验证
不同自编 Box{fee,units}，helper adjust、root compute，初值{5L,1L}，固定 signed-long 字段。原真实 fresh manifest→base a6a370f214f632785c8a17e3da4638793611baef1b260d703709039a288fed03；独立 IR68ef00c88e67d3b035d372e4661aba9d958276b97c6f3717df63a0d2663ea3d4。把同一实际 field F_b68ae9b275b75ceec1a5acd2 写值从p1改add(p1,4)，new canonical17f783da8791acb42b0aca3f3132c21eef6234daceb627107591e99f6c9df862，实际原 checker+独立IR93e8356c12aae2ae0a5cd0f22e17ce6aa9792a2a4931561dc6c54ec819eb7c0e；生成自然 C 并实际 GCC/libclang 重入，新wire/标准及原field/function identity/checked IR精确相同。真实反例相同 Box manifest重新编译后提供旧Pair base拒绝；真实改后wire再改root另一表达式，单field delta guard拒绝，未生成额外图。

324组共享合法定义域，旧 Source/IR 648次=6+2*x，新 Source/IR 648次=14+2*x，全部+8，各自 steps一致；8 checked E_OVERFLOW。新生成C正常GCC实跑同324全部与独立14+2*x一致，总1620实际执行对照。UBSan后续编译触达128KiB临时空间上限被主动终止，保留失败/partial原件，未运行UBSan，不宣称四路线此轮完整。manifest来源/生成 C 实际 GCC+libclang重入已经真实成功，与欠UBSan执行不同。原源/旧graph未动。

## 复建
将 reverse_pure_record_manifest.py 置于 hosted-research 根（同目录原公开 c_pure_record.py）；自编4个C项目成员置于 reusable-record/src/，edit_box_demo.py 置于 reusable-record/；准确固定 V186/GCC14/libclang19 kit，输出新外部目录。demo origin 仅用于找到这个fixture的字段以模拟一次detached编辑，reverse完全不接收 origin。

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    D="$R/reusable-record"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/record-manifest-reverse.XXXXXX)"
    python3 -B "$R/c_pure_record.py" "$KIT" "$D/src/project.json" Box.Record 1 "$T/base"
    mkdir "$T/edit"
    python3 -B "$D/edit_box_demo.py" "$T/base/standard.json" "$T/base/origin.json" "$T/edit/standard.json"
    python3 -B "$R/reverse_pure_record_manifest.py" "$KIT" "$D/src/project.json" Box.Record 1 "$T/base/standard.json" "$T/edit/standard.json" "$T/derived"

成功 research receipt 含新旧标准/IR、真实重编原及生成C compiler receipts、实际单field expression delta；不生成或信任用户自签origin。真实源/正失败证据保留；公开只含原创候选与fixture/说明，不公开生成C或实际Graph、IR、receipt、binary、授权。

**后续独立真实 UBSan 补验：** 保留第一次空间上限 SIGTERM 原件、未执行或覆盖；另在全新目录使用同一真实图生成的 C 源编译 GCC14 UBSan，实际 324 个相同合法输入全与独立 `14+2*x` 一致（退出 0、stderr 空、真实新 ELF SHA `724c87ff93bc91ddf4f45c9d2f3fd4f3b443740c26c797f6a8f0ce815952d6a0`）。累计 1,944 次实际执行（旧、新 Source/IR 1,296 + 新普通 C 324 + 新 UBSan 324）和 8 次 checked overflow 拒绝。第一次失败没有被追认。
