# 纯具名 record：Bind图修改、生成 C、真实再导入

原 formal embedded-array reverse 对实际 pure-record research origin 真拒 E_PIN exact original C embedded array origin。未假造 formal origin 或批准。独立候选 reverse_pure_record.py 仅限已实际验证的 pure record fixture（actual origin SHA78b2a623f5818ea1c6ea2d36eb8b6930106677d5139ab4ed9ded3df077bc8359，canonical base10adb071ead2f2e908ea758a5267c20aaf90c89073e47a89a91778125c92f166），不接受任意 raw/臆造 origin；这两个真实原件与此前公开 ordinary CLI 复跑、实际 compiler证据完全相同。最终新增精确 fixture origin/base 和这一次 detached 单表达式编辑的 SHA guard，只读复核真实原件与实际新图；完整生成与reimport使用同一个原件，无语义改动。

edit_record_demo.py 在真实标准候选的副本中，把 stable amount field F_42008db2558679c96d29511b 的实际写值从 port:3 改成 add(port:3,3)，仅一表达式子树，保持原函数/port/field稳定身份、标签、registry与field tombstones。不修改原候选或已接受程序（没有Store、Pin、业务批准）。新 detached 标准607894ae350b68a9b76893e8c6badd71f71f15e15c61cd23fd1194d688bf7e1a，原正式标准预检与独立 checked IR2d154161e63b9dd65d3a2e498b4ba6a005caf255fc65105e3ca2b9caae49b22d实际GO。不是正式程序接受。

原 exact embedded reverse Emit 只读 checked Bind graph 与精确来源身份，生成自然 C（不读或拼接原C body），实际 p->amount = (x + 3L); 根初始化为 struct Pair a={2L,0L}; 其余字段、借用和辅助函数身份保持。生成 C 的实际 GCC14闭合对象链接+libclang19重新导入，canonical wire与新编辑graph完全相同、原 registry/label/field/function/layout 完全相同，原 direct constructor 还原的新标准逐字相同，独立实际 IR与新图精确相同。字段 offset0/64bits、size16B、align8B；不宣称外部 pointer ABI、任意 record 或可覆盖所有 C 语义的源码逆。

同324组共享定义域，新 graph Source/IR与实际生成C GCC/UBSan四路线1296次全部与独立 8+2*x 一致；旧 graph Source/IR 648次仍2+2*x，全体差+6，Bind各自source/IR steps相同。总1944次执行，新图另外4项超出定义域输入×2受检执行8条 E_OVERFLOW，未执行 C UB。真实 -MM 确认新生成的两TU和新header（不是原C）、中立旧探针。成功 ELF 仅无损逐字验证 gzip 后保留压缩副本、失败/真实 source/IR identity证据和原候选均保留。

## 复建
将 reverse_pure_record.py、edit_record_demo.py、test_record_reverse.py 与原公开 c_pure_record.py 放 hosted-research 根。准确原 V186/GCC14/libclang19/头/source-set，使用上一研究的固定纯记录fixture（exact origin 校验不符立即拒，不能替换打印哈希蒙混）。原实际普通 pure-record CLI 重跑已证可产生相同 origin/标准。输出与输入使用独立目录。

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/bind-pure-record-reverse.XXXXXX)"
    python3 -B "$R/c_pure_record.py" "$KIT" "$R/pure-record/src/project.json" Pure.Record 1 "$T/base"
    mkdir "$T/detached"
    python3 -B "$R/edit_record_demo.py" "$T/base/standard.json" "$T/base/origin.json" "$T/detached/standard.json"
    python3 -B "$R/reverse_pure_record.py" "$KIT" "$T/base/standard.json" "$T/base/origin.json" "$T/detached/standard.json" "$T/derived"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -MM "$T/derived/root.c" "$T/derived/helper.c" "$R/pure-record/probe_record.c"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 "$T/derived/root.c" "$T/derived/helper.c" "$R/pure-record/probe_record.c" -o "$T/gcc.elf"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -fsanitize=undefined -fno-sanitize-recover=all "$T/derived/root.c" "$T/derived/helper.c" "$R/pure-record/probe_record.c" -o "$T/ubsan.elf"
    python3 -B "$R/test_record_reverse.py" "$KIT" "$T/base/standard.json" "$T/detached/standard.json" "$T"

实际完整原研究 pure-record reverse 的生成C、新编译重入、原 checker 及独立IR已通过；最终仅加上固定原origin/base及这一次 detached 编辑精确guard并已用真实原件核对。不在本次再复制重建整个新环境。仍非 formal reverse 注册、非已接受业务。只公开原创研究源码和本说明，不公开实际生成C、图/IR、编译原件、原始证据或授权。
