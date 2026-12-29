# 稳定节点：从零开始改一块积木（V28）

[新手入口](START-HERE.zh-CN.md) · [日常操作](OPERATIONS.zh-CN.md) · [AI使用说明](AI-GUIDE.md)

**先理解这件事：** 当你在程序前面插入一块积木，后面原本存在的积木不会因此变成另一个积木。过去定位依赖当前数组位置；现在新工作区可以给语句、表达式和语句块分配稳定 ID。两块内容完全相同的积木也有不同 ID。删除会退休原 ID，之后再插入相同内容也不会复用该 ID。

## 1. 创建一份可放心练习的新程序

以下假设你已经安装经过验证的 V28 完整 kit，且在安装根目录的 Linux / WSL 终端操作。这不是 GitHub 源码预览的开箱命令。不要在已有项目目录上覆盖创建。

~~~sh
B=./bind-public-cli-release-v28-next/bind
$B new-project --template add --describe --edit-profile node-edit-v1
~~~

读到三条独立演示规则：2+3=5、-2+5=3、0+0=0。只有明确接受这些练习规则才执行：

~~~sh
$B new-project --template add --directory "$HOME/bind-node-practice" --demo-policy add-three-cases-v1 --edit-profile node-edit-v1
$B run --workspace "$HOME/bind-node-practice/workspace.json" --args '{"a":2,"b":3}'
~~~

输出的 core.value 应为 5。创建时工具生成 workspace.json、project.sqlite、demo-policy.json、program-pin.json、实际练习编辑请求和入门讲义；数据库是唯一可写程序权威，pin 文件只是初始版本收据。以后不需要维护第二份程序 JSON。

旧工作区不会自动获得 NodeID，也不会被这个新建命令迁移。普通源文件和其他编辑模式仍按旧方式使用。

若已有受支持的旧普通工作区，可用 `bind node-fork --from-workspace 原工作区 --from-pin 原精确收据 --describe` 查看明确新建 Store 的计划，再用 `--directory 新目录` 替代 `--describe` 执行。原工作区和独立批准数据仍保持不变；新 Store 从修订1开始、身份独立，旧身份不连续迁移。已退休的旧定义、过时收据等未支持情况会拒绝，不能绕过。真实业务规则必须由你独立定义，不能拿三条练习规则冒充完整业务批准。

## 2. 图形界面进行第一次修改

~~~sh
python3 bind-public-cli-release-v28-next/studio.py --workspace "$HOME/bind-node-practice/workspace.json" --allow-run --allow-commit
~~~

打开终端显示的本机网页。选择定义 add、展开流程，点击积木上的“检查稳定节点”，查看节点 ID 和当前内容。右侧节点页也可以按已知 ID 直接找到该积木。选择末尾返回表达式，交换加法的 a、b 输入是等价练习；选减法则不满足独立示例。

先预览，确认影响，再提交。正确修改必须经过实际类型检查、原有独立业务用例和并发版本检查；错误修改不会更新有效程序。试验不是证明所有可能输入或业务目标都正确。插入、替换和删除仍有下面的操作范围。

只有明确加 `--allow-commit` 才允许发布。历史版本只读；普通文件的 Studio 只读。当前已经验证实际本机 HTTP 和 Node DOM 控件行为，尚非全平台浏览器绘制、触屏体验或成熟桌面产品。

## 3. AI 操作：不读取完整 JSON

初次创建的 pin 无需手算：

~~~sh
W="$HOME/bind-node-practice/workspace.json"
P="$HOME/bind-node-practice/program-pin.json"
$B query --workspace "$W" --pin "$P" --request '{"relation":"node-list","definition_id":"add","max_bytes":4096}'
~~~

在返回项查看 NodeID、BlockID 和精确摘要。在后续请求中使用实际返回 ID，不要照抄下方占位符：

~~~sh
$B query --workspace "$W" --pin "$P" --request '{"relation":"node","node_id":"N实际编号","max_bytes":4096}'
~~~

遇到 `next_cursor`，在同一个精确 pin 下继续下一页。内容超过预算会明确拒绝或返回元数据，不会偷偷截断成可编辑对象。需要完整内容时提高预算；需要摘要时使用 `expand:false`。这既不是完整代码阅读，也不是把不确定部分猜出来。

创建新练习时工具回执附带已填好实际 NodeID、摘要、作用域的 demo-node-edit.json 及可复制的预览命令，不需要新手自己计算哈希。加法示例另提供新增端口的实际签名草案。

编辑请求原语：

| 操作 | 含义 | 使用信息 |
|---|---|---|
| replace_node | 替换选中的一块积木，保留该块身份，被替换的内部子树退休 | node_id / old_node_sha / value |
| insert_before 或 insert_after | 在某语句前后插入新语句，新 ID | node_id / old_node_sha / block_id / value |
| delete_node | 删除选中的语句和子树，ID 永久退休 | node_id / old_node_sha / block_id |

这些不是直接写数据库的指令。AI先用 `bind preview` 获取真实候选和预览 token，再用相应 `bind commit` 明确提交。提交成功后从真实返回的 program 对象保存新 pin；初始 pin 文件不会自动成为新版本。历史 pin 仅在显式 `--historical` 读取时有效。

并行两个代理修改同一版本时，只有通过门禁并成功更新版本的提交生效；冲突方不能覆盖，应读取胜出版本、重新查询并预览。不要为了提交成功修改独立目标。

## 4. 能力边界

- 一个稳定身份在该 StoreID 的已接受版本链中不会因为前面插入了东西而改变，不是跨所有项目的全局 ID。
- 新语句需在现有语句或正确语句块中插入；尚无任意跨块移动、空块插入、原 Store 自动迁移或所有语言结构的任意编辑；显式 fork 是新的 Store。
- 共享函数新增稳定参数支持受限的直接调用迁移和明确派生规则。未给定的实际参数、不清楚的动态调用不会自动猜。原执行顺序必须保持；显示顺序不是求值顺序。
- 图和紧凑局部文本都是从同一程序对象生成的视图。文本/位置不能作为另一份可自行覆盖权威的程序；写入只能在已有精确 profile、pin、作用域和检查允许时发生。
- 预算限制的是返回给 AI 的内容，不表示大型项目内所有扫描、验证、编译都已经变成常数时间。仍保留原完整检查与独立业务目标。
