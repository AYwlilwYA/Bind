# 一次认证查询多个局部图对象：独立候选（尚未接受）

原一次 ports/refs/node 都由完整原只读 Project 验证当前 head、历史
初始锚点及其 Gate/原origin，并在末尾重新验证当前 head。大图多条
查询因此多次重复同样的外层整图认证。本候选拟将2–3个原已有的
合法只读请求并成一次认证会话，逐个原函数查询结果，不改图或缓存
跨Pin，不替代完整原checker/Gate。

明确数据格式（这是待验证新源，不是现有正式CLI可用命令）：

    {"relation":"standard-navigation-batch","max_bytes":8192,
     "requests":[
       {"relation":"standard-ports","definition_id":"<真实DefID>","max_bytes":4096},
       {"relation":"standard-refs","definition_id":"<同一真实DefID>","max_bytes":4096}
     ]}

每条只能是原 ports/refs/node；max_bytes分别和整体严格512..65536，
不得超过3条、嵌套、写操作、重复或伪造Pin。每个结果仍来自原
own_query 或 locked.query，先核同已选真实Pin，前后原watch与
只读Project、原当前快照字节不变；任一步失败整组无返回前缀。
末尾原head、完整原鉴别、data_version、inode、历史r1及Gate校验
继续存在。未修改原引擎、图、Gate或own-graph scope。想加入
affected仍需独立真实own-origin/静态调用闭包验证，不在这份候选中。

## 实际检查及限制

固定原current-flow522源码（聚合 be34f2f0…）用零fuzz原始
navigation-batch.patch，在内存计算原workspace SHA变化和完整
五件拓扑依赖：workspace → ordinary_readable_run/project_quickstart
→ bind → studio。522件总数不改变，其余517件字节/模式不变，
无旧受影响SHA残留，原Core/Engine/own adapter源码不改。
新源码聚合15362375ecc50a9f691e94d64d1d9639827059212338c1ed3d21b1e93b62dd40，
新CLI SHA44fbd98295dcbf6d6889e244156c2401fd5a653e24117df3b6fe5c321d01ee2d。
原完整workspace代码只作独立临时diff，超过单阶段峰4KiB的
资源失误保留；已核原+patch可逐字重建，立即清该新临时副本，
不改旧源。

实跑原当前真实小仓储r2的旧CLI收到 E_SCOPE（local-source graph query only）。
原DB/WAL/Pin内容未变，仅原SQLite SHM元数据时间变化。
原CLI内的实际workspace固定SHA不能接受新workspace，故没有搭旧CLI
运行新代码，也没有物化新源码树或注册新工具。独立纯fixture实际
执行从精确候选提取的调度函数：2/3条正例、14种负例（超界、
嵌套/写/错Pin、snapshot变化、watcher陈旧、后续原查询失败等）
符合预期。模拟数据及watcher不是原真实引擎/认证，不是Mother大图
证明，不声明用户旧Pin可用于候选，更不报告任何提速百分比。

## 可复建和下一步

从此前合法现实current-flow源码根（实际522件，自身完整固定聚合）：

    python3 -B check-source.py --base <真实原current-flow完整源码根> \
      --patch navigation-batch.patch

只读重建内存预期字节及精确 SOURCE-MAP.json；可选 --map-output
指定全新文件。新CLI必须通过原真实合法独立构建/注册/来源与
protected-root 核验，不能修改已有正式工具或假造learning收据。
届时先在明确的新小图实测：各单独原查询与新批查询逐字规范结果
对照，真实错/旧Pin、错误目标、预算、并发watcher与全部原独立
Gate一致；若希望使用某个已有工程，必须先通过正常原完整engine
和locator/Pin身份验证，任何拒绝都停止。再决定真正Mother验证，
不依赖本轮纯fixture的性能猜测。
