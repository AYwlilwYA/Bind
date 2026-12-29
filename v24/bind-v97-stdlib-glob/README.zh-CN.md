# Bind.Glob@1 — 可复用文件名模式筛选

普通纯 Bind 标准库，无宿主调用，不访问文件、数据库或网络。适合备份名称筛选、附件接收检查、构建产物和目录清单筛选。所有实现由现有 Bind 0.1 对象和规则组成，并且可直接与 Bind.FS.Directory@1 已明确授权得到的类型化名称数据组合。

## API

- matches(pattern: list<i64>, name: list<i64>) -> Result<bool, Error>
- select<A>(pattern, rows: list<{name:list<i64>, value:A}>) -> Result<list<{name:list<i64>,value:A}>, Error>，泛型 payload 原样返回。
- select_names(pattern, names: list<list<i64>>) -> Result<list<list<i64>>, Error>。
- select_entries(pattern, entries: list<{name:list<i64>,kind:i64,size:i64}>) -> Result<同形列表, Error>，与 V96 Directory 的 scan() 结果结构相同。只筛选，不修改 kind,size，不判断实际文件，也不授权访问。

匹配整个 basename（区分大小写），结果保留原输入顺序、重复项和所有原 payload，不排序、不合并。
名称与模式均为原始 bytes，每字节一个 1..255 整数。普通文本调用者可明确用已有 text_bytes 转换 UTF8；问号匹配一个 byte，不是一个 Unicode codepoint。不会假定未知编码。点文件除前述点/双点组件外按普通名称参与匹配（不是 shell 隐藏规则）。

支持：

    *.bak                  任意长度字节串（包括零个）
    invoice-??.pdf         两个任意字节
    file-[0-9][0-9].txt    两个数字
    [!a-c]*                首字节不在 a..c
    [-a] / [a-]            字符类中首/尾短横按字面
    [*?]                   类内星号、问号按字面

相邻星号语义与一个星号相同，不存在递归目录双星。字符类以首位 ! 表示否定，范围按无符号字节顺序；下降区间、空或未闭合类、嵌套 [ 拒绝。字符类中 ] 只用作结束，不实现字面 ] 的转义。类外 ] 作为字面。没有 shell bracket-escape、反斜线转义、Unicode 类、locale、重复模式搜索或正则扩展。

模式必须 1..128 bytes；basename 必须 1..255 bytes；NUL、非法整数字节、/、反斜线，名称单独 . 或 .. 均明确拒绝。因此某些 Linux 合法但非 portable 的名字（含反斜线）不能使用本包，错误不会被默默当作不匹配。最多 128 行、合计名称 4096 bytes。模式被完整预解析，不能因早期不匹配忽略后续坏模式。每次匹配使用有界 last-star 推进算法，不指数递归回溯；重试每次消耗一个名称字节，模式也有硬上界。整批失败不返回部分结果，类型化 Error 为 Pattern/Name/Limit，含准确位置与原因。无新的语言原语或默认权限。

## 三个纯应用

- backup：筛选 *.bak，并用普通独立业务规则仅保留 regular 文件及 minimum 大小阈值。
- attachments：筛选严格 invoice-[0-9][0-9].pdf 名称。
- symbols：任意模式筛选带 {object_id,arch} 的泛型构建产物 payload。精确保留 payload/原顺序。

    BIND=/path/to/install/bind
    LIB=/path/to/install/bind-v97-stdlib-glob/library
    DEMO=/path/to/install/bind-v97-stdlib-glob/demo
    "$BIND" package-lock --package "$DEMO/attachments.json" --package-entry run --library-dir "$LIB" --output /tmp/new-attachment.lock.json
    "$BIND" run --package "$DEMO/attachments.json" --package-entry run --library-dir "$LIB" --library-lock /tmp/new-attachment.lock.json --language-profile pure-typed-exits-v37 --args '{"names":[[105,110,118,111,105,99,101,45,48,49,46,112,100,102]]}' --budget 50000000

## 与实际目录组合

directory-backup.json 使用现有 Bind.FS.Directory@1 的 scan() 取得目录，再调用本纯库做筛选。该样板需要额外把已冻结的两个准确包放到同一明确本地库目录，并使用准确 lock；两库均未修改。其 host 仅为既有 V96 单次非递归目录元数据授权，不能从包/lock 推断 grant，不能读取内容，不能复制审批、不允许混入其他 host。实际运行需明确 --allow-host stdlib-directory --directory-path /explicit/directory --directory-max-entries 128，及 --args '{"minimum":10}'。不与 --language-profile pure-typed-exits-v37 同用，CLI 根据明确目录 grant 选择既有 exact V96 interpreter。实际原生编译需显式 V96 exact core pin/--target x86_64 --emit shared-native-executable；Linux AMD64 原有约束不变。

## 真实验证范围

纯库 80 个匹配、9 备份、7 附件、9 泛型产物用例，源/独立 IR/原生 ELF 三路与 Python 独立 fnmatchcase（仅明确等价语法）和另行错误/业务约束 oracle 完整一致。包含 raw 非UTF8、大小写、范围、否定、128 pattern/255 name/4096 batch 上限。另独立本机合成目录四组明确授权 source/IR/native 结果完全一致，当前 V72 正式原生重编字节完全相同。备份纯业务工作区的九个独立批准样板用例全部通过实际 Gate 和 native；将 regular 文件条件从 1 改 2 后同型候选可预览，原 Gate E_VALIDATOR 拒绝，旧 head 不变。此批准是独立合成测试，不是用户业务。旧 Regex source/独立 IR 回归；原旧包和核心字节未改。本包不是对任意 shell/locale/glob 扩展的兼容承诺。
