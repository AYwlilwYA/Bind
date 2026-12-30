# Bind V132 → V134 增量更新（Linux x86_64）

如果此前已经用正式 V130→V132 增量包安装了 V132，就不必再下载整套 V134。此次实际生成并完整安装验证的增量 ZIP 为 **6,310,766 字节（约 6.02 MiB）**；V134 安装本身仍需约 400,654,389 字节（约 382.1 MiB），加上文件系统开销。请留出磁盘余量。

**只适用于精确正式 V132 scoped 工具包。** 本仓库公开更新器源码和操作说明，不在 GitHub 提供该二进制增量包；以下操作需要已经合法取得确切增量 ZIP 的用户。 如果仍在 V130，先按原 V130→V132 更新说明完成上一段。不要直接用本脚本跨过 V132，也不要拿旧逐版本 updater 安装本包。

1. 保留旧 V132 目录，另存两个下载文件：`scoped_checkpoint_v132_to_v134.py` 和 `Bind-V132-to-V134-Scoped-Checkpoint.zip`。
2. 在文件所在目录先执行只读验证（把路径改成自己的实际安装目录）：

```bash
python3 scoped_checkpoint_v132_to_v134.py apply --base /你的路径/Bind-V132 --archive ./Bind-V132-to-V134-Scoped-Checkpoint.zip --update-sha256 984a1d628a4be462efed6ab5ff86d4a5ec41d6f55a5fcf8525142a538b7f9f16 --verify-only
```

3. 验证成功后安装到**尚不存在**的新目录：

```bash
python3 scoped_checkpoint_v132_to_v134.py apply --base /你的路径/Bind-V132 --archive ./Bind-V132-to-V134-Scoped-Checkpoint.zip --update-sha256 984a1d628a4be462efed6ab5ff86d4a5ec41d6f55a5fcf8525142a538b7f9f16 --target /你的路径/Bind-V134
```

4. 在项目目录或安装目录外查询新版本：

```bash
python3 /你的路径/Bind-V134/verify-scoped-kit.py
/你的路径/Bind-V134/bind-public-cli-release-v134-next/bind project doctor
/你的路径/Bind-V134/bind-public-cli-release-v134-next/bind project guide --route project/library/find
/你的路径/Bind-V134/bind-public-cli-release-v134-next/bind project library find table --all
```

实际测试从正式 V130 完整 ZIP 独立解压，再经原 V130→V132 checkpoint 获得 V132，然后用本包实际 verify-only 和安装 V134。6,455个目标文件（含6,449个原清单选件及6个包装文件）与正式 V134 逐项 SHA-256、大小、权限一致，全部独立单硬链接实体；原 V132 完全不变。实际新版本 doctor/guide 查询成功，`find table --all` 实际返回 `Bind.Table@1`、`Bind.Table.KeyIntegrity@1`、`Bind.Table.Alignment@1` 等目录匹配。本次未运行新的用户程序或新增业务批准。

新工具不会覆盖旧目录，不会自动迁移原工程、数据库、ProgramPin、GoalStore 或绝对 locator。旧工程若依赖旧安装，请保留它。完整历史版本全部实体并不在 scoped 工具包内，不能把本次文件完整性核验当成全部旧历史或任意用户程序验证。文档索引也应实读：本次原 `project guide --topic library` 仍明确标记一个索引文档未验证安装，不补猜支持。

- 更新脚本 SHA-256：`6f34eae08c4f7f7d89f736d7c483d20c28490a8a49899f14d689a4f90ea7bb4c`
- 增量 ZIP SHA-256：`984a1d628a4be462efed6ab5ff86d4a5ec41d6f55a5fcf8525142a538b7f9f16`
