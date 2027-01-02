# 用 Bind 自己维护历史五包母编译器：去掉重复参数检查

这是一次**真实已接受的独立合成项目小提交**，不是另写一个玩具编译器，也不是正式 V186 编译器工具链的升级。母编译器是原公开历史五包、118定义、347端口的 Bind 自身程序图，能输出目标 C++ 描述。原有公开母图、其历史精确哈希及旧文档不覆盖。当前新源码可供独立复现，但没有生产批准、Store、Pin、回执或工具二进制。

原公开 [母编译器源图及规则](../bind-mother-compiler-maintenance/MAINTENANCE.md) 已实现此前的 put 记录字段类型修复。此次发现新的性能/维护问题：check.prim 每检查一个参数，会执行同一个错误退出检查两次。

~~~text
z = check.expr(arg, ...)
if not z.ok: return z
work = z.work
if not z.ok: return z  # 冗余
~~~

第一条拒绝保留。它通过后才执行对 work 的局部赋值，这不修改 z、z.ok 或任何外部状态，因此第二条判断无法增加安全性。只删除第二个真实图语句及其子树。正常错误出口和类型失败仍必须保留。

## 原生图方式进行同一维护

适用已真实安装且支持普通 GraphMove 源图的 Bind 0.1 工具，例如此次实际验证的 V186 Linux x86-64 工具。不要修改原母图、手写完整源码文件或重写数据库。公开源码学习版不等于这个正式权限。

~~~sh
BIND=/path/to/actual/installed/bind
REPO=/path/to/public/Bind
BASE="$REPO/v24/bind-mother-compiler-maintenance"
EX="$REPO/v24/bind-mother-guard-maintenance"
WORK=/path/to/new-synthetic-mother-workspace
mkdir "$WORK"
cd "$WORK"
"$BIND" project plan --source "$BASE/mother.bind-graph.json" --policy "$BASE/baseline.rules.json"
~~~

阅读原三条独立规则：无效编译选项、读取不存在的记录字段、文本误声明整数返回。只有你认可自己的新合成项目规则后，再将真实 plan 返回的独立规则 SHA 填入：

~~~sh
REVIEWED_SHA=填入真正审查后的独立规则摘要
"$BIND" project start --source "$BASE/mother.bind-graph.json" --policy "$BASE/baseline.rules.json" --approved-spec-sha256 "$REVIEWED_SHA" --edit-graph
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request '{"relation":"standard-definition","definition_id":"Bind.Compiler.Front@1::check.prim","max_bytes":65536}' > definition.json
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request '{"relation":"node-list","definition_id":"Bind.Compiler.Front@1::check.prim","cursor":0,"max_bytes":65536}' > nodes.json
~~~

在实际 nodes.json 查看路径 body/19/body 的 block ID，并确认其下第1、2、3项（零开始索引）分别是第一守卫、中间赋值、第二守卫。如果页面没覆盖此处，继续原分页查询，不猜ID。下面用你这次查询到的真实 BlockID 替换：

~~~sh
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request '{"relation":"standard-block","block_id":"实际查到的BlockID","max_bytes":65536}' > block.json
python3 -I -S -B "$EX/make-delete-request.py" definition.json nodes.json block.json delete.json
"$BIND" project preview --pin pin.json --request-file delete.json
~~~

辅助脚本严格要求原源摘要、同一真实Pin、原重复内容与三个稳定节点/块指纹全部吻合，再产生原 standard_statement_delete_v1 请求。此脚本不操作数据库、不提交，也不适用于新母图再次删除。查看预览的候选源摘要、退役子树、第一条守卫和其他稳定节点；预览没有执行Gate。只有明确审查并接受你自己这一次局部修改，才使用真实预览 token：

~~~sh
TOKEN=填入自己刚审查的真实预览token
"$BIND" project commit --pin pin.json --request-file delete.json --preview-token "$TOKEN" --next-pin pin-next.json
"$BIND" project snapshot-source --pin pin-next.json --output my-mother-next.bind-graph.json
~~~

旧Pin必须拒绝；不要覆盖旧Pin或猜测实际当前版本，也不要删除第一条守卫。若任何前提或原独立规则拒绝，停止。原 commit 必须重跑原完整 Gate，只有通过才能推进 HEAD。

## 独立实测

新的 [母图实际源码导出](mother.bind-graph.next.json) 的 canonical SHA-256 为
8bb06c52a5a8132535cbfe5cb7b8f8edd4c8acf4ea4b62777199433cfd2e2c3e；原公开源码文件 SHA-256 为 28718e5b8c433cdd3c0dad507ce55ffdc75bcc3892571effb89b15f27a2815ca，原 canonical SHA 为 af55692ccc4ec292504addcc8e9273066247a7b44a184a70a7b464f5a5847621。精确比较全部源，逆向插入被删的原语句可恢复全部旧公开图；五包118定义不变。

- 真新合成r1→r2，原三条独立业务Gate全部重新通过。19,792个稳定节点中仅选定子树的8个退役，其余19,784个保持，0新增；23个后续节点因同块删除位置移动、原内容不变。真实错误块摘要、错误预览token、旧Pin拒绝，精确查询被删语句明确E_ID_RETIRED。
- 三个新的独立目标见 [cases/independent-expected.json](cases/independent-expected.json)，两个原公开控制仍见 [原记录put目标](../bind-mother-record-put-research/README.zh-CN.md)。独立原核心执行合法嵌套算术结果21、文本/记录组合9；非法嵌套乘法传入文本静态E_TYPE。
- 五个目标在原r1和已接受r2的源与独立checked IR各实际执行一次（共20次源/IR执行），与保存后的真实工作区运行相同。正常目标完整编译描述逐值相同，非法目标完整诊断逐值相同，峰栈相同；原始生成证据和批准等不在公共文件内。

| 实际输入 | 原解释步骤 | 新解释步骤 | 减少 |
|---|---:|---:|---:|
| 新嵌套算术 | 26,772 | 26,722 | 50 |
| 新文本/记录 | 24,861 | 24,826 | 35 |
| 新非法参数 | 8,514 | 8,504 | 10 |
| 原合法put增加字段 | 25,106 | 25,081 | 25 |
| 原缺失字段拒绝 | 14,598 | 14,573 | 25 |

这是删除一处实际编译器重复工作后的有限解释器步数证据，不是整体编译性能提高或全部输入等价证明。本次未重新编译所生成目标的C++或母编译器新ELF，不把历史直接机器码或已有完整构建当新结果；没有改变正式语言、原核或默认工具身份。此源码可作为下一次实际母编译器维护基底，由新项目独立审查而非自动迁移旧权威。
