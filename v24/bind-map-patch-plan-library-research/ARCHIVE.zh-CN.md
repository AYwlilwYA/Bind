## 把库随项目交给另一个开发者

除了源码目录和精确版本锁，现有正式工具也能把一个已选入口和它的全部锁定库打成可携带的 `.bindpkg`。对于已有正式工具链的读者，假设你已准备好一个调用 `Bind.Data.MapPatch@2::plan` 的模块化应用包 `producer.app.json`，并在 `library/` 中保存精确的 @2 原始库源码：

```sh
BIND=/absolute/path/to/bind
"$BIND" project library pack --package producer.app.json --entry main \
  --library-dir library \
  --license 'Example.MapReconciliation@1=NOASSERTION' \
  --license 'Bind.Data.MapPatch@2=NOASSERTION' \
  --output map-plan.bindpkg
```

将示例的应用坐标替换成你自己实际的坐标，许可证标注也须按实际权利填写。NOASSERTION 只表示未声明，不是许可证或授权。创建者通过独立可信渠道提供实际 archive_sha256；接收者先用该值检查收到的内容。以下 `TRUSTED_ARCHIVE_SHA256` 和 `REVIEWED_DESCRIPTOR_SHA256` 是读者实际核验过的值，不能凭空填入。

```sh
"$BIND" project library find MapPatch --all \
  --archive map-plan.bindpkg --archive-sha256 "$TRUSTED_ARCHIVE_SHA256"
"$BIND" project library inspect Bind.Data.MapPatch@2 --export plan \
  --archive map-plan.bindpkg --archive-sha256 "$TRUSTED_ARCHIVE_SHA256"
"$BIND" project library install --archive map-plan.bindpkg \
  --archive-sha256 "$TRUSTED_ARCHIVE_SHA256" \
  --directory portable --retain-local
```

查看实际返回的 descriptor_sha256 与本地保留的描述文件及来源，确认后：

```sh
"$BIND" project library find MapPatch --all \
  --local-install portable --local-install-sha256 "$REVIEWED_DESCRIPTOR_SHA256"
```

结果区分已经装入标准库目录的库与本次明确提供的本地包。保留操作只保存可验证的包及成员，既没有创建程序工作区，也没有授予宿主权限或复制业务批准。

接收方如有自己的模块化应用包、独立业务规则和测试输入，可以用实际工具的 `project library prepare --package ... --policy ... --approved-spec-sha256 ... --local-install portable --local-install-sha256 ...` 重新审核并建立自己的程序图，然后通过 `project library run` 执行。这不要求把发送者的 Store、Pin 或业务批准交给接收方。完整的命令参数可以查看工具自带帮助。

此条携带路线已经在原正式 V169 工具链用 @2 源码实际跑通：独立接收项目 5 条 Gate 规则、11 组运行与独立字典模型一致，包括 256 项库存 / 64 次变更，以及不同容量错误；错误的归档摘要或保留描述摘要被拒绝。这是确切版本的本地归档/接收流程，不是 @2 已加入正式标准库目录的证明，也不是任意输入正确性的保证。公开仓库只提供源码、示例和使用说明，不包含这次私有验收的归档、工作区、Pin 或批准凭证。
