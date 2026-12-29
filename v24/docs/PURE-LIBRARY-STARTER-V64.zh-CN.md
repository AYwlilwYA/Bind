# 零基础：使用本地普通标准库

这个可选练习只添加六个已经公开的原普通 Bind 包：Bind.Sequence@1、Bind.Std@9、Bind.Date@1、Bind.Time.UTC@1、Bind.Checksum@1及新增Bind.CSV@1。它们是原结构化程序数据，不是自动安装宿主 DLL 的程序。实际验证的是下面四个纯值例子，不意味着 Std 所有功能都已运行：IO、宿主权限、全部原生目标仍需要对应的准确完整工具链和批准。不会自动升级或下载库。

安装时选择新的目录并明确启用 `--pure-libraries`。安装成功后请进入该安装目录（下例假设 ~/bind-library-starter），每个练习包含普通包源码 app.json、独立练习规则 demo-policy.json、规则哈希和由原编译器检查产生的 libraries.lock.json。

~~~sh
D="$HOME/bind-library-starter"
B="$D/bind-public-cli-release-v24-next/bind"
mkdir "$HOME/pick-total"
cd "$HOME/pick-total"
cp "$D/examples/pure-libraries/sequence/"* .
~~~

练习：从商品金额列表按下标选择部分商品，再相加。比如 [10,20,30]，选择第0、2项，得到40；重复索引也按原输入计算。错误下标不是猜一个值，而是返回明确的 Error。

已有具体锁文件可以直接运行以下步骤；想为自己的普通包生成新版本的锁，在另选不存在的文件名中执行：

~~~sh
"$B" package-lock --package app.json --package-entry main --library-dir "$D/library" --output new.lock.json --core "$D/bind-v37-flow-fix/bind-core-flow-fix" --core-sha256 72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
~~~

这个命令会实际检查入口，找出真实静态库依赖、准确版本/内容散列，不会覆盖旧锁，也不代表业务批准。两份锁都包含 Bind.Sequence@1 和 Bind.Std@9。新的项目若缺库文件或内容改变，正常拒绝。

阅读并接受四条独立演示规则后，建立实际可写的 Bind 工作区（不是生产批准）：

~~~sh
"$B" init --standard bind-0.1 --package app.json --package-entry main --library-dir "$D/library" --library-lock libraries.lock.json --workspace workspace.json --database program.sqlite --policy demo-policy.json --approved-spec-sha256 "$(cat demo-policy.sha256)" > accepted.json
python3 -c 'import json; a=json.load(open("accepted.json")); assert a["ok"]; print(json.dumps(a["program"]))' > pin.json
"$B" run --standard bind-0.1 --workspace workspace.json --pin pin.json --args '{"items":[10,20,30],"indices":[0,2]}'
~~~

预期 core.value 为 {"case":"Ok","value":40}。程序的唯一项目权威是 program.sqlite；原包锁保证旧依赖不被静默修改。每次改变业务规则仍需独立批准。

另有日期差（`date`）：left 2024-03-01、right 2024-02-28 得2，自动依赖 Bind.Time.UTC@1；CRC（`checksum`）：标准数字串 123456789 的 CRC32 为 3421780262，CRC32C 为 3808858755。CRC是差错检测，不是密码学认证。二者也分别有4条独立规则。复制各自练习目录到新的空项目，执行同样的 init，按各自 demo-policy.json 的 args 运行。六个包已安装不代表允许全部任意程序或宿主操作；缺失或修改内容不自动放宽原验证。

新增 CSV（csv 练习）：给定行/列字符串，输出明确 UTF-8 字节，原 CSV 格式统一加双引号、内引号成对、每行CRLF。案例含中文、引号、空字符串、换行、空表和超界：limit=0 且至少1字节即明确 TooLarge，不输出部分结果。返回的是字节列表而非写磁盘，不赋予IO权限。CSV引用并不防电子表格公式；导入不可信表格需另外明确安全策略。
