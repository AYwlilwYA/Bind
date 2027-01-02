# 第一次使用 Bind 的 C 双向转换（受限研究入口）

**先分清三件事。** C 源码是导入材料；Bind 的程序主体是经过独立业务规则接受的对象图（工作区内 program.sqlite，当前身份 pin.json）；生成的 C 是执行投影。转换不是用文本文件替代 Bind 的图，也不是在数据库外任意改 JSON。图与 C 之间转换后，还要检查并接受新的程序图。

本页只教已经实测的两个例子：统计指定字节区间（tally）、遇到 255 就提前结束的计分（early）。陌生任意 C、可写指针、外部函数/ABI、任意头文件、Linux 内核不在本研究范围。正式 translate-language 入口没有为本研究开启权限。此页不能代替安装说明；当前需要**准确匹配的 V186 kit、GCC14 和系统头哈希**，不是从 GitHub 拿脚本就能在任意机器运行。

## 1. 导入 C，获得 Bind 标准候选图

在本研究目录的父目录启动终端。把下列路径替换为实际安装路径与自己的全新外部工作目录；必须在源码目录和 kit 之外。所有输出目录不能预先存在（标有 mkdir 的项目工作目录除外）。不要手动建立或编辑任何候选 JSON。

```bash
export PYTHONDONTWRITEBYTECODE=1
R="$(realpath hosted-research)"
KIT="/实际路径/Bind-V186-kit"
CLI="$KIT/bind-public-cli-release-v186-next/bind"
BASE="$(mktemp -d /tmp/bind-c-demo.XXXXXX)"

python3 -B "$R/hosted_leaf.py" "$KIT" "$R/second.c" tally 64 "$BASE/import"
"$CLI" check --standard bind-0.1 --source "$BASE/import/standard.json"
```

这里读取实际 C11，通过真实 GCC AST/SSA 证明单个只读 byte-span 函数的控制流和边界，再重构 Bind 图并做原核心/独立 IR/标准检查。成功得到 standard.json；这个文件仍只是可导入的标准候选，不是受接受的项目。CLI 采用真实绝对路径，避免 Bash 内建的 bind 命令冲突。

## 2. 接受并运行程序

独立规则描述程序应产生什么结果，不由转换器自己宣告正确。示例 policy-tally.test.json 有八条预先定义的测试期望。新的真实业务要制定自己的规则。

```bash
mkdir "$BASE/project"
cd "$BASE/project"
"$CLI" project plan --source "$BASE/import/standard.json" --policy "$R/policy-tally.test.json" --edit-graph
```

检查 plan 输出与规则文件。plan 不创建 accepted Store，也不自动批准。只有明确接受该例的独立规则后才运行以下 start（将 ACTUAL_HASH 更换为本次 plan 真返回的 policy_sha256；不要使用旧值或其他项目摘要）。--edit-graph 是前面已经声明的权限，用于随后真实图快照/转换，不对旧普通工作区静默提权。

```bash
"$CLI" project start --source "$BASE/import/standard.json" --policy "$R/policy-tally.test.json" --edit-graph --approved-spec-sha256 ACTUAL_HASH
"$CLI" project run --pin "$BASE/project/pin.json" --args '{"bytes":[{"type":{"kind":"int","bits":8,"signed":false},"bits_hex":"0b"},{"type":{"kind":"int","bits":8,"signed":false},"bits_hex":"1f"}],"initialized":[true,true]}'
```

运行输出中 core.value.bits_hex 是 000000000000002a（42）。bytes 是两个 u8 值 11、31，initialized 两个 true 表示都已初始化。实际独立 Gate 八条通过才得到新的 program.sqlite/pin.json；若规则未通过，不使用任何失败半成品或旧 Pin 运行。开发者应通过当前图查询、稳定节点事务及业务门禁编辑，不重写整个标准候选文件。

## 3. 从真实当前图生成 C

