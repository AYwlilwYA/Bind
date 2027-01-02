# 小便签：函数、端口、节点都能贴，说明永远不参与程序执行

Bind 已经有原 V173/V181 Studio 独立便签 sidecar：annotations.json 与 annotations.lock，便签根据原程序 StoreID、稳定 DefinitionID/PortID/NodeID、实际指纹及作者选择的 ProgramPin 记录；独立 NotePin 与 note version 实施并发控制。这不是普通源码注释，也不改变原图、编译、业务 Gate 或批准。

新 notes.py 是原便签接口的短命令行入口，复用同一 current521 项目 context 和原未改 Studio 后端；不实现新的存储。先建立一个本人专用、独立于原项目、学习工具、一次会话的普通目录（不要放在 Store 内）：

    mkdir /absolute/my-notes

先只读列出某个真实定义的便签；没有便签时不会创建 annotations.json：

    PYTHONDONTWRITEBYTECODE=1 python3 -B v24/bind-intent-text/notes.py \
      --context /absolute/project-context.json --notes-dir /absolute/my-notes \
      --output /absolute/new-list-result list --definition App.Local@1::select_price

上条命令会生成真实当前 note-pin.json，保留它。贴到某个真实计算节点：

    PYTHONDONTWRITEBYTECODE=1 python3 -B v24/bind-intent-text/notes.py \
      --context /absolute/project-context.json --notes-dir /absolute/my-notes \
      --output /absolute/new-add-result --write-note add \
      --expected-note-pin /absolute/new-list-result/note-pin.json \
      --definition App.Local@1::select_price --node-id N87 \
      --text '缓存价格调用：仅非实时订单应走此处。'

贴参数：把 --node-id 换成实际 --port-id，并使用该端口拥有的定义。贴整个函数：只写 --definition，不提供 node/port。示例节点/端口属于真实六模块采购图，其他图必须先从原查询取得自己的稳定身份，不能随意复制示例 ID。

添加成功时返回真实 note_id、version 和新 note-pin.json。更新便签文字要明确提交先前 NotePin 和 note 的 version；两者之一变旧都会拒绝：

    PYTHONDONTWRITEBYTECODE=1 python3 -B v24/bind-intent-text/notes.py \
      --context /absolute/project-context.json --notes-dir /absolute/my-notes \
      --output /absolute/new-edit-result --write-note edit \
      --expected-note-pin /absolute/new-add-result/note-pin.json \
      --note-id ACTUAL_NOTE_ID --expected-note-version 1 \
      --text '更新的说明，不改变计算。'

其他操作：只读 history --note-id ID，list --include-deleted；明确元数据写入 delete 或 reanchor 也必须给先前 NotePin、note ID/version（reanchor 另给真实定义/端口/节点）。原 sidecar 保存历史及删除 tombstone；原图节点退休时原 StickyNotes 返回 retired，不静默迁移到新节点。当前没有重新退休图节点来测试，因为不允许修改旧图；这条行为是原已有实现与 [V173 曾经的实际验证](../bind-v173-source-local-sticky-notes/README.zh-CN.md)，不冒充本轮实测。

本轮同一原六模块采购旧图实际操作：初始列表空，无 sidecar；节点 N87 新建便签，更新文字为 version2，另在 cached_price 的真实 port:3 与 select_price 定义分别贴便签。原 NotePin r0→r4，重读附着 exact，历史 create/edit 保留。旧 NotePin、旧 note version、错误节点所属定义、未明确 --write-note 均拒绝，便签文件在这些失败前后不变；原程序 DB/WAL/locator/Pin/policy 五项不变，没有新 ProgramPin、程序提交或业务批准。浏览器仍不可用，本轮为原实际后端及 CLI 验证，不是网页交互。

使用可信本地独立普通目录；入口前后检查文件类型与身份，原 sidecar 管理 CAS/锁，不能将便签目录当作对恶意同时修改整个文件系统的隔离沙箱。非空 WAL、不适配工具集、错误身份都拒绝，不恢复或迁移程序。任何可能已经发布的元数据操作若后验失败，输出 do_not_retry，先重新读取 NotePin，不能盲目重试。
