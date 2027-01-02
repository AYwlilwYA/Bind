# 两家独立库如何安全共用：明确版本和源码接收

真正的项目经常依赖 A 库和 B 库，而它们又各自依赖其他库。例如本例中：

- `Example.VendorA@1` 依赖 `Example.Tariff@1`（每单固定加 3）。
- `Example.VendorB@1` 依赖 `Example.Tariff@2`（每单固定加 5）。
- 两个 Tariff 版本都使用同一个 `Example.UnitPrice@1::subtotal`（单价 × 数量）。

Bind 根据 **确切包名、版本、定义身份** 调用；不会把两个 Tariff 版本误认为同一个函数。共享的 UnitPrice@1 若内容散列一致，就复用。如果另一个库带来的 UnitPrice@1 是不同源码，即使名字和版本一样也拒绝整个这次安装，不偷偷覆盖。

本教程是有限的源码实验，不是中央在线包仓库，也不代表正式安装目录已更新。所有示例库和数值都为本项目独立编写的合成测试，未使用第三方代码或真实业务/凭据。归档只含数据、原包、确切锁和静态检查记录，不包含第三方安装脚本或隐含宿主权力。授权/签名/发布者可信身份不是 SHA-256 自身能证明的。

## 1. 确切依赖锁、打包

以下 `BIND` 是已安装且相容的 CLI 的绝对路径，避开 Bash 同名内建命令。在示例副本和明确新目录中执行，不修改全局目录。

```sh
BIND=/absolute/path/to/toolkit/bind-public-cli-release-v169-next/bind
mkdir -p out
"$BIND" package-lock --package library/Example.VendorA@1.json \
  --package-entry quote --library-dir library --output out/a.lock.json
"$BIND" package-pack --package library/Example.VendorA@1.json \
  --package-entry quote --library-dir library --library-lock out/a.lock.json \
  --license-file a.licenses.json --output out/a.package.json
"$BIND" package-lock --package library/Example.VendorB@1.json \
  --package-entry quote --library-dir library --output out/b.lock.json
"$BIND" package-pack --package library/Example.VendorB@1.json \
  --package-entry quote --library-dir library --library-lock out/b.lock.json \
  --license-file b.licenses.json --output out/b.package.json
```

实际 `package-lock` 从每个固定语义调用追踪间接依赖，并对所选入口做原编译器静态检查；如果缺少 UnitPrice，它会报告类似：

```
E_LIBRARY_LOCK: cannot resolve Example.DualQuote@1 -> Example.VendorA@1
 -> Example.Tariff@1 -> Example.UnitPrice@1 at [exact graph path...]
```

许可文件里的 NOASSERTION 只是声明没有判断许可权利，不能当作授权。真实第三方源包必须在其许可允许的范围内分发。

发布者应通过独立可信的方式向收件人提供需要校验的归档 SHA-256，而不是让收件人仅凭自己下载到的文件自证可信。将实际可信摘要记作 `A_SHA` 和 `B_SHA`。

## 2. 已有正式工具的发现与安装

```sh
"$BIND" project library find Example.Tariff \
  --archive out/a.package.json --archive-sha256 "$A_SHA" \
  --archive out/b.package.json --archive-sha256 "$B_SHA"
"$BIND" project library inspect Example.Tariff@2 --export quote \
  --archive out/a.package.json --archive-sha256 "$A_SHA" \
  --archive out/b.package.json --archive-sha256 "$B_SHA"
"$BIND" package-install --archive out/a.package.json --archive-sha256 "$A_SHA" --directory received
"$BIND" package-install --archive out/b.package.json --archive-sha256 "$B_SHA" --directory received
"$BIND" package-lock --package dual.json --package-entry main \
  --library-dir received --output out/both.lock.json
```

两个版本可以发现并保留：最后 `both.lock.json` 含 5 个确切坐标。旧安装只在完全相同坐标+源码散列时复用文件。归档中同坐标不同内容的会拒绝，不自动迁移、不偷偷选择最新版。“find”是确切声明与原选定入口静态检查，不是所有调用都运行或业务授权。

实际试验里，正式归档由正式工具的普通 package 默认 Core 生成；已独立进行本机源码构建的 Core 与其**不是同一二进制**。旧的 `package-install --core ... --core-sha256 ...` 会拒绝，因为旧归档内精确 checked_build 不等于重新检查结果。这是正确的旧保护，**不能关闭**。

## 3. 新增实验性本机源码接收（必须使用包含新命令的源码预览 CLI）

经审查的实验性新增命令 `package-source-receive` 不调用或替换原“安装”接口。指定可信源归档摘要，以及自己通过原本机构建流程获得、核对过的 attestation.json 原始 SHA。它验证完整数据包和语义依赖闭包，使用本机实际 Core 重新进行原静态检查，要求所选入口纯、无暂停、无原子执行要求。再生成**新的**本机归档和单独来源记录。旧归档、其旧 checked_build 和原发布源码保持不变。

