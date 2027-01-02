# 少写重复的返回类型：只用于新建 Bind 文本草案

在真实库存更新示例中，函数已经在返回签名明确写出一个闭合 Sum 类型；每个分支再将同一个长类型描述复制一次没有意义。这个**独立可选的 fresh-draft 工具**把直接 return 中的两参数 variant 补成原 Bind 已支持的三参数 variant。既有程序图、核心操作、checker、Gate、内部类型、正式或本机工具身份完全不变。

示意（仍然先明确声明返回类型）：

    def example(a: i64) -> Type({"sum":{"Ok":"i64","Error":"text"}}):
        return variant("Ok", a)

运行本工具后只会成为原工具已经支持的表达式：

    def example(a: i64) -> Type({"sum":{"Ok":"i64","Error":"text"}}):
        return variant({'sum': {'Ok': 'i64', 'Error': 'text'}}, "Ok", a)

不改变原源码里的其他字节、注释、空格或 CRLF，实现不会猜测类型。输出仍由实际原编译器及独立业务规则验证。本工具不读 Store/Pin，不修改已经接受的图，不做自动提交、批准或代码执行。

## 如何实际写新程序

第一次准备本机工具，按 [原零基础教程](../../LEARN.zh-CN.md)；想使用公开新版的受影响定义查询可按 [组合521源码教程](../bind-affected-v183-integration/README.zh-CN.md)。本工具独立，不必更换已经工作的原编译器。下面是本页公开 MapPatch@2 合成项目（已发布示例及精确库锁）的简洁草案。

设 REPO 为真实公开仓库绝对路径，LEARN 为实际成功学习环境（真实已建本机 Core），COMBINED 为已经验证的521组合源码投影。本次实际测试用公开 e74da82 组合后的精确工具。首次使用请先按原零基础教程准备 GCC/G++14.2、make、patch、zlib开发包和至少2GiB可用空间，再运行：

    git clone https://github.com/AYwlilwYA/Bind.git
    cd Bind
    REPO="$PWD"
    LEARN="$HOME/BindLearn180-Variant"
    python3 -I -S -B "$REPO/learn.py" --directory "$LEARN" setup --cc /usr/bin/gcc-14 --cxx /usr/bin/g++-14

随后按[组合521源码教程第1节](../bind-affected-v183-integration/README.zh-CN.md)从这个实际 LEARN/tool 原 V180 生成独立 V181、原 V183 及 COMBINED 目录；不修改旧项目。已有实际公开组合环境则直接使用其真实 LEARN、REPO、COMBINED 路径：

    BIND="$COMBINED/source/bind-public-cli-release-v169-next/bind"

    ADDON="$REPO/v24/bind-return-variant-authoring"
    EXAMPLE="$REPO/v24/bind-map-patch-plan-library-research/examples"
    LIBRARY_DIR="$REPO/v24/bind-map-patch-plan-library-research/library"
    DEMO="$HOME/BindCompactReturnDemo"
    mkdir "$DEMO"
    cp "$ADDON/examples/main.compact.bind" "$DEMO/main.compact.bind"
    cp "$EXAMPLE/rules.bind" "$EXAMPLE/lock.json" "$DEMO/"
    python3 -I -S -B "$ADDON/normalize-return-variant.py" --input "$DEMO/main.compact.bind" --output "$DEMO/main.bind"

输出显示原草案/展开草案的 SHA256、插入字节位置、每处所属函数、声明 Type 所在行/UTF8列、独立声明类型 SHA 及标签。原 compact 草案保留。目标文件必须不存在，若已存在则拒绝，请另选新路径，不覆盖旧草案。不把展开草案直接当成已接受程序。

取得实际 attestation：

    python3 -I -S -B "$REPO/learn.py" --directory "$LEARN" tool-info > "$DEMO/tool-info.json"
    ATT="$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["attestation"])' "$DEMO/tool-info.json")"
    ATT_SHA="$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["attestation_sha256"])' "$DEMO/tool-info.json")"

