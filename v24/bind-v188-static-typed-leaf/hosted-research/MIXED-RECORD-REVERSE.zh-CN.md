# C 混合 signed-long64 / signed-int32 记录反向研究

原混合字段进入 Bind 的能力已实际完成。原 precise emitter 对真实原 Mixed source-set fresh GCC/libclang 编译产生的 checked graph 实际拒绝 E_SCOPE: exact supported checked pure C expression；尚无 int32 literal / explicit checked widening 自然 C 表示。

reverse_mixed_record.py 精确锁定原 mixed forward、原 reusable manifest reverse、原 reverse emitter，重用真实 source-set admission、registry、checker、independent IR、canonical reimport。只允许一个原已存在 signed int32 具名字段赋值的 typed literal 单值编辑；原/new 均精确 i32 bits_hex，禁止 i64 替代、其他图编辑、-2147483648 不符合原 forward 十进制 token 约束、窄化/推广其他算术。重新编译用户明确 original manifest，实际导入必须重建 supplied checked base canonical graph；不信任 caller origin。原 field type/layout/identity 与全部其余 wire/registry/label/tombstone 保持。自然 C emit 从新图及 fresh 已验证 metadata 生成 int 声明、无 L 后缀的合法 signed int literal、显式 (long)field 宽化；不复制原 C body。实际生成 C 再经 GCC/libclang/原 mixed importer，比较完整 canonical graph/checked transport/IR 和 field/function identity。非正式注册、非业务接受、非任意 C/ABI。

## 真实结果

公开 Mixed{long total; int count;} 源 manifest 真实编译；原标准 SHA40d826d0175c3fba564b8efb2fd03e934546584d33985f8f2bd83e2c37a7f35c、IR5cbf10ef8ec81d4f5c80bcac371bf74dd613dce43a2be76b2af7ba1d108d022a。同一个真实 count 字段 F_7e4c53c8f86798f6f6b70f36 的 else 赋值从7fffffff改7ffffffb（signed int32 2147483647→2147483643）。新标准 SHA cfa89152b7f6ce8f4c94752e036adad00b638d164d7b2cd1da2a3e272ee04965，新独立 IR d8aac9751e524559f113f8de14467eeca3606eeca0369b98ce967f9f5a1e986d。生成自然 C 正确 p->count = 2147483643;，字段 int、原显式 long 宽化不变；生成 C 两个TU实际闭合链接，重新导入完整 wire/标准/IR/实际字段与函数 identity 精确等同。将该新字段改为同数值 i64 typed wrong leaf 的真实 CLI 负例拒绝，无输出目录。

同先前324输入（256小值、i64两端四值、seed725的64随机值）对新目标独立 8+2*(x<0?-2147483647:2147483643)，实际新 Bind Source/独立IR/自然C GCC/UBSan 共1296次运行精确匹配。相对于原目标159个负值不变、165个非负值减8；真实输入SHA82e63c55cf687757c958d86373d47f01ef3f87657dacc4490a0efd9990f43a4e，输出SHAa0b3cd89e8c730245b5733be8d526440e220581fe3f1f7c63b256628d5d10d85。非泛化任意新类型或 i32 算术。

## 复建入口

reverse_mixed_record.py 放在 hosted-research 根；edit_mixed_demo.py 放 mixed-record/。依赖精确既有 c_mixed_record.py 和 reverse_pure_record_manifest.py，以及原 V186 kit/GCC14.2/libclang19：

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/bind-mixed-reverse.XXXXXX)"
    S="$R/mixed-record/src"
    python3 -B "$R/c_mixed_record.py" "$KIT" "$S/project.json" Mixed.Record 1 "$T/base"
    mkdir "$T/edited"
    python3 -B "$R/mixed-record/edit_mixed_demo.py" "$T/base/standard.json" "$T/base/origin.json" "$T/edited/standard.json"
    python3 -B "$R/reverse_mixed_record.py" "$KIT" "$S/project.json" Mixed.Record 1 "$T/base/standard.json" "$T/edited/standard.json" "$T/derived"

保留 original reverse E_SCOPE、错误宽度拒绝及成功真实编译/运行证据；公开仅原创代码与说明，不公开任何实际生成图、IR、receipt、二进制或授权。
