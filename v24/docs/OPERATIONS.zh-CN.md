# Bind 操作手册：我想做什么，就找对应命令

[新手从零开始](START-HERE.zh-CN.md) · [语言指南](LANGUAGE-GUIDE.zh-CN.md) · [操作手册](OPERATIONS.zh-CN.md) · [AI指南](AI-GUIDE.md) · [示例](examples/)

先完成 START-HERE.zh-CN.md 的入门。以下以完整 V26 工具包为例；在安装根目录设置 B 指向实际版本 bind，D 指向本说明和 examples 的目录。

## V31 新增实际操作

[多种结果类型、精确局部读、真实因果修复、图形签名、C++和新库](V31-OPERATIONS.zh-CN.md)。旧权威和目标保持。

## V30 新增实际操作

[持久集合、版本化稀疏索引、明确目标修复、准确 C++ 反译](V30-OPERATIONS.zh-CN.md)。已有工作区及原批准保持。

## V29 新增实际操作

[命名纯值编译、精确局部索引、显式跨包签名与 C++ typed PortID 导入](V29-OPERATIONS.zh-CN.md)。原有默认工作区 pin 保持不变。

## V28 新工作区：操作稳定节点

[新手稳定节点练习](NODE-WORKSPACE.zh-CN.md)介绍显式创建 node-edit-v1 工作区、图形选择、精确 pin 和局部 NodeID 查询，借助现有门禁安全插入、替换、删除节点。旧工作区不自动迁移。

## V27 的新建项目与紧凑局部阅读

已安装 V27 完整工具时，无需手写 JSON：

    $B new-project --template hello --directory ./my-hello
    $B run --source ./my-hello/main.bind.json
    $B new-project --template add --describe

[完整新手流程](BEGINNER-NEW-PROJECT.md)包括显式接受练习规则和新建可编辑 Project。

AI 或人只读一个稳定定义，不必扫描整份中型 JSON：

    $B text view --source "$D/examples/add.bind.json" --definition add

更改紧凑文本须实际工作区、当前 ProgramPin、准确预览 token，只有原独立门禁通过才提交。文本仅为结构投影，不是另一份权威源码。旧的局部文本模式使用版本绑定的位置/摘要。V28 的显式新 node-edit-v1 工作区另外支持稳定节点身份；文本仍是视图，具体允许的写入范围见 [实际操作](NODE-WORKSPACE.zh-CN.md)。

## 日常开发与调试

| 我想做 | 实际入口 |
|---|---|
| 看有什么命令 | $B --help；$B run --help |
| 校验一个程序但不执行 | $B check --source "$D/examples/add.bind.json" |
| 直接运行 | $B run --source "$D/examples/add.bind.json" --args '{"x":3,"y":4}' |
| 列出定义 | $B query --source "$D/examples/add.bind.json" --request '{"relation":"contains"}' |
| 精确展开 add 的定义 | $B read --source "$D/examples/add.bind.json" --id add |
| 查看调用 add 的地方 | $B query --source "$D/examples/add.bind.json" --request '{"relation":"incoming","select":"add"}' |
| 看 add 调用的东西 | $B query --source "$D/examples/add.bind.json" --request '{"relation":"outgoing","select":"add"}' |
| 自动派生程序流程 | $B query --source "$D/examples/add.bind.json" --request '{"relation":"flow","detail":"overview"}' |
| 查看约束关系 | $B query --source "$D/examples/add.bind.json" --request '{"relation":"constraints","select":"add"}'（此例无业务约束） |

这些对象查询读取的是实际程序，不是 AI 手写索引。复杂图可以按 section/offset/limit/max_bytes 分页，并核对旧图身份。实际运行轨迹与静态可能路径不同；未知不是错误，也不是通过。

### 编辑真实工作区

教程 setup-demo.py 为新手准备了新工作区。真实项目不是由任意 JSON 编辑器直接修改 SQLite 数据库。优先打开网页 Studio（本地 --allow-commit 显式允许发布）：

~~~sh
python3 bind-public-cli-release-v26-next/studio.py --workspace /path/workspace.json --allow-run --allow-commit
~~~

1. 在左侧选择模块/共享函数。
2. 在定义细节编辑参数、类型、对象连线或函数本体。
3. 先预览，检查提示、影响范围、新参数连接。预览不代表发布已通过。
4. 明确提交，让真实业务规则及检查运行。通过才得到新版本；错误时旧版本仍可用。
5. 修改后重读当前 ProgramPin；如果其他人已经更新，旧操作会过期。

需要修改调用关系时：直接定位函数字段/端口，不复制函数本体。需要增加参数时：派生规则明确适用的旧端口，系统自动补安全直接调用；不确定的新值仍是待补槽。已有动态/闭包引用需另行处理，不猜测。

