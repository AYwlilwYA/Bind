# 普通实用库：路径、固定时间和时长（可选公开候选）

本页只扩展 [当前公开库入口](README.zh-CN.md) 的明确候选名单。原七个坐标、原 catalog.json、旧六候选 V180 入口、原 CSV 五库锁、原 Literal 两库锁和现有工程保持原样。新的 catalog-foundations.json 有11个坐标：原七行完全不变，增加四个**真实 V186 安装中已有、且公开源码字节完全一致的原库**，不重新实现库。

| 既有坐标 | 常用接口 | 直接源码依赖 |
|---|---|---|
| Bind.Path.Portable@1 | normalize、join_beneath、plan_files | 无 |
| Bind.Time.Duration@1 | parse | 无 |
| Bind.Time.Offset@1 | parse、format、add_duration、compare、difference | Bind.Time.UTC@1 |
| Bind.Time.UTC@1 | parse_utc、format_utc、to_unix_seconds、from_unix_seconds | 无 |

真实 V186 原 installed catalogue 的四次 inspect 成功，作用域 pure，无 provider/import；原已安装字节、规范化 SHA、公开 Git 243b4ef… 固定 blob 均匹配。当前521公开本机工具仍是原 source-local planner；没有改变正式 V186、原 Core 或语言标准。这是普通公开库连接入口的可选增量，不是四个新库、authority 或新 profile。

## 1. 查库

按 [当前学习入口](../bind-current-learning/README.zh-CN.md) 准备真实521文件本机源码工具（保持原构建与 attestation 要求），在完整 Git 仓库根目录：

```bash
REPO="$PWD"
TOOL="$REPO/v24/bind-public-library-current-stage-research/public-libraries-current.py"
CATALOG="$REPO/v24/bind-public-library-current-stage-research/catalog-foundations.json"
CATALOG_SHA=aac977f9e97a03f6c81a41d1eb4c035c6332af6a1ca3be3dbde18ec983edb831
python3 -I -S -B "$TOOL" --repo "$REPO" --manifest "$CATALOG" \
  --manifest-sha256 "$CATALOG_SHA" find 'Bind.Time.Duration@1'
```

也可查询其它坐标或 join_beneath、format_utc 等出口名称。返回的只是固定公开源坐标、出处、SHA 及原出口，不表示已授予权限、执行或生产批准。新名单不会默认启用可选坐标；旧两份固定名单仍可照原有效教程使用。

## 2. 真实普通小工程：交付清单预检

交付请求提供相对输出文件名、用户明确给出的固定偏移日期时间 created_at、保留时长 ttl。程序用已有 Path.Portable 把合法相对文件路径拼接到逻辑根 delivery，再用 Duration 解析时长、Offset 解析时间、计算截止时刻并格式化成 UTC（Offset 原图自动依赖 UTC）。

本例自己的独立业务规则是 TTL 在1秒到72小时之间，包含上限而不允许再多1纳秒；拒绝目录标记、路径无效、非法时间和超界截止时间。成功结果包含词法路径、UTC 截止时间、精确 Unix 秒、纳秒。这是纯值清单预检：不读写或删除实际文件、不访问时钟、磁盘、网络或符号链接，逻辑根检查不证明真实文件系统安全。Duration 仅为原固定日/时/分/秒子集，不接受年、月、周或完整 ISO8601；Offset 处理明确固定偏移，不做命名时区/DST。路径遵循原 Portable 合同，不等于操作系统权限。

取得已经实际核验的当前工具路径：

