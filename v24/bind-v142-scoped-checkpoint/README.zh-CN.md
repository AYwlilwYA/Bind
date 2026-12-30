# Bind V136 → V142 增量更新（Linux x86-64）

如果已经安装精确正式 V136 scoped 工具包，不必重新下载整套工具。本次实际生成、独立解压安装并逐件核验的增量 ZIP 为 **6,600,007 字节（约 6.29 MiB）**。新 V142 目录本身仍需要 465,371,016 字节（约 443.8 MiB），再加实际文件系统开销；保留旧目录。

本包严格只适用于精确正式 V136。如果从 V130 开始，应先依次用此前相应增量得到 V132、V134、V136。不要用旧 checkpoint 或逐版本更新器强行安装这次增量。

在工具目录以外保存以下两个文件：
- `scoped_checkpoint_v136_to_v142.py`
- `Bind-V136-to-V142-Scoped-Checkpoint.zip`

核对来源与完整摘要。先执行只读核验（将路径替换成自己的实际目录）：

```bash
python3 scoped_checkpoint_v136_to_v142.py apply --base /你的路径/Bind-V136 --archive ./Bind-V136-to-V142-Scoped-Checkpoint.zip --update-sha256 9bf59128c615037039d7a92d149d9f76c5c44a69dd5e30f8890efff6ea9ca9a4 --verify-only
```

成功后安装到一个 **尚不存在的新目录**：

```bash
python3 scoped_checkpoint_v136_to_v142.py apply --base /你的路径/Bind-V136 --archive ./Bind-V136-to-V142-Scoped-Checkpoint.zip --update-sha256 9bf59128c615037039d7a92d149d9f76c5c44a69dd5e30f8890efff6ea9ca9a4 --target /你的路径/Bind-V142
python3 /你的路径/Bind-V142/verify-scoped-kit.py
/你的路径/Bind-V142/bind-public-cli-release-v142-next/bind project doctor
/你的路径/Bind-V142/bind-public-cli-release-v142-next/bind project guide --topic start
/你的路径/Bind-V142/bind-public-cli-release-v142-next/bind project library find table --all
```

实际验收从已交付 V130 完整 ZIP 独立解压，然后原 V130→V132、V132→V134、V134→V136、此次 V136→V142 顺序重建。共7,513个正式目标文件（7,507个原清单选件及6个包装文件）逐一原始 SHA、大小及权限精确相等，均是独立单链接文件。7项实际拒绝包括错误旧版、错误摘要、已占用的目标及旧协议跨用，未覆盖哨兵。实际 verifier、doctor、start/library/route guide 和表格库查询通过，入门文档已标为精确清单文件。验收中只回收逐件核验且后续版本已经独立重建的新增测试重复目录；原安装及业务权限不变。

本次仅验证当前 scoped 选件和更新路径，不是假设全部历史版本实体已安装，也不自动运行或批准任何业务。更新器不修改原工程、数据库、旧 ProgramPin、GoalStore 或绝对 locator，不自动迁移权限。如果旧工程仍依赖旧版工具，请保留旧版安装。

- 更新脚本 SHA-256：`871079f1d1d03bc11842e154cb5828998e8c2267a7a87e6bb570982377a0f0cd`
- 增量 ZIP SHA-256：`9bf59128c615037039d7a92d149d9f76c5c44a69dd5e30f8890efff6ea9ca9a4`
