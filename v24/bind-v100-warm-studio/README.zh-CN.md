# 普通多入口 Studio · 严格已验收 Pin 的认证局部导航（V100）

仍是同一 Bind 0.1 程序权威与同一个图工作台。原 V99 需要反复读完整 accepted snapshot；本次只在有本机明确目标目录、普通 role-free multi-entry-edit、当前 exact ProgramPin 时启用缓存加速。冷启动有一次实际公开 `standard-workbench-session` 原 authority operation，内部原 Workspace 创建/读取和原策略/engine/snapshot 校验保留；只避免泛查询重复材料化，并核对既有 HMAC index 的相同 ProgramPin、原 Gate SHA、原 engine pins、原 approved policy SHA、原 root/IR、稳定 registry。原 Gate是已经接受的实际有限用例证据，不把它假装成当前又执行了一遍。

同一只读 SQLite 连接上的 PRAGMA data_version 是**保守变更监视**，不批准任何内容，也不是数据库新权威。首次原验证前后、每次局部请求前后检查同一连接 data_version、原DB/核心/配置/Policy/CLI/目录/Pin/目标文件/key及认证缓存链的 inode/大小/mtime 与已固定哈希，检查原认证manifest内容/engine token。变化/异常拒绝，不能自动换当前 Pin，也不能偷偷回退完整源扫描；需要明确重新打开、完整验证和新 exact cache。结果只表示当次检查观察到与原已验收 Pin 一致，不保证未来仍 current。显式旧历史读取仍使用原只读路径，不把历史当实时。受影响目标真实复测继续 V98 完整原 authority/GoalStore/原 Gate 验证，完全不减门禁。

暖图形导航：原HMAC目录分页、原DefID卡/PortID、稳定NodeID列表、精确局部NodeID/原值指纹、原明确入边。不能证明动态运行目标，明确unknown；太大节点只提供真实元数据/摘要/字节数或拒，不发明内容。点击调用链中的 NodeID 直接打开原 caller 和该稳定调用节点，再展开同一定义；独立实际目标行可直接打开原 branch NodeID。无需先遍历整个文件。显示每次认证记录数/认证payload字节/程序源读取0及全图扫描0，不把此数字误作整个HTTP/UI/实际执行的全部I/O。

原V99工作台入口、目标目录格式完全保留，继续：
    python <installed-cli>/studio.py --workspace workspace.json        --affected-goal-manifest local-targets.json        --affected-goal-manifest-sha256 EXACT_HASH
原V97 cache build 使用当前安装的精确CLI，旧缓存不能跨新CLI版本隐式复用。没有该本机目录的其它Graph/显式历史只读行为不改变。无角色/动态运行/外部效果新语义，不给编辑/执行/批准权限。认证局部缓存不是发布路径，真实候选要通过原Gate/CAS。

真实对照（同一121defs/6包母完整源+3 scalar contract根隔离工程，同一rev2原批准和Gate6）：
V99基线实际 cold 启动14.94s + HTTP session81.68s =96.62s；同一 session 读取共享 DefID19.31s、一页node list14.46s、单稳定 NodeID13.74s。原页大小与新有界40节点页不同，不能作等价页吞吐声称。原基线完整源读取未作I/O精确插桩，不能编造旧读字节数字；新暖认证payload和0 program source bytes为实际索引指标。

新V100同一实际隔离工程 cold启动1.08s，HTTP session12.25s，总13.32s；原公开权威首次校验含与认证header比对11.27s（原内部完整Workspace校验保留，不重执行所有原有限Gate）。暖实际HTTP：
* 48定义目录24.72ms / 50认证记录 / 160242B。
* 精确共享DefID27.26ms / 4认证记录 / 114975B。
* 40稳定节点页22.97ms / 44认证记录 / 136981B。
* 同一精确NodeID N10978 22.87ms / 5认证记录 / 116554B。
* 原明确入边19.79ms / 3认证记录 / 114749B。
上述五次均实际认证程序源读取0/全图扫描0，不含原module/CLI pin检查I/O。基线单DefID约708倍耗时差、同一单NodeID约601倍，实际本地样本不是跨环境保证。冷96.62→13.32秒约7.25倍；原Gate执行未加速、更没有删除。实际served Node DOM 6HTTP点击N3528真实caller稳定调用，再打开同一个actual callee，无图形画布浏览器渲染伪称。
真实并发外部CLI在同一隔离DB使用原preview + 全6 Gate/CAS提交rev2→rev3（75.48s），同一持续只读连接的data_version由2→3；旧UI NodeID/DefID/影响查询/独立复测/session及试图直接使用新Pin均真实E_STALE，无全源fallback；原明确历史rev2仍读取metadata，原V99 DB、Policy/Pins、两个独立GoalStore逐字节保持。外部提交是独立合成研究，不是用户生产修改。
