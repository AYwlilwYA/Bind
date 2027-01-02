# 独立 GNU89 / i386 ILP32 纯值研究入口

原 V180 公开补丁可以逐字复建原历史真实 bridge，但没有可直接独立委托的公开入口；历史额外 guard 才约束已证纯值宽度和反向 helper。新 `ilp32_value_research.py` 从实际固定公开补丁精确重建，保留 i32/u32/Bool 纯函数范围、拒绝 signed left、64位、指针/全局和未知反向 helper。显式 `gnu89` 和 `ilp32-signed-char`，不是默认 C11/LP64 或正式 C adapter，不对任意 GNU89 作承诺。

真实固定 GCC14/cc1/assembler/header 与真实 `-m32 -std=gnu89 -ffreestanding` 宏验证：int、long、pointer 4字节，short 2，long long 8，char 8bit signed。实际公开 quota.c 的原C与反向C分别真实 GCC 编译得到 ELF32 Intel80386 relocatable，重新导入精确原图/map，原 checker 与独立 IR 验证通过。实际 graph SHA `54e172c63d799bbd94a574b6ef60c463ba78ed3aeeb38437bdd6a28dc4bfb7d8`、map `9c6eff5e9f67d4c8a75837e5c01f84868194a2af1fbf1091f5cc390caa762463`、IR `4a249d609ca6411de29cf6dcb55ba10a303e27340749eb3543a85b7ee4015733` 与历史实测一致，另新12条 Source/IR 运行全部一致。原真实历史214次执行不重复计为本次；实际 signed-left、pointer、错 dialect 入口拒绝且无输出目录；实际 guarded 64bit E_WIDTH、未知乘法反向 helper E_HELPER_SCOPE、global E_UNSUPPORTED。失败记录保留。

## 复建

在原合法精确 kit、GCC14.2 与固定 headers 环境，从公开研究目录运行（新外部输出，不在原源/kit中）：

```sh
R="$(realpath v24/bind-v180-ilp32-value-research)"
KIT="/actual/exact-kit"
T="$(mktemp -d)"
python3 -B "$R/ilp32_value_research.py" "$KIT" "$R" "$R/examples/quota.c" reserve_blocks gnu89 ilp32-signed-char "$T/graph"
```

它输出独立候选 graph、map、checked IR、原 C 和自然反向 C，以及两份真实 i386 relocatable 对象/依赖和研究回执；公开仅原创新脚本、既有公开补丁和说明，未发布生成物。护栏或真实工具身份不一致即拒绝。

**没有执行 ELF32 原生、没有完成真实 Linux 转换或正式注册。** `sys_dup→dupfd` 目前需要的外部全局、32位指针数组、对象别名/生命周期和调度稳定性明确仍缺；此入口拒绝越过该边界。不是绕过正式 E_FOREIGN_DIALECT。
