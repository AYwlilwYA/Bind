# Native v1 持久结构快照

旧 native v0 的内存 COW VersionStore、Program pin、旧版 closure 保存和GC不变。新 export_snapshot(revision?) 导出完整继承 authority：schema、独立 opaque store_id、revision、parent、base、local overlays、resolved graph、content_hash、transport_hash。content_hash 为canonical graph JSON字节SHA-256，transport hash覆盖除此字段外的整个transport envelope，防止更换base且保持当前graph相同后改变null unbind结果。所有散列是可复验的内容完整性，不是来源签名或权限。同包身份与版本不可混作内容Hash。

restore_snapshot(envelope) 先检查JSON资源界限、两个hash、identity/parent和overlay路径，重新从base+overlays解析，比较exact graph，用native frontend重新lower，保持原store_id/revision，恢复的是那一个不可变快照而不是原实时内存栈/全历史。恢复的store仍可bind null恢复原共享定义，后续revision单调继续。旧持久记录需要哪个版本就保存哪个完整envelope；对账和资源关闭不删除业务未知的必要版本记录；内存旧tenant无Pin时可回收。跨进程真实文件/DB原子写入由durability层管，VersionStore API不声称自身是磁盘数据库。

import stable ID 对应的 package/version/operation/ABI/端口类型/返回变化、local→import、import删除均视为不兼容默认拒绝（即使类型碰巧相同）。显式破坏性批准仅发布新版本，不能自动grant新provider或修改已经运行的旧版本。导出图和持久化声明本身绝不提供 native capability 权限，恢复后仍由宿主明确注册相同BindC版本。