进阶 CLI 工作区操作：bind init、query、read、preview、commit、signature draft/preview/commit。这些命令需要精确工作区、ProgramPin、请求和预览 token。不要自己编造 token 或 approved hash，见 AI-GUIDE.md。已有示例工作区也可以使用只读模式。便签命令 bind notes list/history/mutate 或网页便签独立存储，不把说明改成程序执行。

## 编译与其他语言

详见 START-HERE 第6节的真实原生/C/JS示例。C 输出需带 checked-width 辅助头；JS 用 Node 运行。不支持的目标语言类型或业务规则会明确拒绝。

兼容入口：
~~~sh
$B translate-language --help
$B inspect-c-declaration --help
~~~

Python→Bind 的入门例（保存为 sample.py）：

~~~python
def add(a: int, b: int) -> int:
    return a + b
~~~

实际可运行的受限 profile 示例（普通 Python int 在这个显式 profile 限定为有效 i64 范围，而不是任意大整数）：

~~~sh
$B translate-language --from python --to bind --profile python-range --source "$D/examples/add.py" --entry add -o ./python-add.bind.json
$B run --source ./python-add.bind.json --args '{"a":3,"b":4}'
$B translate-language --from bind --to python --profile python-range --source ./python-add.bind.json --notes ./python-add.bind.json.notes.json -o ./python-add-return.py
~~~
使用库中实际示例/适配器，没有通用无注解 Python 兼容保证。导回原语义时保留导入产生的 notes/map；见命令帮助，切勿丢弃身份映射后猜测。V27 会加入实际官方 TypeScript AST 子集。

C 函数指针查看不需要写运行程序，保存以下为 signal.c：

~~~c
void (*signal(int sig, void (*handler)(int)))(int);
~~~

~~~sh
$B inspect-c-declaration --source signal.c --namespace libc --abi lp64-signed-char
~~~

读 display 字段：参数 handler 是接收 i32、返回 unit 的 CFn，register 结果同样是 CFn。此命令不会注册或调用信号。

## 库与包

完整安装根可执行真实示例：

~~~sh
LIB=./bind-v25-merge/generated
$B package-lock --package "$LIB/MergeApp@1.json" --package-entry merge_numbers --library-dir "$LIB" --output ./merge-tutorial.lock.json
$B run --package "$LIB/MergeApp@1.json" --package-entry merge_numbers --library-dir "$LIB" --library-lock ./merge-tutorial.lock.json --args '{"base":{"a":1,"b":2},"left":{"a":3,"b":2},"right":{"a":1,"b":4},"limit":16}'
~~~

这会得到成功合并 {a:3,b:4} 的结果。固定版本锁只记录已检查的普通本地依赖，不能自动给外部库权限。原包不改。若新旧版本冲突，先查精确坐标和 TypeID，不下载随机替代版本。V27 本地 package-pack/install 分发功能仍限其实际发布范围。

## 业务目标、流程、预测与纠错

初学者不用先学习这组高级命令，但项目足够大后需要它们：

- goal：维护与源独立的目标草案、历史、显式批准；不是让实现自己修改目标。
- evidence-flow：读取实际运行/事件和已批准目标，产生结构与观察的证据图。
- explore：按明确有限输入集实际探索，不证明所有可能路径。
- goal-diff：同一独立目标、两份实际证据的跨版本差异，区分回归、恢复、保留和未知。它不证明根因。
- repair diagnose/propose/test/commit：分别诊断、提出、验证、显式提交。未验证的候选不能自动更新。
- durable-worker / durable-claim：已有限本地合成持久运行证据。不代表任意真实支付、外部服务可自动恢复或回滚。

具体复杂参数的取值由 help 和 release/profile 提供。初学者优先用 Studio 查看独立目标与实际结果后再确认修改。AI应先取得独立目标和真实证据，不应因为编译通过就宣布业务正确。

## 常见失败怎么办？

| 错误 | 先检查 |
|---|---|
| E_TYPE | 值的类型、参数端口、记录字段或业务角色是否吻合 |
| E_REF / E_REFERENCE | 被引用函数、变量、旧参数是否存在 |
| E_BOUNDS / E_DIV_ZERO / E_OVERFLOW | 索引、除数及固定宽度计算 |
| E_CONSTRAINT | 现有独立业务要求；不要删掉要求 |
| E_STALE / E_PIN | 当前版本、精确内容身份；重新读取 |
| E_BUDGET | 运行限额。过低会正常拒绝，不意味着自动成功 |
| E_TARGET_UNSUPPORTED | 当前目标后端不能保持这部分语义，应使用确实支持的运行方式 |
| E_ENGINE | 工具或核心文件身份不匹配；重新使用准确安装包 |
| E_SCOPE / E_PENDING | 当前操作越出支持范围，证据不完整或候选歧义 |
| E_LIBRARY_LOCK | 精确包版本、内容身份与依赖闭包 |

目前没有成熟的全平台原生IDE、全语言兼容、任意业务自动纠错/流程证明或全自动大型软件迁移。先在受支持范围内实际验证，再发展其余能力。
