# 从源码入门安装：普通 C++20 多文件和限定函数模板往返

实测 Debian Linux x86-64，WSL 尚未独立验证。此选项复用 Bind 0.1 原有两个 C++20 多文件转换器，官方 libclang19 提供语义 AST；不创建另一种语言，不安装第三方归档，不赋予宿主或业务权限。

## 1. 准备官方依赖

除原源码入门所需的 GCC/G++14 工具链外，需要官方 Debian [libclang1-19 amd64](https://packages.debian.org/trixie/amd64/libclang1-19)。可在自己的开发机明确同意后安装：

~~~sh
sudo apt install libclang1-19
sha256sum /usr/lib/x86_64-linux-gnu/libclang-19.so.19
~~~

实际原转换器要求上述精确路径及 SHA-256：

    a376ffcb5b1714685f7deec6ba344cf5e1eadde83c7ccb74bd557d75f9096b6d

官方软件包版本名不保证字节相同。若缺路径、哈希不同或 GCC14 系统头缺失，安装会拒绝；不要随意换库、改哈希或伪装成旧 pin。真实环境中官方库路径和字节都相同；不把官方库复制到仓库或安装目录。

## 2. 安装原 C++ 适配器及两例

在源码仓库根目录，选择新目录：

~~~sh
python3 v24/install-pure-starter-v76.py "$HOME/bind-cpp-starter" --cpp-projects
B="$HOME/bind-cpp-starter/bind-public-cli-release-v24-next/bind"
mkdir "$HOME/my-cpp"
cd "$HOME/my-cpp"
cp -R "$HOME/bind-cpp-starter/examples/cpp-pod/"* .
~~~

此选项显式添加两个已公开原转换模块，实际用官方语义 AST 分别处理两份 C++20 翻译单元和共享头；原/反投影的 C++ 经原 GCC/UBSan 真编译及执行，另外用 Bind 原独立业务 Gate 和解释程序执行。安装试验是固定新手例，不是用户正式业务批准。默认入门安装仍只有普通纯值解释/图形；如需可选混合标量原生练习另加 --native-scalars（它不是这两个 C++ 例子的完整 native kit）。

## 3. 从 C++ 源码转换到 Bind

例子按件数和单价计算总额，真实 C++ 头中 Price 和 Quantity 同布局但业务角色不同。源文件在 source/，其 project.json 锁定三份实际源码；driver.cpp 仅独立验证，不属于转换源集合。

~~~sh
"$B" translate-language --standard bind-0.1 --from cpp --to bind --source source/project.json --profile cpp-libclang19-pod-project-v1 --source-dialect c++20 --source-abi lp64 --cpp-namespace parcel --cpp-entry-symbol _ZN6parcel8checkoutEll --target-package ParcelCpp --target-version 1 --output base.bind.json > import.json
~~~

base.bind.json 是实际标准程序图。base.bind.json.origin.json 是原 C++ 投影证据（不是第二份可写程序权威）。转换成功不是业务批准。若仅看转换，可跳到步骤5。

## 4. 明确接受固定练习规则、执行 Bind

本例的八条独立演示规则只适用于这个本地例子；demo-policy.json 列出具体 p0 单价、p1 件数和预期（如2与3返回6、100与5返回500）。接受规则后执行：

~~~sh
"$B" init --standard bind-0.1 --source base.bind.json --workspace workspace.json --database program.sqlite --policy demo-policy.json --approved-spec-sha256 "$(cat demo-policy.sha256)" > accepted.json
python3 -c 'import json; x=json.load(open("accepted.json")); assert x["ok"]; print(json.dumps(x["program"]))' > pin.json
"$B" run --standard bind-0.1 --workspace workspace.json --pin pin.json --args '{"p0":100,"p1":5}'
~~~

输出 core.value 应为500。唯一可写工程权威是 program.sqlite，不把来源图与投影当作双份可写源。

## 5. 从 Bind 反投影为 C++

~~~sh
MAP=$(python3 -c 'import json; print(json.load(open("import.json"))["identity_map_sha256"])')
"$B" translate-language --standard bind-0.1 --from bind --to cpp --source base.bind.json --profile cpp-libclang19-pod-project-v1 --source-dialect c++20 --source-abi lp64 --standard-base-source base.bind.json --identity-map base.bind.json.origin.json --expect-map-sha256 "$MAP" --output projected > reverse.json
g++-14 -std=c++20 -O1 -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all -Iprojected driver.cpp projected/checkout.cpp projected/model.cpp -o check-cpp
printf '100 5\n2 3\n' | ./check-cpp
~~~

实际输出500、6。反投影再次使用官方 AST 导入，真实原语义图与稳定身份相等才形成输出。不会自动提交或重新批准。

## 6. 另一个模板例

新目录复制安装版 examples/cpp-template/ 下三个项目成员、司机验证文件和练习规则。流程相同，但把 --profile 换为 cpp-libclang19-template-project-v1，--cpp-entry-symbol 换为 _ZN6parcel5quoteElb，--target-package 换为 ParcelTemplate。实际 long 和 bool 两个具体模板调用共享单个原 DefID。输入 p0=100,p1=true 返回90，p1=false 返回100；原/反投影 C++、独立原门禁、Bind VM 均有8案例。模板函数只支持已限定的显式单按值类型参数、long/bool 两种具体类型及可观察的布尔选择，不代表任意模板。

V62 新增并由 V76 保留的精确 V79 兼容适配保留原 C++ 源头部的实际 prototype 顺序，修复 V61 旧两路径合法交换声明次序时的反译 E_ROUNDTRIP。仍需实际独立语义重导，不跳过校验。其他未支持指针、宏、任意 STL、物理聚合 ABI、UB、复杂泛型等不冒称支持。

V61 已新增更广的受控角色模板路径，另有独立精确实证；本入门选项只验证两个普通例子，不安装或宣称通过新复杂角色路径。历史 V61 需原提交和原工具链，不自动替换旧项目。

V76 的同一选项另安装并验证 `bind-cpp-pod-project-v95/tests/fixture` 普通固定 const 标量数组 range-for（128定义域内独立例）。实际 libclang19 AST正/逆投影，原/逆程序分别 GCC14/UBSan 运行并逐项相等；不为这组新例自动创建接受工作区，不宣称已编成Bind原生，也不把C++未定义域转换为保证。旧两个八例和老POD原identity规则保持。合成policy正文需要你的独立批准。

V76 同一 --cpp-projects 还验证原合成固定不可变POD标量数组成员range-for，独立原/逆GCC14 UBSan68定义域内例。翻译采用精确原 role-control 新项目预检，旧默认相同源 E_SCOPE，不修改历史项目。源码入门只承诺源投影和独立原语言运行，不宣称其Bind现成原生编译。非任意POD ABI、引用/突变、一般迭代器或C++ UB兼容。
