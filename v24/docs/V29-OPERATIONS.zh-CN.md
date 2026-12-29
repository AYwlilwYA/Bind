# V29 实际开发：新建、编译、局部索引、跨包改函数、C++导入

[从零开始](START-HERE.zh-CN.md) · [稳定节点练习](NODE-WORKSPACE.zh-CN.md) · [V29 新手入口](START-HERE-V29.md)

这里假设已安装完整 V29 Linux x86-64 / WSL kit。GitHub 的源码预览没有附所有精确编译件；可独立编译的源码预览方式见上层 README。不要为了启动而使用错误核心摘要。

## 1. 普通人先写一份程序

~~~sh
B=./bind-public-cli-release-v29-next/bind
$B new-project --template hello --directory ./my-hello
$B run --source ./my-hello/main.bind.json
~~~

核心返回 hello bind。想图形编辑，先查看明确的练习规则，再新建独立的 add 练习项目：

~~~sh
$B new-project --template add --describe --edit-profile node-edit-v1
$B new-project --template add --directory ./my-add --demo-policy add-three-cases-v1 --edit-profile node-edit-v1
python3 bind-public-cli-release-v29-next/studio.py --workspace ./my-add/workspace.json --allow-run --allow-commit
~~~

打开终端显示的本机网址。这仍是同一个程序对象；不会另外写一个程序去追随图形。已有 V28 练习项目不会被自动迁移。

## 2. 想编译纯值程序，不手算核心哈希

普通 command 不变。需要新版本的明确纯值能力，就选择下面之一：

| 名称 | 用途 |
|---|---|
| pure-advanced-v30 | 静态记录字段、词法 break/continue 与精确对应的纯值 native |
| pure-persistent-v31 | 包含上述统一规则，内部不可变 Map 支持真实树共享 |

~~~sh
$B check --source bind-v30-unified-core/fixtures/cross-filter.json --language-profile pure-advanced-v30
$B compile --source bind-v30-unified-core/fixtures/cross-filter.json --language-profile pure-advanced-v30 --output ./inventory.elf
./inventory.elf --args '{"rows":[{"sku":"A","stock":1,"debug":"d"},{"sku":"B","stock":9,"debug":"e"}],"minimum":2,"limit":1}'
~~~

真实机器码程序返回 count=1、first=B、qty=9、scanned=2、natural=false；89 逻辑步。

持久 Map 的原程序语义没有改变，旧值不变：
~~~sh
$B run --source bind-v29-runtime-source/fixtures/update-batch.json --language-profile pure-persistent-v31 --args '{"stock":{"k0":9,"k1":1},"key":"k0","rounds":3,"insert_key":"new"}'
~~~
返回 old_value=9、new_value=12、original_unchanged=true。Map 不是原地覆盖旧值，旧 alias 仍保持原结果。

命名 profile 仅普通 schema1、无声明业务 guard、实际无宿主/atomic/暂停的同步纯值，配套文件和系统工具链必须精确。不能覆盖工作区原 engine pin，不可同时传显式 core/hash，不能冒充外部宿主、异步、Float 或任意 ABI。核心缺失 E_ENGINE，而不是静默降级。List/Record 仍旧物理布局。

## 3. AI 只读取必要图关系

~~~sh
I=./bind-public-cli-release-v29-next/graph_index.py
python3 "$I" build --source bind-v29-docs/examples/add.bind.json --cache-dir ./my-private-index > ./index-build.json
python3 -c 'import json;print(json.dumps(json.load(open("index-build.json"))["program"]))' > ./index-pin.json
python3 "$I" query --cache-dir ./my-private-index --pin ./index-pin.json --request '{"relation":"context","select":"add","max_bytes":4096,"limit":10}'
~~~

初次必须读取并核对程序，后续查询同一精确版本时可读取局部认证缓存；不会把旧缓存说成当前 head。工作区 build 需准确 ProgramPin，历史查询需明确历史授权。续页使用同一准确 pin、返回的 context SHA 和 offset；超预算要扩大范围或查原权威，不猜遗漏内容。

私有缓存目录和密钥不能上传、共享或写入 Git。数据毁坏 E_CACHE、pin 不存在 E_CACHE_MISS；正确做法是重新读取真实权威并明确重建。缓存不提供实际业务、运行轨迹、批准和当前 head 的完整证明；这些继续用 bind query/run/preview/commit。

