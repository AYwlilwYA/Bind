# 原 C CRC32 调用怎么进入 Bind？

先准备自己写的 frame.c 和显式 caller contract。示例只接已审核的原 zlib CRC32 能力；C 指针必须由调用者提供有效且稳定的只读内存，空缓冲也要求非空指针，长度和数据对应，且原规则限定每段≤1MiB、seed/result 0..4294967295。指针声明本身不证明这些义务完成。

导入已有 C 文件（仅静态检查，不运行）：
    bind c-library import-source --library zlib \
      --source frame.c --expect-source-sha256 SOURCE_SHA \
      --contract contract.json --expect-contract-sha256 CONTRACT_SHA \
      --target-package Demo.ImportedCFrame --target-version 1 --output imported

SOURCE_SHA/CONTRACT_SHA 是实际输入文件的 sha256sum。输出 imported/app.package.json、origin.json、library/（只复制原精确已审核 typed package）、library.lock.json、静态检查和锁定回执。app.package.json 是此兼容方式的普通 Bind 模块包权威；记录的 origin/contract 只用于原 ABI 和反投验证，不替代当前图内容。输出不是已经接受的业务 workspace 或纯原生程序，不新增运行授权，不复制或重编 C 库机器码。显示原有 core 路径和 pin，仅供明确原工作流使用；import-source 本身绝不调用目标库。

修改现有包后反投自然 C（仍仅检查）：
    bind c-library export-source --library zlib \
      --package edited.package.json --expect-package-sha256 EDITED_SHA \
      --base-package imported/app.package.json --expect-base-package-sha256 ORIGINAL_SHA \
      --contract contract.json --expect-contract-sha256 CONTRACT_SHA \
      --origin imported/origin.json --expect-origin-sha256 ORIGIN_SHA --output generated.c

检查原 base package/contract/origin 的确切身份和新 package；对原本和当前 graph 实际做 libclang AST 反向核验。旧 C 正文没有保存为替代权威。需要原库运行时，仍必须走原有精确 reviewed zlib-crc32 能力和明确授权。这里不会执行库、接受业务或增加 grant。当前是 legacy named module package host-capability interpreted scope，不声称普通纯标准 workspace/native 支持。

新产物只允许新文件/目录；静态阶段全部通过才发布。已有输入/输出文件不覆盖；沿用原公共逐文件完整发布机制（不声称跨多个文件的断电原子事务）。
