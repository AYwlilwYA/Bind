# Bind V30 快速入口
已有项目仍继续使用原来的 profile / ProgramPin，既有批准不隐式升级；新普通纯值源可以选择命名 profile，免填核心路径和哈希。安装内新CLI路径 bind-public-cli-release-v30-next/bind，以下 bin 是这个命令。

    bin check --source program.json --language-profile pure-collections-v32
    bin run --source program.json --language-profile pure-collections-v32 --args '{}'
    bin compile --source program.json --language-profile pure-collections-v32 --output app.elf

List/Record/Map 现有操作名字、程序图、类型约束不改，是运行时把重复拷贝减少了；新可选profile只认同步纯值 ordinary 源，不兼容任意外部接口、scheduler、workspace直接升级。旧默认不变。

局部查看：先用 graph_index_v33.py build 验证指定快照；原 bind preview/commit 产生新 revision 后，用 --base-pin 指向已建好的直接上版，在私有缓存目录稀疏更新，随后 query --pin 精确对应新快照。该派生缓存不能用来提交、宣称当前头或存业务批准。旧 graph_index.py 仍可使用，不迁移旧缓存。

C++互转：先从原C++生成 base.json 和 identity map，再对权威Bind图做修改（单独的新文件 edited.json），从当前图投影到C++：

    bin translate-language --from bind --to cpp --profile cpp-gcc14-closed --source edited.json --cpp-base-source base.json --identity-map base.json.map.json --output derived.cpp

用配套GCC14、-fsanitize=undefined -fno-sanitize-recover=all实际编译执行。再通过V29教程的cpp→bind命令核验投影的真实语义；目前受限闭合子集，不要求或声称恢复未观察的模板和完整ABI。参看 bind-cpp-roundtrip-v33 的真实样例。

目标对齐与修复：准备独立GoalStore及明确业务规则、有限目标和实际输入，再调用 node-goal-repair diagnose。它只能在已授权的候选集合中找唯一、完整证据且旧gate通过的修复；必须明确执行commit和原CAS才能生效。没有因果证明就UNKNOWN，不随意改目标。具体新手教程见旧入门与 bind-v30-goal-repair/README。

[实际新手操作、目标范围和 C++ 执行契约](V30-OPERATIONS.zh-CN.md)。
