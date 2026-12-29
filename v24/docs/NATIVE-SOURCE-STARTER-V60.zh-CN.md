# Bind 0.1：从源构建后，真正编译第一个原生程序

有限原生入门选项，实测 Debian Linux x86-64。WSL 须同等工具链，尚未独立验证。本示例仍使用原冻结语言、准确原核心与原编译器；不会把未验过的程序当作已批准，也没有加入新语义。构建得到真正静态 AMD64 ELF，不需要附带解释器运行该 ELF。

## 安装
在仓库根目录另建安装目录：

~~~sh
python3 v24/install-pure-starter-v60.py "$HOME/bind-native-starter" --native-scalars
B="$HOME/bind-native-starter/bind-public-cli-release-v24-next/bind"
mkdir "$HOME/my-native-add"
cd "$HOME/my-native-add"
cp "$HOME/bind-native-starter/examples/native-add/"* .
~~~

安装器先构建准确原核心并独立测试三个纯值练习，再运行原原生编译门禁六例，只在实际全部通过时安装。已有普通纯值入门版无需改动、不覆盖。

## 看懂程序和接受演示规则
示例是两个 32 位无符号整数 x/y，明确转换到 64 位有符号整数相加，所以最大和为 8589934590。六条独立演示规则（仅这个例子，不是正式业务批准）：

0+0=0；2+3=5；4294967295+0=4294967295；两个 4294967295 相加=8589934590；2147483648+1=2147483649；7+11=18。

如果接受这些有限规则，执行：

~~~sh
"$B" init --standard bind-0.1 --source main.bind.json --workspace workspace.json --database program.sqlite --policy demo-policy.json --approved-spec-sha256 "$(cat demo-policy.sha256)" > accepted.json
python3 -c 'import json; x=json.load(open("accepted.json")); assert x["ok"]; print(json.dumps(x["program"]))' > pin.json
"$B" compile-large-workspace --workspace workspace.json --pin pin.json --output add.elf --manifest add.manifest.json
./add.elf 2 3
./add.elf 4294967295 4294967295
~~~

真正系统执行的输出分别是 5 和 8589934590。这里参数是十进制纯标量，原固定入口 ABI；超出 u32、少参数、非法字符或多参数会拒绝。这份原生编译会重跑原独立业务规则、实际 checked IR 和所有原生案例，不缓存批准，不自动授予外部能力。

## 使用范围
只提供原已支持的混合宽度、固定入口纯标量原生后端（checked IR schema4，原 ABI bind-x86_64-checked-carrier-v2）；不是全部纯原语、普通纯 i64 schema1、图形练习的通用原生编译，也非完整历史/native SDK。缺失的原完整 kit 和历史精确独立 verifier 不替换，不移除检查。原始标准工作区仍可用 Studio 解释运行；纯 i64、文本、复杂结构、宿主 IO、并发及其他原生范围使用原另行验证的完整 kit。

V60 能力卡现已区分完整链接 kit 与此原有限直接标量路径。可在原接受项目调用：

~~~sh
"$B" project standard --workspace workspace.json --pin pin.json --capabilities-only
~~~

其中 direct_scalar_native 需要明确请求并通过原全部 Gate 和实际原生编译；完整 kit 缺失仍是独立状态。还可使用安装后的 examples/native-parcel-fee，按安装目录 NATIVE-PARCEL-FEE.zh-CN.md 学习两个函数、分支和有界循环的实际17条原独立案例。源码构建前可先参考 [工具链预检](SOURCE-TOOLCHAIN.zh-CN.md)。