```sh
LOCAL=/absolute/path/to/source-preview/bind-public-cli-release-v169-next/bind
AT=/absolute/path/to/local-core/attestation.json
AT_SHA=EXACT_TRUSTED_ATTESTATION_RAW_SHA256
"$LOCAL" package-source-receive --archive out/a.package.json --archive-sha256 "$A_SHA" \
  --attestation "$AT" --attestation-sha256 "$AT_SHA" \
  --output out/local-a.package.json --receipt out/local-a.origin.json
"$LOCAL" package-source-receive --archive out/b.package.json --archive-sha256 "$B_SHA" \
  --attestation "$AT" --attestation-sha256 "$AT_SHA" \
  --output out/local-b.package.json --receipt out/local-b.origin.json
```

检查两个返回的 `new_local_archive_sha256`，并核查 receipt 中 `origin_archive_sha256`、`exact_members`、`exact_application`、`exact_lock` 与预期一致。本机 checked_build 是新实际检查的记录；来源 checked_build 标为 `declared_not_replayed`，不假装重放原发布者 Core，不验证发布者签名或正式等价，也不自动安装。两个新文件遵循原 CLI 的无覆盖发布，失败时尽力回滚自己的新文件，但不承诺断电时双文件事务原子性。

随后仍调用原包安装接口，显式给本机 Core 的实际字节路径及准确摘要（来自你审查过的原本机 attestation。这里的 NEW_A_SHA 和 NEW_B_SHA 是上一步返回的新归档摘要）：

```sh
CORE=/absolute/path/to/local-core/bind-core
CORE_SHA=EXACT_LOCAL_CORE_SHA256
"$LOCAL" package-install --archive out/local-a.package.json --archive-sha256 "$NEW_A_SHA" \
  --directory local-received --core "$CORE" --core-sha256 "$CORE_SHA"
"$LOCAL" package-install --archive out/local-b.package.json --archive-sha256 "$NEW_B_SHA" \
  --directory local-received --core "$CORE" --core-sha256 "$CORE_SHA"
```

不使用“覆盖旧包”“手改旧证明”“跳过检查”或迁移现有图。正式和本机目录相互独立，各自保留相同的 5 个源包坐标和源码散列。

## 4. 两个实际新业务项目

在不同的、尚未存在项目数据库的工作目录中，使用示例 `quotes.bind`、`quotes.rules.bind` 和 `audit.bind`、`audit.rules.bind`（路径按实际副本调整）。

正式：

```sh
"$BIND" project plan --text-source quotes.bind --rules-text quotes.rules.bind \
  --library-dir received --library-lock out/both.lock.json \
  --text-package App.DualQuote --review review.json
# 审核业务规则并显式接受后，执行工具实际给出的 start_command。
"$BIND" project run --pin pin.json --args-file batch128.args.json
```

独立本机：

```sh
"$LOCAL" project source-local plan --text-source audit.bind --rules-text audit.rules.bind \
  --library-dir local-received --attestation "$AT" --attestation-sha256 "$AT_SHA" \
  --review local-review.json --directory local-accepted
"$LOCAL" project source-local start --review local-review.json --review-sha256 EXACT_REVIEW_SHA256 \
  --accept-reviewed-rules --directory local-accepted
"$LOCAL" project source-local run --locator local-accepted/locator.json --local-pin local-accepted/pin.json \
  --args-file batch128.args.json
```

实际两项目各自独立 Gate 4 条规则、5 个已接受版本保存运行，包括 128 条订单。`audit` 汇总 A 780,300；B 780,556；差 256。因为每条 B 固定高 2，所以独立预期差是 128×2=256。不是 Gate 能证明任意业务逻辑或所有输入，也不是项目从正式迁移了权限。错误版本、同名同版本内容冲突、错误摘要、错误本机证明和已存在输出均有真实拒绝证据。

目前源接收只是公开源码预览候选上的纯选定入口工具，不扩大原正式工具的安装策略，不承诺主机权限、原生执行、所有库类型或自动跨版本迁移。源归档里非所选定义的未来调用仍需真正检查；项目独立审批和业务门禁仍各自发生。

## 5. 已公开源码的实际复验

本教程和源码接收适配器已在公开 Git commit `975dd98230c815c4807e2910b07dd006ed7e8751` 发布。已从该提交的真实 Git blob 逐字节校验全部 17 个公开源文件和示例，再用公开投影器从精确 V176 投影得到 515 个源码文件，CLI SHA-256 为 `b3266dc83a189c4cf4ff35f133acc5d2beccf38e08040e4c8d2a5cbb7431c760`。这是源码投影，不是正式二进制安装或新的 Core 构建。

真实公开样例中的 5 个库、程序、独立业务规则和 128 条订单输入，均被实际读取并在彼此独立的新工作区使用。正式和已有本机源码构建 Core 的两条路径，40 条实际验证命令全部符合预期（31 个成功，9 个预期拒绝）；两项目各 4 条独立 Gate、5 次保存运行，128 单汇总依然是 780300、780556，差 256。旧跨 Core `package-install` 仍明确拒绝；新命令只重新静态检查并输出新本机归档及来源记录，再由原安装命令独立重检。两版本共存、相同源码复用、同坐标不同源码冲突不覆盖、错误摘要/证明/输出拒绝均实际复验。

公开源码的投影保留了原本机构建输入，实际运行使用此前独立构建并核对过的本机 Core，并没有在此次重新编译 Core；未承诺发布者签名验证、正式工具链等价、宿主/native 权限、自动迁移、所有输入行为或成熟语言的全范围验证。
