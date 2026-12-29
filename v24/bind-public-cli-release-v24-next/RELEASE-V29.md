# Bind V29 — 活体程序图的局部开发与运行时实际效率
原14个语言目标保持不变，旧核心、旧工作区、V28 Studio 操作仍保留。下列功能是在 V28 上新增的明确版本化能力；不是自举、Linux移植或token优化的替代目标，也不是成熟语言全部完成。

## 不必读整张图
- `python graph_index.py build/query`：真实历史/明确ProgramPin的独立可重建认证SQLite索引。初建从既有权威读取验真；以后跨进程按DefID读取准确正反引用、卡片和路径，无需读取源码。真实母编译器118定义/779关系独立结构核验一致，一次选择读取15条认证记录/15,771B逻辑payload，源码读取0。12次交替独立进程原查询中位176.53ms→67.48ms，仅比较相同显式引用，不含原Goal/业务等。17定义实际Node编辑后仅重新遍历1个定义，16个移动调用ID均保留；当前全量源验真和新SQLite整库生成仍做，本例增量构建比全构建慢。不要把缓存当最新权威，不分享密钥/数据库；当前头、实际业务约束和执行仍调用原 bind。

## 修改图、函数、包
- `bundle-node-edit-v1`：明确自有包，按跨包稳定NodeID/BlockID编辑。真实3包12定义，439→443节点；6个独立业务义务每次通过，锁定依赖、私有调用、类型/业务错误、陈旧并发真实拒绝。
- `bundle-node-signature-v1`：明确自有目标及完整静态调用方才允许追加port；从真实call定位定义，原有实参/求值顺序不变，显式新值才绑定。真实两调用不同顺序，新增N440/N441，能分别继续编辑；6个接受版本均过既有独立义务。锁定调用者阻止迁移，受批准边界影响要求重确认，其他包不改。
- `bind extract-function preview/commit`：按NodeID选择连续纯标量计算，显式唯一live-out和确定live-ins；真实订单17→18定义、147旧ID全保留，10迁移、7新、0退役；三旧业务116/46/121，错误业务拒绝，溢出/除零顺序一致，不确定/多输出/副作用拒。不是任意重构，也不保证预算帧数不变。

## 语言运行与现有生态
- `--language-profile pure-advanced-v30` 选择V28统一类型/控制流的精确配套核心及native kit；`pure-persistent-v31` 选择新持久Map核心。显式命名纯值source用法不再手填核心哈希，compile默认x86_64共享native ELF。普通未命名命令旧默认不变；名义profile仅普通schema1无业务guard、实际无宿主/暂停/atomic的同步纯值，独立IR验证先于执行/发布。没有静默fallback，工作区仍按原pin。
- 新Map真实不可变AVL共享；1万项300次更新旧实际3,001,500 allocation→5,234，最多14树节点/次；真实同一Bind程序同5440步、直接core中位316.47→35.11ms，整public 428.67→201.28ms。局部runtime benchmark 214.68→0.99ms不是整体软件。原值、确切类型、逻辑资源和GC保持。List/Record仍原布局；keys、序列化、部分边界检查仍O(n)。所有C++运行时消费者已重新编译精确匹配；不复用错误ABI。
- C++闭合集合的正式GCC14 AST/声明与调用图经真实官方编译器导入普通Bind：10实际定义含同名重载与模板具体实例；46有效输入原C++/VM/独立checked IR/派生C执行等值，9原GCC UBSan未定义域外拒绝。重命名和增加新重载旧ID不变。当前仅受限闭合整数/布尔表达和控制流，拒不支持的指针/UB/副作用等；尚无通用C++反译或完整标准库兼容。C++ import使用精确GCC symbol、返回图不是新权威提交。

见 bind-v29-docs/START-HERE-V29.md、bind-v29-runtime-source、bind-v29-bundle-node、bind-v29-bundle-signature、bind-v29-extract、bind-v29-derived-index、bind-cpp-executable-v32。每个独立组件的原冻结说明有各自早期版本/路径；此次安装以新版公共CLI与当前PACK-MANIFEST为准。