```bash
python3 -B "$R/span_reverse.py" "$KIT" "$BASE/project" "$BASE/project/pin.json" "$BASE/generated-c"
gcc-14 -std=c11 -m64 -fsigned-char -O1 "$BASE/generated-c/program.c" -o "$BASE/generated-program"
"$BASE/generated-program" 0b1f 11
```

实际结果 42。生成 C 从经过接受的当前图、真实快照以及 checked IR 派生，不复制原 C 函数体。两个参数为字节 hex 和初始化标志字符串，这是研究用 CLI 值接口，不是直接外部 C 指针 ABI。原 Bind 图保持不变。

另一个例子：把第一步换成 `"$R/early.c" prefix_score 64`，使用 `policy-early.test.json`，独立新 BASE。从生成程序运行 `64ffc8 110`，结果 100；标志最后一位 0 表示 marker 后的字节未初始化，实际不会读取该后缀。

## 4. 再次由生成 C 重构新业务图（固定两套证据）

因为生成 C 的内部函数、值记录、CFG 更复杂，普通陌生 C 输入入口会拒绝该程序。下面另用严格来源验证的研究入口，重新派生当前图的 C 核对源码与头文件，重新运行真实 GCC，生成实际 AST/SSA，再从它们重构新图，旧图只用于来源验证，不能作为重构内容。

```bash
python3 -B "$R/generated_scalar_intake.py" "$KIT" "$BASE/project" "$BASE/project/pin.json" "$BASE/generated-c" "$BASE/capture-result"
python3 -B "$R/generated_business_intake.py" "$KIT" "$(cat "$BASE/capture-result/local-capture-path.txt")" "$BASE/capture-result/proof.json" "$BASE/reimport"
python3 -B "$R/prepare_business_standard.py" "$KIT" "$BASE/reimport" tally
```

early 把最后的 tally 替换为 early。**该业务再导入阶段精确锁定两套已经执行过的 proof/AST/SSA 字节**。不同本机工具链或编译器输出、编辑后的源、未受证的其他函数会拒绝；不是任意受控生成 C 的通用入口。不同机器/新环境的整条复建目前没有保证：若新 capture 的摘要不等于精确已证值，不能篡改摘要、关闭检查或把旧 graph/IR 拷贝给新入口。保留失败资料。研究团队已在原固定环境从实际新编译 capture 成功重构两图并完成独立复建；只有这些固定证据可复用。

新 standard.json 和新的独立 synthetic policy.test.json 在 reimport 目录。按照第 2 步，在**另一个全新的项目工作目录**独立执行新的 plan，查看新 policy，然后使用本次 plan 返回的摘要，独立 Gate 真正通过才 start/run；不要复制第一次项目 DB/Pin 或沿用其批准。第二次项目也能得到 42（early 对同样两个非 marker 小字节得到 2）。

## 当前实测范围及进一步阅读

- 两套实际 C→Bind→C→新 Bind 图：717 组输入 × 8 执行路线 = 5736 次独立一致；两新标准程序分别通过原正式 checker、真实独立 Gate 8/8 及持久新项目运行。20 项新图运行拒绝及实际负例仍保留。此结论仅针对上述窄范围。
- 普通 C 入口 `hosted_leaf.py` 不接受调用者提交的 AST/SSA，也不需要原 C 预登记 SHA；它验证受限语义范围。再导入入口 `generated_business_intake.py` 当前是固定证据 replay，不注册为普通 C frontend。完整 CLI main、通用 C 双向转换、C ABI 和全语言兼容尚未实现。
- 详细技术说明见 README.zh-CN.md、PROJECT-GATE-EARLY.zh-CN.md、SPAN-REVERSE.zh-CN.md、GENERATED-SCALAR-REIMPORT.zh-CN.md、GENERATED-BUSINESS-REIMPORT.zh-CN.md。

本页仅公开操作说明，不公开实际私有捕获、用户程序图、DB、Pin、规则批准凭证或生成物。源文件和原 kit 保持不变。
