# V132：原规则时期也使用普通规则审阅入口

冻结语言规范仍是 Bind 0.1，原图、门禁和业务批准没有改变。此项修复来自真实开发摩擦：此前 `project rules --previous-workspace <epoch locator>` 实际拒绝 `E_INPUT`，因为旧审阅仅接入普通工作区。现在精确当前 epoch locator 也能从普通入口读取并审阅规则差异。

在真实核验的 V132 当前安装（或真实独立验收相同组件的环境）执行：

```sh
"$BIND" project guide --route project/rules --limit 8
"$BIND" project rules --policy NEW-INDEPENDENT-RULES.json \
  --previous-workspace EXACT-CURRENT-EPOCH-LOCATOR.json \
  --previous-pin EXACT-CURRENT-PIN.json
```

新业务规则仍要独立写明。真实审阅返回新增、保留、变更或移除的规则及原有比较摘要；它只是只读审阅，不执行候选、不授予批准、不改数据库。合法格式但错误的业务预期也可能成功产生审阅摘要；真实接受仍必须由原显式 transition、独立批准、完整 Gate 和 CAS 执行。不得复制程序的错误结果作为规则，不要迁移或伪造旧 locator/core/Pin。旧普通/无比较 rules 原路径保留。

当前仅适用于原明确 epoch locator schema、相应已登记精确 adapter 及实际当前 Pin、原 transition 权限。原始严格 locator/core/原规则/数据库外部身份先核验，然后才开始 SQLite 只读 watcher；前后使用两次原实际完整时期读取，重新核原文件指纹及 data_version，原 ordered comparison 保留。这不是敌对本机隔离或跨文件事务认证。

## 真正实测

- 独立 detached 原真实 r3：正确规则、合法格式但错误预期的规则、分页均真实只读通过；13项拒绝，其中8项在打开新 DB 前拒绝，18项原权威与组件原字节不变；旧 flat/plain 输出逐字节不变。不是完整安装入口的证明。
- 本次另在正式物理候选实际用户 CLI 新建隔离研究 Store，原 Gate3→Gate4，明确采用当前 fresh-batch epoch。普通 `project rules` 实际审阅正确和错误规则，各自摘要与原独立比较完全一致，并由该 CLI 直接给出真实摘要供真实 transition 使用。错误预期由原真实 Gate `E_VALIDATOR` 拒绝，r2 完全保留；正确独立规则经原 fresh 双路实际 Gate5/CAS 进入 r3。真实历史3/4/5、当前运行 `7/0 → 0`（6步）可准确读取，7项新 CLI 审阅拒绝与旧普通路径回归也通过。这些是新自有合成研究，不是生产业务批准；未声称所有四种 epoch adapter 都已完整用户入口实测。
- 真实 V132 独立物理选件验收，新正式清单保留 V130 全部原正式历史；当前程序源码/核心/旧标准不变。V132 的真实新 Hello 程序以及原生加法 ELF 也在相同执行组件上通过（Gate4）。旧 V130 物理证据不重新标成本次实际。

## 已有 V130 独立安装：小型明确 checkpoint 更新

如果已经有 [V130 完整当前范围工具链](../docs/V130-PHYSICAL-CHECKPOINT.zh-CN.md)，不用重新下载全部 100 MB。此独立 checkpoint 只用于由真实 V130 正式安装到精确 V132 正式安装：较短的更新文件 6,039,618 B，SHA-256 `b09d7493b7bf52d1374536020d5b1c7cb45637a6861e980c66fc2cc9932a2173`。它不是原 V89 相邻更新器认可的相邻版本，不修改或放宽原工具。公开仓库提供经过审查的原创 checkpoint 脚本；实际更新 ZIP 另行交付。没有这些原批准实际工件时不要修改清单或伪造更新。

实际 Linux命令（设置 BASE 为原完整 V130 根目录，UPDATE 为实际下载的 checkpoint ZIP，NEW 为尚不存在的外部新目录）：

```sh
SHA=b09d7493b7bf52d1374536020d5b1c7cb45637a6861e980c66fc2cc9932a2173
python3 scoped_checkpoint_v130_to_v132.py apply --base "$BASE" --archive "$UPDATE" --update-sha256 "$SHA" --verify-only
python3 scoped_checkpoint_v130_to_v132.py apply --base "$BASE" --archive "$UPDATE" --update-sha256 "$SHA" --target "$NEW"
cd "$NEW"
python3 verify-scoped-kit.py
./bind-public-cli-release-v132-next/bind project doctor
```

只写独立新目录：原完整历史行、选件内容、版本与许可均检查，原目录保留，绝不覆盖现成目标。如果原原子公布之后父目录同步出现明确警告，不要重复提交或覆盖新目录，先验证实际新目录。旧 epoch locator 仍绝对绑定原精确工具链位置，需要原安装或未来显式重新验证迁移；更新程序不修改用户程序/规则/Pin/数据库和授权。这是当前独立范围工具包，不是完整历史或成熟语言所有能力证明。
