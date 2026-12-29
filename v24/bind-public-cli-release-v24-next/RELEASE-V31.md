# Bind V31 — 多出口类型穷尽、精确局部语义和真实跨调用因果
原核心默认不改，各个特性选择版本化 profile。原14项独立目标不改，目标地图见 bind-v31-docs/GOAL-MAP-V31.zh-CN.md。

**多出口只声明一次。** 在实际普通函数的 exits 映射定义稳定退出ID和各自payload类型，不另写returns。普通call自动返回完整Sum，直接用现有match穷尽。举例（下列是V31实际只读可逆投影格式，不是Python执行）：
    
    def reserve(sku: text, qty: i64) -> Exits({'Missing': 'text', 'Reserved': 'i64'}):
        # 内容示意；实际完整例见 typed exits fixture
        ...

若库存可用，Reserved带剩余数量；找不到商品，Missing带商品名。调用方写 match 并处理每个退出；遗漏新增Backorder静态拒，不再手写多个字符串比较。真实43个源/独立IR/native与独立业务oracle，8实际ELF、60请求3918步241原生regions，旧legacy多退出保持原shape；typed exit payload必须真实静态证明，旧weak-Any假证明源码/独立IR/原生发射均拒。纯同步明确命名 profile pure-typed-exits-v33 包含V32持久数据与V30类型/循环能力；旧源、用户workspace和默认核心不静默更新。

**人类可读结构投影。** 当前 text view/roundtrip 支持 typed exits 和普通 match case（原退出身份、绑定、顺序保留），以及 break/continue；真实库存三定义源字节一致，loop源字节一致，故意换case/exit被拒不发表；旧17定义结构投影仍无损。新增语法投影目前明确只读，真正修改需原图权威。可查看 evidence/v31/batch.bindview 或 bind-v31-typed-exits-source/fixtures/batch.json。

**AI 精确读一个局部，不用读整图。** graph_index_v34.py 支持小子树、签名、调用参数有序边及目标签名、稳定NodeID历史与退役，预算不足只明确摘要而非残缺对象。真实母编译器118定义779边、398B调用子树；独立进程同局部查询中位178.88→75.67ms，source读取0；索引额外2.89MB是空间换按需局部读。真实add(a,b)→add(a,a1,b)声明a,a1,b，原调用求值a,b,a1保留、N8身份保持、结果33。真实母rev2只变化33条/继承1336，102400B vs冷2867200B，所有1369条逻辑记录完全相同。新版本仍从实际权威完整验真，缓存非当前head、不能用来提交；按原Gate/CAS。

**真实跨激活因果。** 独立新解释核心及observer，原V34强目标262505b8…批准原字节保持。真实执行dispatch PC/stack、callee return及caller实际栈接收、独立checked IR令牌传播，证明 freight return→caller result→shipping_total真实return operand→正在消费的taxable.shipping。正确ge原阈值实际106，强目标值及cause双匹配；错gt116冲突，同值未被消费的另一次生产不被当成数据源，截断/伪造拒；两种正确有限候选仍UNKNOWN不猜。11真实source/独立IR trace逐事件等价。新trace仅解释同步scalar范围；不改旧trace/native ABI，不代表一般因果求解。

对应组件：bind-v31-typed-exits-source、bind-v31-local-read、bind-v35-call-flow。具体入口与限制见 bind-v31-docs/START-HERE-V31.md。

**原强目标真正修复、不是换弱目标。** 在原 node-goal-repair 上显式选择 --flow-profile call-flow-v2。仍用旧工作区实际core、原Gate/CAS，不换工作区或原批准；候选需两个实际核心独立admit同一精确checked-wire，四组source/IR真实值及步数一致且v2 trace验证才消费因果。原强目标同一批准hash，真正N26 ge唯一时显式实际commit，当前106/历史116、原三业务116/46/121，原旧门禁和registry不变。双解/截断/同值错误producer/wire不同UNKNOWN，缺组件/不兼容核心/旧版本明确拒。旧默认trace仍UNKNOWN。当前不是通用修复证明。
 
**实际大型母编译器原生跨过64函数。** 独立版化 bounded-pure-two-bank-v1 driver，旧原生入口依然保持旧guard；真实母本115可达/20,815 ops/2.713MB IR，旧维护117可达/20,977 ops，由完整原source/独立checked IR检查、真实七个package partition机器对象、原生ELF运行，16组原/维护VM/native和真实独立旧编译器案例相符；根独立重新生成115母本实际native 10082步331原生regions、完整已批准预期结果一致。维护97区域复用20重编。新有界128 actual native边界，129独立core承认但新profile E_RESOURCE无产物；旧公开母本仍拒，schema5/host/scheduler/trace拒。原始母编译器本身的历史业务包括生成C++代码或诊断，但本轮母编译器机器码由Bind直接native模块encoder生成，并非把Bind母本转生成C++编译。一次私有driver约10s、本体冷AOT约2.7–2.85s，维护1.63–1.93s，真实全量检查/真link保留。同一硬件有限观测，不与不同机器/旧C++ benchmark直接比较，未突破全部高级typed规模组合。

**从调用卡编辑签名，初学者不必写JSON。** 实际node-edit-v1 Studio新面板一键展开同一DefID，真实列出调用方和原实参；选择类型、常量、旧变量或纯派生，添加新port并用选定NodeID表达式联接。两种实际24/18 HTTP及真实DOM事件各完成5处迁移、5原业务、结果33，未绑定无令牌、错业务E_CONSTRAINT、stale409/CSRF403，旧26 HTTP派生+便签回归。当前未验证浏览器视觉或独立桌面GUI。
 
**C++新增显式 cpp-gcc14-control**：实际Bool入/出、已初始化局部变量、赋值、普通前置判断for/while，真实GCC AST/语言树/标签链导入，16实际函数定义、6局部ID；base61有效+7域外拒，edited62有效+6域外拒，共136实际执行，三个实际编辑后反译重新导入当前图及IR精确一致。原cpp-gcc14-closed保持；不承诺任意跳转、未初始化/逃逸/遮蔽局部、完整C++ ABI，仍需GCC+UBSan，for反向投影为while是语义投影。

**新普通标准库 Bind.Time.UTC@1**：4个公开API，Unix秒与UTC日历/严格ISO互转，Result精确错误，Gregorian 0001..9999/无时区DST闰秒。348组独立datetime/VM/IR/native oracle全等、6 ELF；复用已授权IO2/Std6真实CSV流分块，3有效2拒绝，旧32回归，实际文件效果仍明确只支持原interpreted授权范围；纯普通库无新宿主权限。根实测-1→1969-12-31 23:59:59。

对应新组件 bind-v31-causal-repair、bind-v35-bounded-large-native、bind-v31-signature-ide、bind-cpp-control-v34、bind-v34-stdlib-utc。

**实际应用参数标准库 Bind.Args@1**：一次typed声明指定位置/命名参数、Flag、整数范围、文本、枚举、默认/必填，严格重复/未知/缺值等错误，普通Result。真实报告工具按参数生成CSV或JSON而非打印计划，根实测选前2行生成 index,value/0,4/1,7。218组独立oracle及VM/IR/native，3实际ELF，旧Std9 23回归；通过已分词args列表，非自动读取OS argv、非隐式文件写。见 bind-v35-stdlib-args/README.md 和fixtures。
