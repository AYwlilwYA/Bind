# Bind.FS.Directory@1：明确授权的单目录清单

普通程序一次取得本机目录的直接子项及元数据，适合构建产物清单、媒体目录统计、小批文件整理。不是文件内容读取 API，也不是递归遍历、监视器或快照。底层 Bind 0.1 规则不变；既有 C ABI 的严格外部能力签名，普通 Bind graph 解码类型化结果。

scan() -> list<record{name:list<i64>,kind:i64,size:i64}>

- name：原始文件名字节，按无符号字节排序。不猜 UTF-8，不丢弃非法 UTF-8。
- kind：1 regular 文件，2 目录，3 符号链接（不跟随，即使断链），4 其他（例如 FIFO）。
- size：regular 文件的逻辑字节长度，稀疏文件也按实际逻辑长度；其他类型统一 0。无文件内容读取、无递归、无写入。
- 主机调用者必须明确 --allow-host stdlib-directory --directory-path /absolute/directory --directory-max-entries N，N 1..128。拒绝相对路径、根目录、空组件、尾斜杠、点及双点组件及逐级符号链接。路径未出现在图或者版本锁中，且版本锁不授权。每次进程至多一次 scan 尝试；没有默认 grant 或 graph 自选路径。一个 scan 只打开路径的目录描述符，逐组件 O_NOFOLLOW，子项 fstatat(AT_SYMLINK_NOFOLLOW)。不打开子项文件。
- 结果线协议限制总 4096 字节（含 1 字节 count、每行 1 字节名称长度、1 字节 kind、8 字节 little endian size 和名称 bytes）；超限或读取失败返回 E_FFI_CALL，丢弃局部结果并关闭所有已打开目录描述符。只有成功结果才可用于普通程序。不存在的目录、普通文件作为目标、路径 symlink 等明确失败。
- 不保证并发文件改名、创建或修改时的原子一致性；是一次有界遍历，不是快照，也不保证慢速挂载的时限（不进行自动网络访问，但系统挂载可能有远端后端）。现在只实证 Linux AMD64；不承诺 Windows 或任意平台兼容。无其他 host grant 混合、批准工作区替换、scheduler、外部动态导入或任意 URL/路径授权。

## 普通使用（选择自己授权的目录）

    BIND=/path/to/installed/bind
    LIB=/path/to/install/bind-v96-fs-directory/library
    DEMO=/path/to/install/bind-v96-fs-directory/demo
    "$BIND" package-lock --package "$DEMO/media.json" --package-entry run --library-dir "$LIB" --output /tmp/new-media.lock.json
    "$BIND" run --package "$DEMO/media.json" --package-entry run --library-dir "$LIB" --library-lock /tmp/new-media.lock.json --allow-host stdlib-directory --directory-path /explicit/directory --directory-max-entries 128 --args '{}' --budget 50000000

media.json 计数 regular files、直接子目录及小写 .jpg 后缀的 regular files；build.json 从清单筛选 >= min_size 的 regular 构建产物（--args '{"min_size":15}'）；list.json 返回完整类型化行。均由普通 Bind 源计算，并非 C/Python 代替业务。

## 独立原生

    CORE=/path/to/install/bind-v96-fs-directory/bind-core-directory
    "$BIND" compile --package "$DEMO/media.json" --package-entry run --library-dir "$LIB" --library-lock "$DEMO/media.lock.json" --core "$CORE" --core-sha256 4f2d8e43832647c3c39935636e4a7f2d9d8e3c4e7be914ef2445c35a37056e83 --target x86_64 --emit shared-native-executable --output /tmp/media-scan
    /tmp/media-scan --allow-host stdlib-directory --directory-path /explicit/directory --directory-max-entries 128 --args '{}' --budget 50000000

构建期没有 host grant；应用程序仅在运行时使用显式授权。实际 native 由 exact independent schema5 verifier、native marker、prepared ForeignCall gate 与原 C ABI 共同执行，无解释回退。与其他外部能力的组合尚未验证，拒绝而不是猜。独立实际证据使用 Python os.scandir 和 lstat，不是用户业务审批；不将样板输出冒称正式工作区批准。

### 构建来源

新源 src/，解释与原生分别使用 interpreter-include/、include/（native VM header 增加原既有 verifier friend declaration），C provider 编译 gcc -std=c11 -O1 -g0 -Wall -Wextra -Werror -I<headers>，C++ g++ -std=c++20 -O1 -g0 -pthread -I<headers>，native host driver 另加 -Isrc，原始 V44 精确 shared runtime objects 和 archive 由既有 kit manifest 绑定。新解释链接保留原 V44 原有对象，替换 emit_v5、load_v5，加入明确 directory provider；native exact new vm/host_driver/emit/load/provider 及独立 gate/manifest。原 V44/V91 历史代码/Binary/权限不修改。没有新语义原语、隐私权限或自动外部请求。
