# V30：如何运行、修改、检查和跨语言投影

[从零开始](START-HERE.zh-CN.md) · [稳定节点练习](NODE-WORKSPACE.zh-CN.md) · [V29 实际操作](V29-OPERATIONS.zh-CN.md)

以下使用已经核验完整的 V30 Linux x86-64 / WSL kit。GitHub 源码预览不带全部精确编译件；不要为启动而跳过版本与运行时核验。

## 1. 第一次写程序

~~~sh
B=./bind-public-cli-release-v30-next/bind
$B new-project --template hello --directory ./my-hello
$B run --source ./my-hello/main.bind.json
~~~

返回 hello bind。想实际图形编辑，先明确接受 add 的三条演示规则，再创建新工作区：

~~~sh
$B new-project --template add --describe --edit-profile node-edit-v1
$B new-project --template add --directory ./my-add --demo-policy add-three-cases-v1 --edit-profile node-edit-v1
python3 bind-public-cli-release-v30-next/studio.py --workspace ./my-add/workspace.json --allow-run --allow-commit
~~~

打开本机网址；原稳定节点、签名、前后插入、删除和受限小提交逻辑保持。不会自动迁移旧工作区或把演示规则冒充真实批准。

## 2. 新运行时如何选择？

Map、List、Record 现有操作不改，只减少物理数据复制。选择明确命名 profile，即可按已安装的准确核心运行，不用自己填哈希：

~~~sh
$B run --source bind-v30-collections-source/fixtures/list-batch.json --language-profile pure-collections-v32 --args '{"data":[0,1,2,3],"index":2,"rounds":3}'
$B compile --source bind-v30-collections-source/fixtures/list-batch.json --language-profile pure-collections-v32 --output ./list.elf
./list.elf --args '{"data":[0,1,2,3],"index":2,"rounds":3}'
~~~

旧值2，新值5，长度4；旧列表未被覆写。真实 AMD64 机器码是明确目标，不由 C/C++ 业务翻译取代。旧默认核心、pure-advanced-v30、pure-persistent-v31 和工作区旧 pin 均保留。本新命名 profile 仍只接受普通同步纯值及准确配套工具链，不能覆盖原工作区 engine、不能直接授权任意异步/宿主/Float/SDK。缺件或不支持会拒绝。

为什么更快？更新1万项列表的一个值，之前复制1万个元素槽，现在只复制最多32个叶槽及路径最多10树节点，其他共享。300次更新累计申请72.07MB→0.842MB；真实整段 Bind 解释进程中位64.04→12.56ms，公开CLI中位192.67→150.78ms。实际 VM/独立IR/native值、5443逻辑步一致。4千字段 Record 直接核心170.84→58.82ms。不是RSS、不是所有软件或小集合都快；keys、序列化、完整检查、逻辑资源仍计入，不降低检查。1万字段内部原语测量不代表源级 Record 的4096字段限制改变。

## 3. 大项目局部查询：旧版本和新版本分别保存

用 graph_index_v33.py（旧 graph_index.py 仍在，不迁移旧缓存）。首次从明确权威快照构建；已有工作区提交一个新版本后，为新版本执行稀疏构建：

~~~sh
I=./bind-public-cli-release-v30-next/graph_index_v33.py
python3 "$I" build --workspace ./workspace.json --pin ./old-pin.json --cache-dir ./private-cache
# 用原 bind preview/commit 发布经过实际门禁的新版本，并保存返回的 new-pin.json
python3 "$I" build --workspace ./workspace.json --pin ./new-pin.json --base-pin ./old-pin.json --cache-dir ./private-cache
python3 "$I" query --cache-dir ./private-cache --pin ./new-pin.json --request '{"relation":"context","select":"main","max_bytes":8192}'
~~~

两个 pin 都是原真实版本回执，不是任意造的哈希。旧 pin 如已是历史，build 需要显式 `--historical`。同一私有缓存只写新快照变化的记录，祖先和旧缓存不被覆盖。链的深度到8后重新做完整 checkpoint。丢祖先、损坏记录 E_CACHE；pin 无对应索引 E_CACHE_MISS，不能假装得到空调用表。续页仍需准确 pin/context digest/offset。