## 4. 跨包同步修改函数（不是全文替换名称）

例子：stock@1::Move 增加 memo:i64，orders 内两处真实调用应各增加一个明确值。必须在新工作区显式选择 `bundle-node-signature-v1` 并声明实际拥有的包（如 stock@1、orders@1）。不允许悄悄改 workflow 或其他锁定依赖。

先在实际已固定的工作区查询：
~~~sh
$B query --workspace ./workspace.json --pin ./pin.json --request '{"relation":"signature-anchor","definition_id":"stock@1::Move","max_bytes":4096}'
~~~

把返回的准确 definition_sha256 用于新请求（不是猜哈希），明确新参数值：
~~~json
{"op":"add_port","definition_id":"stock@1::Move","expected_definition_sha":"从实际回执读取","port":"memo","type":"i64","default_literal":7}
~~~

用原 preview，查看实际迁移的调用 NodeID、旧端口顺序、新端口顺序、新参数值 NodeID。只有用户明确选了默认值7才可连接；不清楚就不发布。锁定调用方 E_READONLY，触及已批准的观察接口要求重新批准，不能借此自动修改旧规则。正确候选通过原真实业务 gate 和 CAS 后才提交。新参数可按其稳定 NodeID 编辑，不需复制整份函数。新端口追加到实际求值顺序，不保证与显示顺序相同。当前范围只显式新增端口/常量，新旧包授权/未知动态调用、参数删改及任意迁移仍有限。

另有 `bind extract-function preview/commit`：受限连续、纯标量根绑定可以提取成共享函数，原选中节点 ID 移到新定义。必须显式给出可证明的输入、唯一输出、连续 NodeID 和摘要；缺输入、多输出、未知副作用、任意跨分支拒绝。原 Gate/CAS 不变，不能用重构冒充新业务批准。

## 5. C++ 转为 Bind 普通对象

实际 GCC 语义检查支持闭合整数/布尔自由函数、受限重载与模板具体实例。以下用完整 kit 的合成例：

~~~sh
$B translate-language --from cpp --to bind --profile cpp-gcc14-closed --cpp-namespace billing --cpp-entry-symbol _ZN7billing5quoteEi --source bind-cpp-executable-v32/examples/billing.cpp --output ./new.bind.json
$B check --source ./new.bind.json
~~~

输出是新 JSON 对象、精确语义映射和独立 IR，不直接修改工作区。符号选定 quote 的真实 int 重载。不要猜参数叫 x、p0。读取真实 entry 的 PortID 和类型；例如此固定示例仅一个参数，输入 -10 用有符号 i32 的真实位模式：

~~~sh
python3 - <<'PY'
import json
x=json.load(open('new.bind.json'))
port,ty=next(iter(x['defs'][x['entry']]['params'].items()))
assert ty=={'bits':32,'kind':'int','signed':True}
json.dump({port:{'type':ty,'bits_hex':'fffffff6'}},open('args.json','w'))
PY
$B run --source ./new.bind.json --args-file ./args.json
~~~

实际返回 fffffff4（有符号32位的 -12），独立原始 GCC/UBSan 已验证同值。不符合实际 C++ defined domain 的输入不伪造正确值；不支持指针/任意类/副作用/递归/循环等会明确拒绝。当前没有完整 C++ 反译、ABI库调用或全 C++ 生态兼容结论。

## 6. 实际性能，不混成总体加速

V29 新 Map 内部 AVL 树路径复制，1万项300次更新，实际旧分配3,001,500次→5,234次、每次最多14新树节点；同一实际程序5440步，直接核心全进程中位316.47→35.11ms，含 Python 公共入口428.67→201.28ms。局部纯Map runtime 214.68→0.99ms不能说整个软件快两百倍。序列化、keys、部分边界检查等仍O(n)，逻辑资源限额不因物理共享而变小。

真实118定义、779引用的自有母编译器局部派生索引，读15条认证记录/15771逻辑B，读取源码0；直接源查询176.53ms→67.48ms，特定同等显式引用范围。完整源验真和整索引生成仍有成本，本例增量构建比全构建慢。不是成熟全项目证明/生产级性能承诺。
