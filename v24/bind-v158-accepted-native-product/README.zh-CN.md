# V158：已接受图直接编译成 C 可链接的原生库

Bind 0.1 底层不变。原已接受程序图和当前 Pin 是唯一来源，不先翻译业务代码为 C，也不嵌入 VM。

## 使用方法

在有实际 V158 Linux x86-64 工具包、已接受的普通独立图所在工程：

```bash
mkdir native
"$BIND" project compile --pin pin.json --target c-abi-native-product   --cabi-export bind_inventory=App.Local@1::main --output native/libinventory.so
```

导出右侧必须是实际当前主入口定义 ID；左侧是实际选择的 C 符号名。输出目录必须存在，但文件不得覆盖。生成 .so、.a、.o、C 头文件和清单。C 调用者按实际头文件类型、大小、布局标签和错误状态操作；不是通用裸指针/任意 ABI。

## 实际范围

有界单包纯同步图、单主入口、固定 i64/Bool 及受支持嵌套记录。实际原 Gate3、独立 checked IR 与原机器码结果一致；真实 C11 静态、动态链接各315组输入，各4个错误布局控制。159正常、51溢出、105无效 Bool。状态错误时输出和输入缓冲边界未变。已存在产物、过期 Pin 及数据库同步路径均拒绝。仅独立合成应用和有限输入验证，不是全部语义或生产授权。

[入门及操作](START-HERE-V158.zh-CN.md) · [十四个长期目标](GOAL-STATUS.md) · [AI 外部使用](../../AI-START.md)

V157→V158 私下全新安装验证16,489文件。GitHub 此处公开审查过的源码增量和外部文档；不提供完整公开安装包或内部验证材料。普通全语言编译优化、任意 C/C++、Linux内核和跨平台仍待完善。
