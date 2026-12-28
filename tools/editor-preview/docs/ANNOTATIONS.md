# Bind 实体便签：非执行数据，与程序对象同一项目事务

独立试验 `bind-annotations-v1`，未修改正在编译的 wave3/4 或旧编译器源码。
SQLite 项目保存唯一**当前权威源图字节**，不可变程序版本历史与便签锚元数据。
源 schema 仍为原生 schema-1；不往表达式/IR 添加注释字段。注释 envelope
仅为交换/查看投影；编译器使用 `export-program` 得到原始字节，不直接编译
携带便签的外层 envelope。数据库的项目 head 对包括注释在内的对象编辑执行
CAS，而 program_rev 和 canonical graph SHA 单独记录程序源版本。这里的
semantic_sha 是规范化源图结构哈希，不是假称可以判定任意程序语义等价。

## 实体和身份

| 实体 | 身份依据 |
|---|---|
| Application、Module | 项目稳定ID；此平面 master 的模块是显式编辑器分组元数据，不增添执行模块 |
| Definition | 真实 DefID，项目内稳定；删除后同名重建新对象，不接旧便签 |
| Port / return | DefID 内显式 PortID / 返回端点 |
| Variable | 当前语言同 DefID 内实际 stable local slot ID；参数也有初始槽，不是运行 activation/cell 实例或赋值次数 |
| Operation / call / condition / value / data edge | 侧表 UUID anchor，确切源路径、实体指纹、包含 body 指纹、源版本 |

实体 walker 只访问 schema 明确的语义位置，const 内数据形似 op 也不会当
代码。记录字段连线、调用实参端口连线、真实 literal payload 均可贴便签。
每张便签有独立 NoteID、文本、版本、目标 anchor ID 和创建/编辑/删除 revision；
同一个对象可多张，删一张不删其他。锚有当前源证据和历史，可按定义、anchor、
对象及 orphan 查询。

**身份不是数组下标，也不是内容哈希。** 当前源 schema 没有原生稳定 OpID；
第一批将这一层身份显式保存在对象侧表。真实已知的同列表移动/重排事务按
实际索引变换映射锚路径，包括移动节点子对象和受影响兄弟，两个内容完全相同
节点也各自具有不同 anchor UUID。未通过检查的移动不发布。

任意外部源替换时，DefID/ PortID 这些真实天然身份可保持；没有原生 OpID
的节点在其包含 body 改变时保守 orphan，绝不用同下标、同内容或唯一相似度
猜贴方。局部槽在任意替换中 occurrence topology 改变也保守 orphan（不从
同名推断新对象）；明确同槽绑定/解绑的值实例不等于槽身份。需要迁移时，
交易明确 old anchor_id + old_sha + new target + new_sha + allow_changed，
验证双方实际对象/类型/证据，并拒绝两个旧锚合并到一个新目标。
删除定义/端口等旧对象保留 orphan，可查看最后已知版本和证据；重新创建
同名对象不会复用旧身份。更强原生 OpID、跨项目 bundle source metadata、
记录运行值实例以及任意外部编辑自动跟随尚无承诺。

源编辑在交易外用宿主指定、项目固定 SHA 的真实原生 checker 验证候选，
然后同数据库 CAS 发布源码版本及所有对应锚更新。失败、陈旧 revision、
冲突映射、未知对象均保持旧 head。SQLite 原子交易实现本机持久化和真实
并发前置条件，不声称分布式多机版本控制或恶意文件来源签名。

## 实际 CLI

```sh
python3 annotation_store.py head master-notes.sqlite
python3 annotation_store.py query master-notes.sqlite --def compile
python3 annotation_store.py query master-notes.sqlite --target '{"kind":"call","def":"compile","path":["body",0,"value"]}'
python3 annotation_store.py anchors master-notes.sqlite --def compile
python3 annotation_store.py export-program master-notes.sqlite /tmp/master-original.json
python3 annotation_store.py map master-notes.sqlite --html /tmp/master-preview.html
# --full 查看全部当前源对象；默认紧凑预览展示已贴便签对象+完整中文流程
```

创建/编辑测试项目请用独立数据库，避免改变冻结的示例：

```sh
python3 annotation_store.py init local.sqlite fixtures/bootstrap_sample.json --app-id my-sum --title '求和' --checker tooling/bind-seed
python3 annotation_store.py add local.sqlite --expect 1 --target '{"kind":"definition","def":"main"}' --text '求和入口'
python3 annotation_store.py query local.sqlite
```

add 返回 NoteID / AnchorID；edit/delete 需该 NoteID 和当前 --expect head。
move 需当前实际锚 --anchor ID --to-index N 和固定 checker。replace 新源可
附显式 JSON --migrations 列表。源导出/HTML默认新文件、拒绝覆盖已有内容。

## 实证 master 可读图和多张独立便签

49定义、127输入端口均有人工具体便签，另有 application/module/调用/
条件/操作/数据连线/变量/字面值等，实际207张便签/205个锚；同一 checker
调用处两张独立便签。真实源索引10,678个实体，应用与4个模块为额外 metadata
锚（底层图未增字段）。`master-notes.sqlite` 是原始示例权威项目；
`master-notes.html` 是单文件紧凑离线可点击视图，full版另保留。
`sum-notes.html` 直接由原 bootstrap_sample 的真实 source 生成：
初始化、条件返回、条件重复、加法输入→变量、返回值。中文标签直接读取静态
组的双语 canonical intrinsic/control display 投影，不重复维护底层词库，
不要求用户学习 add/sub/activate once/keep；显示名不执行。

6/6 真实测试：第二进程 CAS 同 head 仅一成功；两完全相同节点独立 UUID
显式交换、子值锚随动；多张便签独立增删改；未知目标、删除重建与槽重用；
源任意修改时的 orphan；显式迁移证据、重复目标冲突；源结构非法时原生
checker 拒且旧源/版本不变；HTML 中用户文本进行安全转义。

实际 49-def master 加入207 notes 前后，程序 bytes SHA
fdcab78eac2bc1ef257b2d2923d2ede83e357df7747ad2190e0ae5d73423255d 不变，
canonical source SHA 88260eaee5e37f6f05bb93721687ad3b84ef339564af7685b11fc98698bd6fc7
不变，原生 translate IR canonical SHA
ffaa49e0cb7b76cce64c2b727b141bf2c8d9a29823b2c2f7a8161db7bc7d34a8
不变。实际 Bind master 两次编译同一真实 bootstrap_sample yielded C++
5973 bytes SHA eeaca6e0273fb6b739d8b281559c767287a3e454ca8f1bd61ee288239930ab7a；
两次独立本地工具链链接的真实目标 ELF 字节 SHA 均
ed9f0ab7ff3dfdc4a7e8eea12df14292293f83e95d248b000c8ef666c3fac43a，
实际运行输入5均返回15。不冒称重新编译整套master自身的ELF；
这是由被注释的真实master编译同一个目标程序的两次真实目标ELF对照。
证据 `evidence/execution-equality.json`、前后源、IR、目标描述、ELF与实际run。

