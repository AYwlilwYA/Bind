> 本仓库仅公开经过独立实测的更新器源码与说明，不提供完整安装包或二进制增量 ZIP；以下操作需要已合法取得确切 ZIP。

# Bind V134 → V136 增量更新（Linux x86-64）

如果已经使用正式 V132→V134 增量包得到精确正式 V134，无需重新下载整套工具。本次真实生成并完整安装验证的增量 ZIP 为 **6,295,302 字节（约 6.00 MiB）**。新 V136 安装本身仍需 433,562,683 字节（约 413.5 MiB），加文件系统开销。

**仅适用于精确正式 V134 scoped 工具包。** 如果仍在 V130，依次完成原 V130→V132、V132→V134，不能用此脚本直接跳过。不要使用原逐版本 updater 或前一版 checkpoint 脚本安装本包。

保留原 V134 目录，在单独目录保存以下两个实际文件：
- `scoped_checkpoint_v134_to_v136.py`
- `Bind-V134-to-V136-Scoped-Checkpoint.zip`

核对来源及以下完整 SHA-256 后，执行只读核验（把路径替换为自己的实际目录）：

```bash
python3 scoped_checkpoint_v134_to_v136.py apply --base /你的路径/Bind-V134 --archive ./Bind-V134-to-V136-Scoped-Checkpoint.zip --update-sha256 66dbed8b39c0ad5e552c467b3841e09abadf478a4a2ca5416cf31b53fdb1b7f1 --verify-only
```

验真成功后，安装到**尚不存在的新目录**：

```bash
python3 scoped_checkpoint_v134_to_v136.py apply --base /你的路径/Bind-V134 --archive ./Bind-V134-to-V136-Scoped-Checkpoint.zip --update-sha256 66dbed8b39c0ad5e552c467b3841e09abadf478a4a2ca5416cf31b53fdb1b7f1 --target /你的路径/Bind-V136
python3 /你的路径/Bind-V136/verify-scoped-kit.py
/你的路径/Bind-V136/bind-public-cli-release-v136-next/bind project doctor
/你的路径/Bind-V136/bind-public-cli-release-v136-next/bind project guide --route project/library/find
/你的路径/Bind-V136/bind-public-cli-release-v136-next/bind project library find table --all
```

实际验收从已交付的 V130 完整 ZIP 独立解压，经真实 V130→V132、V132→V134，再经本次 V134→V136。全部 6,985 个目标文件（6,979 个原清单选件及6个包装文件）与正式 V136 逐项 SHA-256、大小、权限完全相同，均独立单硬链接实体；前面三个安装均不变。7项实际拒绝包括错误旧版本、错误摘要、占用目标、不同 checkpoint/旧 updater 的协议互拒；已有哨兵未覆盖。

实际 V136 doctor/guide/library find 成功，目录包含 Alignment 与 KeyIntegrity。原 `project guide --topic start/library` 中 `bind-v136-docs/START-HERE-V136.zh-CN.md` 尚明确标记未验证安装文档，不把它当作已验证教程。已验真的根目录 `START-HERE.zh-CN.md` 指向当前实际 `bind-public-cli-release-v136-next/RELEASE-V136.md`，从此阅读。V136 运行组件与实际已验证 auto-catalog 普通文本流程相同；本次更新验收不重复新业务 Gate，不自动授权任何用户程序。

更新器不改原工程、数据库、旧 ProgramPin、GoalStore 或绝对 locator，不迁移旧权限。旧工程若依赖旧工具，应保留原安装。Scoped 范围完整只证明选件完整，不代表全部历史版本实体、任意业务程序通过或全语言功能。

- 更新脚本 SHA-256：`a6454ab79da75aec673244eb5b9025d85bcde8c700e1900b3f6c27719f051622`
- 增量 ZIP SHA-256：`66dbed8b39c0ad5e552c467b3841e09abadf478a4a2ca5416cf31b53fdb1b7f1`
