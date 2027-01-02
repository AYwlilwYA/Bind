# 普通标准库：公历、节假日与账单到期日

计时不仅有 UTC 秒数、固定时区偏移和时长。像账单到期、月末结算、工作日、ISO 周这样的常用业务需要独立的公历计算。

本可选入口接通已有 Bind.Date@1，直接依赖既有 Bind.Time.UTC@1。两份原库字节和版本不改；已有17项公开源库名单、默认工具、过去的锁和已接受工程不变。新路径仅提供两个明确的公共源码坐标，不添加语言标准、Core、profile 或宿主权限。

Bind.Date@1 目前提供 parse / format / add_days / difference / weekday / iso_week / days_in_month / add_months / add_business_days。工作日为周一至周五减去调用者明确给出的假日；不访问网络、系统时钟或法定假日日历，不处理命名时区或 DST。

## 1. 查库（只需要完整公开 Git）

    export PYTHONDONTWRITEBYTECODE=1
    REPO="$(pwd -P)"
    TOOL="$REPO/v24/bind-date-local-library"
    python3 -I -S -B "$TOOL/date-libraries.py" --repo "$REPO" find Bind.Date

工具实际由原公开 Git 候选验证器核验固定 Git 源、原始及规范化 SHA。这里只返回可用源码元数据，没有准备或批准工程。

## 2. 准备普通 Bind 工程

从 [当前学习入口](../bind-current-learning/README.zh-CN.md) 准备实际本地 source-local 工具。已有当前521工具可继续使用，不重新编译、不改原工具。本次实际验证的是521，入口也识别已核验的522身份，但本日期例程未另外做522复验。用真实学习目录准备新的 context 和工具身份回执：

    LEARN="$HOME/BindCurrent"
    CTX="$HOME/BindDate-context.json"
    INFO="$HOME/BindDate-tools.json"
    (set -C; "$REPO/bindlang" context --repo "$REPO" --learning "$LEARN" > "$CTX")
    "$REPO/bindlang" --context "$CTX" tool-info > "$INFO"
    BIND="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["bind_executable"])' "$INFO")"
    ATT="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["attestation"])' "$INFO")"
    ATT_SHA="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["attestation_sha256"])' "$INFO")"

CTX、INFO 和下面 DEMO 都选事先不存在的新路径，避免覆盖已有文件。实际 BIND 是原工具绝对路径，避免 Bash 的 bind 内建命令冲突。

    DEMO="$HOME/BindDateDemo-New"
    python3 -I -S -B "$TOOL/date-libraries.py" --repo "$REPO" prepare \
      --bind "$BIND" --attestation "$ATT" --attestation-sha256 "$ATT_SHA" \
      --text-source "$TOOL/deadline.bind" --rules-text "$TOOL/rules.bind" \
      --output "$DEMO" --package App.Invoice --entry invoice

这里的程序计算：

- 从账单发出日期向后推指定的营业日，跳过周末和明确的假日。
- 得到到期日、经过的实际天数、ISO 周号/周所属年份/星期。
- 下期账单日按原月末 clamp 规则处理，例如 1 月 31 日加一个月得到闰年 2 月 29 日。
- 业务独立规则限制 0 至60营业日、最多16个假日，拒绝无效日期及重复假日。月末、闰年和工作日算法来自原库，不由外层脚本代算。

prepare 使用原 source-local planner 先实际发现依赖，再用精确完整锁重新实际检查。两次计划一致才给出独立规则回执；只选 Date@1 和 UTC@1，没有隐式加载其它候选。还没有接受工程或运行程序。

## 3. 阅读独立规则，明确接受自己的程序

打开 $DEMO/rules.bind，独立规则包含16个明示案例（世纪闰年、平年、跨年、ISO周、周末、假日、1969年、60工作日和错误）。make-rules.py 是事前独立 Python Gregorian 参考，只用于生成规则预期，不参与 Bind 执行。

只有确认这些确实是合成测试中自己要的业务行为时，才接受确切 review 文件：

    REVIEW_SHA="$(sha256sum "$DEMO/review.json" | cut -d' ' -f1)"
    "$BIND" project source-local start --review "$DEMO/review.json" \
      --review-sha256 "$REVIEW_SHA" --accept-reviewed-rules \
      --directory "$DEMO/accepted"

随后选择真实接受的这份 Pin：

    printf '%s\n' '{"issued":"2024-02-23","terms":3,"holidays":["2024-02-27"]}' > "$DEMO/args.json"
    "$BIND" project source-local run --locator "$DEMO/accepted/locator.json" \
      --local-pin "$DEMO/accepted/pin.json" --args-file "$DEMO/args.json"

实际结果可读为：截止日 2024-02-29（星期四），实际经过6天；ISO周 2024年第9周；下一个月的结算日 2024-03-23。

建立工程之后，已接受图/Pin 是主体，草案不是普通可覆盖源文件。继续在原图入口定位稳定节点、预览、独立 Gate 及小提交。

## 4. 实际边界

这是原有公历库进入真实普通公开源码流程的可选接入，不是新增编译器或运行时。实际 current521 原自动/显式计划12项一致，真实 Gate16 条全部通过（10 Ok、6 Error）；16次原保存Pin运行与16次独立 checked IR 实际运行结果、步数、checked IR SHA全部一致，effect_mask=0，原已接受图/规则/Pin/DB字节保持不变。两份原始库保持原样；规则验证不证明所有日历输入都已穷尽，也不代表生产账单或任何外部系统的实际授权。