```bash
LEARN="$HOME/BindCurrent-New"
INFO="$(python3 -I -S -B "$REPO/v24/bind-current-learning/learn-current.py" --directory "$LEARN" tool-info)"
field() {
  printf '%s' "$INFO" | python3 -I -S -B -c 'import json,sys; d=json.load(sys.stdin); assert d["ok"] and not d["official_install"] and not d["authority_granted"]; print(d[sys.argv[1]])' "$1"
}
BIND="$(field bind_executable)"
ATT="$(field attestation)"
ASHA="$(field attestation_sha256)"
DEMO="$REPO/v24/bind-public-library-current-stage-research/examples-foundations"
OUT="$HOME/BindDeliveryPrepared" # 不存在的新外部目录
python3 -I -S -B "$TOOL" --repo "$REPO" --manifest "$CATALOG" \
  --manifest-sha256 "$CATALOG_SHA" prepare \
  --bind "$BIND" --attestation "$ATT" --attestation-sha256 "$ASHA" \
  --module-manifest "$DEMO/modules.bind" --rules-text "$DEMO/rules.bind" \
  --require-coordinate 'Bind.Path.Portable@1' \
  --require-coordinate 'Bind.Time.Duration@1' \
  --require-coordinate 'Bind.Time.Offset@1' \
  --require-coordinate 'Bind.Time.UTC@1' \
  --output "$OUT"
```

UTC 是 Offset 的真实传递依赖，这里也必须明确选为可用候选；缺少它时原依赖规划会拒绝，不会自动去其它目录下载或猜版本。成功表示原 Bind 自动锁发现与显式锁复验匹配。最终 libraries/ 只含这四个原库；旧候选和 Literal 未被程序使用，不进入最终锁。prepare 不执行 Store 创建、业务规则批准及运行。

## 3. 审查、接受、运行

打开最终 review.json 和 rules.bind，独立理解23条合成交付预检规则。只有你明确接受这份合成规则时：

```bash
REVIEW_SHA="$(python3 -I -S -B -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["ok"] and not d["approval_granted"] and not d["business_accepted"] and not d["workspace_created"]; print(d["review_sha256"])' "$OUT/prepared.json")"
test "$REVIEW_SHA" = "$(sha256sum "$OUT/review.json" | cut -d' ' -f1)"
"$BIND" project source-local start --module-review --review "$OUT/review.json" \
  --review-sha256 "$REVIEW_SHA" --accept-reviewed-rules --directory "$OUT/accepted"
printf '%s\n' '{"child":"reports/day.csv","created_at":"2027-01-02T10:00:00+08:00","ttl":"PT2H"}' > "$OUT/args.json"
"$BIND" project source-local run --locator "$OUT/accepted/locator.json" \
  --local-pin "$OUT/accepted/pin.json" --args-file "$OUT/args.json"
```

结果 path 为 delivery/reports/day.csv，deadline_utc 为 2027-01-02T04:00:00Z，精确截止秒和纳秒也一起返回。不是启动定时任务，不表示授权删除过期文件。已接受程序主体仍是图和 Pin，不是普通源码文本文件。

独立规则的成功日期时间通过 Python 标准 datetime 与整数纳秒参考计算，固定拒绝类别在真实执行前写入。examples-foundations/make-rules.py 可重复生成相同规则字节。实际覆盖：跨闰日、跨年、固定偏移、负 epoch、纳秒进位和分数秒、时长下上边界、拒绝超界1纳秒、路径 escape/rooted/drive/保留名/目录、错误日期时间和截止溢出。

## 4. 兼容及实际验证范围

- 真实当前521源码工具双 plan 13字段一致，23条原 Gate 全通过（10 Ok、13 Error）；原核心 flow 获得 checked/translate/独立check-ir，23次保存 Pin 与23次独立 IR 执行同值、同tick、原项目字节不变。
- 使用扩展11名单但仍选择旧 CSV：原五库原始字节、锁与此前实际已验证旧入口完全相同，不隐式加入五个可选坐标；原七名单再次准备 Literal：旧 Index+Literal 两库原始字节、锁不变。
- 未明确提供 UTC 的原 Offset 计划实际 E_LIBRARY_LOCK；篡改一个原 Time.Duration 库常量并沿用原锁也 E_LIBRARY_LOCK。失败不创建最终 review/Store。
- 未做生产文件 IO、授权、真实删除、全域 ISO/路径规则数学证明、跨平台支持或原生编译证明。四个库本身没有改变；本次只是增加普通公开库查找连接入口和一个真实组合应用。
