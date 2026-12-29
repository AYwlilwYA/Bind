# 一条普通 Bind 工程工作流（V83 工程工具候选）

不增加语言规则、不创建第二程序权威。使用安装中的实际版本目录/catalog、package-lock、check、run 及原标准 Project/Gate/CAS。不下载安装远端包，不授予宿主权限。工具目前为独立 Python 入口，尚未成为 `bind` 原生命令，运行于 Linux（独占目标目录使用 renameat2）。

```sh
python library_project.py --root "$BIND_ROOT" find Log
python library_project.py --root "$BIND_ROOT" prepare --package app.json --entry 'Example.WarehouseJournal@1::journal' --directory journal --args-file args.json
python library_project.py --root "$BIND_ROOT" run --directory journal
```

源对象的精确引用决定锁依赖；`--add Bind.Checksum@1`只预先备齐其精确版本，未被源码引用则不进入依赖锁（明确提示）。不会猜 `latest`。已有目录拒绝覆盖。默认纯普通入口仅生成锁、真实检查和运行；创建带独立业务认可的真实 Project 须另给 `--policy policy.json --approved-spec-sha256 <独立批准 canonical policy SHA> --library-upgrades`，原 Gate 通过才接受。程序无法在 Gate 前接受，若 Gate 已接受但后续运行失败，保留 accepted pin/receipt 明确说明，不能假装回滚。

```sh
python library_project.py --root "$BIND_ROOT" upgrade-plan --directory journal --replace Bind.Log@2 --output upgrade-plan
python library_project.py --root "$BIND_ROOT" upgrade-commit --plan upgrade-plan --approve-preview '<原 preview token>' --output-pin journal/revision2.pin
python library_project.py --root "$BIND_ROOT" run --directory journal --pin journal/revision2.pin
```

升级须已存在同名确定版本、原锁升级权限，原 preview 不发布，显式审批实际 token 后原 Gate/CAS 重新验证。原 pin 不自动变更；历史读取仍要求 `bind run --historical`。不支持在既有 accepted scope 自动增加/删除依赖成员；应另行设计显式迁移。未支持复杂宿主、多根、动态工程自动迁移。

## 实测
- 自建仓库日志业务（非用户业务）原独立9例；普通 Log1 + 时间 UTC1 依赖锁，JSON输出和校验由原真实包处理。首次V62未改代码已通过9例及真实native，然而随后的标准run错误：E_STORE unrecognized locked base snapshot profile/engine pairing。原因继承的升级scope历史base标签。严谨修复只允许原确定升级组件配对+完整engine map相等+原profile verify_snapshot；不放宽其他历史的分派，不改DB、source或policy。
- 修复后原已接受工程run成功；全新prepare一次真实成功，原业务9例Gate。实际Log1→Log2原有调用和4稳定PortID保持，原Gate及CAS真实提交rev2（fd7624c8…），9个原approved输入分别真实run完全相等；原标准compile再次生成真正ELF 05442d43…，native_case_count=9。原历史rev1显式historical读通过，误用旧pin作live读 E_STALE。原V80普通旧锁真实回归通过。
- 9个升级负对照（旧版本、移动版本、增加旧scope成员、错误token、实际篡改包、锁扩大、错误组件、未知完整engine map、错误profile）及3个prepare负对照（目录覆盖、错误policy hash、未知包）均实际拒绝。
- evidence含失败原证、修复后实际结果、原始计划预览及commit、原生编译manifest、独立源/策略。检查用的临时native ELF可从保留的锁定工程重建。原权威工作区在本地 journal/workspace.json，rev1 journal/project.pin，rev2 journal/revision2.pin；独立新工作流 journal-fresh/workspace.json + project.pin。冻结仅存证据而不复制第二权威DB。