实际自有118定义、779边母编译器原354条逻辑记录，两次更新只写6/7条，文件36,864/32,768B vs 921,600B，每轮仅重新走查3定义，与冷重建逐记录全一致。完整源仍验真，分层查询可能略慢；不声称全局构建速度提升。缓存是派生读取工具，不代表当前 head、运行语义、批准或另一份程序权威。缓存及随机密钥不要上传。

## 4. 业务规则发现错误，怎样有依据地修？

不是让 AI 看输出自行猜正确答案。原程序的已批准规则之外，可以由用户独立批准一个目标（例如实际运费阈值），指定输入和允许的观察/因果关系，再指定允许尝试的稳定节点与候选。原目标不能由修复程序修改。

已有准确独立批准的 GoalStore、目标修订和摘要时：
~~~sh
$B node-goal-repair diagnose --workspace ./workspace.json --pin ./pin.json --goal-store ./goal.sqlite --goal-revision 1 --approved-target-sha256 "$APPROVED_TARGET_SHA" --request-file ./authorized-repair.json --evidence-dir ./new-diagnosis
~~~

它仅比较明确授权的一个字段候选（有限比较/引用/整数值），重跑真实检查、独立IR和Flow观察。只有唯一完整满足独立有限目标且旧门禁通过，才有可审查 proposal。无因果证据、多个答案、缺失/截断轨迹、旧规则失败、不安全引用都会 UNKNOWN / E_PENDING，不能自行修改或发布。

实际合成17定义订单例：新独立目标指出阈值100应免费，旧规则遗漏此输入。限定候选只有 gt→ge 在较窄独立有限目标中成立，阈值输出116→106；旧三案例116/46/121仍通过，原批准/NodeID均不变。另一独立强目标要求跨函数严格因果，目前证据不足，即使所有值对仍 UNKNOWN。两个目标不是为方便提交而改弱同一目标。明确 commit 还须原 repair/preview token 和候选 SHA，重新跑证据再 CAS；没有跨不同 GoalStore 与 Project 的全局原子证明。不要给真实目标套用合成测试密钥或自动批准。

## 5. 将 Bind 中修改的对象投影回 C++

V29 的受限真实 C++ 入站保持；V30 新增同一已识别来源的精确反向投影。先实际导入得到 base.json 和 base.json.map.json，保留原身份。你修改得到明确、独立的新普通 Bind 对象 edited.json 后：

~~~sh
$B translate-language --from bind --to cpp --profile cpp-gcc14-closed --source edited.json --cpp-base-source base.json --identity-map base.json.map.json --output derived.cpp
~~~

只有 GCC 实际重新导入得到**当前编辑的 canonical graph 和独立IR完全相同**才发布派生 C++；不是把旧 C++ 机械复制回来。现有文件不覆盖。精确保留已观察 GCC 重载/具体模板实例，不承诺恢复任意原泛型、完整 ABI 或指针/类/直接 Bool 接口。现有 C++ 输入/输出类型/真实 PortID 查看 [V29 实际操作](V29-OPERATIONS.zh-CN.md)。

若执行生成的 C++，按明确契约使用 G++14.2、`-std=c++20 -O0 -fsanitize=undefined -fno-sanitize-recover=all`，再以匹配的程序/测试入口构建。不可认为无 sanitizer 的普通 C++ 等于 Bind 的检查溢出语义。实际合成例 fee(+3→+8)：原结果12，新 Bind和生成 C++/UBSan 均17，反向再导入字节相同。超范围拒绝，比伪造完整互转更可靠。

## 6. 另有独立模块 AOT 研究，默认编译不会切换

9包63函数加入实际新函数后，原密集编号整体变动；旧全部64区域重编，新实验只3区域重编、61复用；旧8包机器对象字节相同。回到精确已查 IR 时全63区域复用并省实际 link，实测全时28–36%缩短；新结构改动的总构建时间不稳定更快，冷路径反而更慢。原全量语义检查、独立IR、工具链/链接/最终机器码核验和大小限额都保持。不是已实现所有大型软件通用模块检查。
