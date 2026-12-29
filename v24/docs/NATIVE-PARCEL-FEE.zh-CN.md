# 原生实用练习：快递包裹计费

这是从公开源码构建的混合标量原生练习，不是正式物流报价。语言仍是冻结 Bind 0.1，无宿主权限。程序有两个共享定义、普通分支和有界循环。实测 Debian Linux x86-64。WSL 尚未独立验证。

规则：
- quantity 是真实 32 位无符号件数，base 是每件基础费用（分），member 是会员布尔值。
- 前三件按基础价收费，后续每件少30分，最低0分。
- 会员总价减去总价整数除以10得到的优惠。
- 件数超过1000，或基础价小于0、超过1000000分，返回 -1，拒绝报价。
- 最大可接受边界是千件、每件1000000分，结果不溢出 i64。

先按原生入门教程安装包含原混合标量后端的源码入门版。复制这三个例子文件到一个新的练习目录。只有你明确接受例子中的17条独立练习规则后，执行：

~~~sh
B="$HOME/bind-native-starter/bind-public-cli-release-v24-next/bind"
"$B" init --standard bind-0.1 --source main.bind.json --workspace workspace.json --database program.sqlite --policy demo-policy.json --approved-spec-sha256 "$(cat demo-policy.sha256)" > accepted.json
python3 -c 'import json; x=json.load(open("accepted.json")); assert x["ok"]; print(json.dumps(x["program"]))' > pin.json
"$B" compile-large-workspace --workspace workspace.json --pin pin.json --output parcel.elf --manifest parcel.manifest.json
./parcel.elf 100 true 6
./parcel.elf 100 false 6
./parcel.elf 1000000 true 1000
~~~

真实输出 459、510、899973081 分。原机器入口顺序由编译清单决定；本例是 base, member, quantity，与参数在图形界面的显示顺序无关。ELF 无需解释器即可执行。程序范围检查与 ABI 输入检查不同：业务无效报价返回 -1；不是数字、非法布尔、负无符号数、超范围或参数数目错误则按原 ABI 拒绝，进程返回错误。

17项独立原业务案例覆盖0件、前三件、跨3件边界、费用下限、会员优惠、最大1000件、无符号高值与非法报价。实际源 VM、独立 checked IR、真实原生 Gate 全通过；把后续优惠30分改成31分会被原独立规则拒绝，不能形成已接受版本。这里只说明此固定入口混合标量 schema4 作品和原有编译器支持范围，不是所有代码的归纳证明，原完整 Native SDK 不随入门版提供。
