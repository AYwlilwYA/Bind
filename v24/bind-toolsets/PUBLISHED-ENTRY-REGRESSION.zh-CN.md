### 公开根入口实际回归

Git 4158f11142865176f10ebf9e2e12c7344462ed3a 已真实检出，根 bindlang SHA5a4fd3badbbb67cd926a584369d099d151606ee120f0f522832215023ee0cd52。直接使用该公开根命令，而非候选测试入口，真实新生成 current521 和 current-flow 两个 context，原 tool-info 固定来源验证均正常，两个 libraries find Bind.Bytes.Pure 均返回相同且真实的 Bind.Bytes.Pure@1 精确元数据。

已存在的独立readonly v3 r3工程没有迁移：真实公开 bindlang file 的 head、nodes、100字节显式grant现场run分别与原v3直接命令逐字节一致；旧r2 Pin E_STALE也逐字节一致。现场独立Gate3、原Source/独立IR均相等，无输出授权。原数据库、旧/current Pin、规则、locator、锁、竞争哨兵、完整暂存Pin逐SHA未变。这是已公开源入口的实际回归，不是新增正式安装、默认profile或通用文件权限。
