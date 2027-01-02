# Unicode 标量 @2：旧严格解码器，独立小依赖

Unicode.Scalar@1 依赖完整 Bind.Std@9 (562313字节)，超过普通公共库目录的每库512KiB上限。实际检查 graph callable：scan、count、slice、encode无外部调用；decode 唯一外部调用原 bytes.decode_utf8，其函数自身没有再调用其它函数。已有默认 Bind.Bytes.Pure@1 (7807字节) 中同名严格解码器逐字段与完整 Std@9 原定义完全相等，规范化7497字节、SHA 7cd2d4412bad596170894ca1e7b8f161b2d9ef5db94eeeb6a0b71a9ac74dc3f1。

所以新增显式 Bind.Unicode.Scalar@2：只改版本字段和原 decode 唯一外部库坐标，旧版本、其他定义、语言核心、原锁和资源限制不变。@2 的直接依赖精确为 Bind.Bytes.Pure@1（规范化SHA f82dce53c0c38d23df7c6396e5d692cc572b3f24e3558d4d8230c8094d90e03f）。源码没有复制整个Std。独立版本选择必须明确，不能把@2冒充@1。新的公共目录条目需要在公开Git实际拥有此源码时另外明确评审；当前原21目录保持不变。

功能保留原 scan / count / slice / encode / decode、4096 UTF-8字节上限、精确半开字节区域及错误。Unicode 标量不等于字素簇，不提供规范化、屏幕宽度或语言相关大小写折叠。

使用原实际学习工具和新目录（不覆盖现有文件）：

    REPO="$(pwd -P)"
    U="$HOME/BindUnicode2-New"
    mkdir "$U"
    cp "$REPO/v24/bind-unicode-scalar-pure-v2/library/Bind.Unicode.Scalar@2.json" "$U/"
    cp "$REPO/v24/bind-unicode-scalar-pure-v2/scalar-v2.lock.json" "$U/"
    cp "$REPO/v24/bind-csv-pure-local-research/Bind.Bytes.Pure@1.json" "$U/"
    "$BIND" run --package "$U/Bind.Unicode.Scalar@2.json" --package-entry scan --library-dir "$U" --library-lock "$U/scalar-v2.lock.json" --core "$CORE" --core-sha256 "$(sha256sum "$CORE" | cut -d' ' -f1)" --args '{"text":"中é👩‍💻A"}'

BIND、CORE均是实际工具绝对路径，避免 Bash 内建命令冲突。此操作不创建项目Store、不批准业务规则、不读写宿主文件。独立规则审核和接受后仍使用原图工具处理真正项目。

## 实际验证范围

原当前521和本地Core 5799c3…，旧@1、新@2各执行17条事前独立预期，共34次全部精确通过。覆盖NUL、所有UTF-8码位长度边界、组合标量/emoji、截断/非法延续/过长编码/surrogate/超上界/非法字节、4097输入限制、4096字节成功以及越界切片。每次 effect0 且原独立 checked IR transport verified；没有额外单独的独立IR执行，没有Store或业务批准。随附 cases.json 为独立预期；dependency-proof.json 包含原三个公开源码SHA、唯一解码定义规范化SHA和新的精确依赖锁。

源码重建可用 derive.py：验证固定原公开Git commit 的定义及唯一调用，再生成与已验证源一致的新库 JSON 到标准输出。不覆盖旧库或现有文件。

    python3 -I -S -B "$REPO/v24/bind-unicode-scalar-pure-v2/derive.py" --repo "$REPO"