在不同真实本机公开源码工具上，把 BIND 设置为实际已验证路径，不用 Bash 的 bind 内置命令。这里使用原有的 source-local plan and start，并非新的命令/profile：

    "$BIND" project source-local plan --text-source "$DEMO/main.bind" --rules-text "$DEMO/rules.bind" --library-dir "$LIBRARY_DIR" --library-lock "$DEMO/lock.json" --attestation "$ATT" --attestation-sha256 "$ATT_SHA" --review "$DEMO/review.json" --directory "$DEMO/project"

阅读实际独立规则和精确 review，只有真实明确同意这组**合成练习**规则后，才运行：

    R="$(sha256sum "$DEMO/review.json" | cut -d' ' -f1)"
    "$BIND" project source-local start --review "$DEMO/review.json" --review-sha256 "$R" --accept-reviewed-rules --directory "$DEMO/project"

现在原实际工具生成自己的 locator 和接受 Pin。以后编辑它，请使用原图查询、稳定 NodeID/DefID、原 preview/Gate/CAS；不要归一化已接受图的导出文本来代替事务编辑，不要覆盖原规则或数据库。

## 支持及拒绝范围

- 只支持同一普通顶层函数明确写了 Type(closed Sum descriptor) 后，直接 return variant("已声明标签", payload)；可以位于原普通 if/while/match 的直接 return 内。
- 类型必须是现有闭合普通 scalars i64/bool/text/unit 和其真正闭合的 list/map/record/sum 组合。未知/Any/open泛型、动态标签、Returns/Param 等间接类型来源在这个首版外围拒绝；不猜类型。
- 原三参数 variant 不变。其他两个参数 variant（局部赋值、嵌套调用、条件表达式内部等）拒绝。星号、额外关键字、不可安全定位的括号、同形Unicode helper 名、重复类型键和未知标签拒绝。只使用安全 AST/token 解析，不运行 Python。
- 保留真实返回声明、原有所有注释和字符，只在直接 variant 的实际打开括号后插入带明确类型的一个参数；独立重新解析并确认没有其它 AST 变化，删除入参插入即可逐字节恢复原草案。单描述符及累积扩展有明确资源上限。任何不确定复现原字节的情况拒绝。
- payload 实际类型、效果、完整规则、流程目标仍由原 checker/IR/Gate 验证。这个工具不声称 payload 合法、全输入正确或独立规则满足。

本例的记录和 Map 仍使用既有 put、持久集合及 MapPatch@2 等通用能力，不增加新的 record_with/list_set 核心原语。不变的源代码投影会继续输出明确三参数 variant；这里只提升新建草案表达体验，不改变现有 graph editor 或接受图的身份机制。

## 纯文本变换可独立复核

已经取得完整公开仓库时，不需要编译器也可以验证本工具从简洁新草案恢复原公开例子的全部字节，及若干明确拒绝：

    python3 -I -S -B "$ADDON/verify-normalizer.py" --checkout "$REPO"

这一步仅检查纯作者输入变换；实际业务正确仍依赖上面的原工具 checker 和独立 Gate。

## 实际已验证

独立纯解析与拒绝检查共21项，包括公开 MapPatch@2 四个直接 return、原未修改 parser、明确闭合Sum、未知标签、动态/嵌套/非Sum、同形 helper、重复字段、无法安全定位的括号、CRLF/中文/多行原注释，实际同输入路径和已有输出拒绝。该公开样例的四个838字节类型描述不再需要在草案中重复：原公开5371字节，简洁草案2011字节，展开后与原公开main.bind逐字节一致。经完全未改变的原 parser 得到完全相同 canonical app、参数和签名；这里只是文本字节差，不等于测过AI token、执行速度或编译速度。

使用真正已公开的521组合工具（原 CLI 0b8232e0…）和实际已验证本地 Core，在一个全新的合成项目上，展开文件走原 source-local plan/start，全部5条原独立 Gate 实际得到预期；原 checker 回执 independent_transport_verified=true。原编译器、库锁、输入草案及旧 authoring/multifile/own-graph 组件身份前后相同。没有修改任何旧接受图、老引擎 Pin 或正式安装，不声称任意新语法、自动语义正确性或已集成默认语言。
