# V63 普通本地库工程：从项目到明确升级

此页适用于**有验证过的完整当前 V63 安装**。GitHub源码入门只安装5个已验证的普通纯值包，不含Log升级所需全部历史资产；源码入门请先看 [三个普通库练习](PURE-LIBRARY-STARTER.zh-CN.md)。

完整安装内原V83辅助脚本依赖精确当前CLI和原目录。显式传入 --bind 指向当前版本，不依赖旧默认V62路径。以下合成库存日志例有原独立9规则，先阅读 policy.json；不是生产批准。

~~~sh
ROOT="$HOME/Bind-V63"
B="$ROOT/bind-public-cli-release-v63-next/bind"
W="$ROOT/bind-v83-library-workflow"
python3 "$W/source/library_project.py" --root "$ROOT" --bind "$B" find Log
python3 "$W/source/library_project.py" --root "$ROOT" --bind "$B" prepare --package "$W/fixtures/app.json" --entry journal --directory "$HOME/journal-lesson" --args-file "$W/fixtures/args.json" --policy "$W/fixtures/policy.json" --approved-spec-sha256 "$(cat "$W/fixtures/policy.sha256")" --library-upgrades
~~~

--entry journal 是普通包本地定义名；此参数不接受整个 Example.WarehouseJournal@1::journal。初次实际新项目原9Gate，通过真实锁绑定Log1及精确UTC依赖。

然后用同样入口生成明确升级计划：

~~~sh
python3 "$W/source/library_project.py" --root "$ROOT" --bind "$B" upgrade-plan --directory "$HOME/journal-lesson" --replace Bind.Log@2 --output "$HOME/journal-plan"
~~~

阅读实际计划及原preview token；只有明确审核接受该准确计划后才运行：

~~~sh
python3 "$W/source/library_project.py" --root "$ROOT" --bind "$B" upgrade-commit --directory "$HOME/journal-lesson" --plan "$HOME/journal-plan" --approve-preview '<审核后的准确真实token>' --output-pin "$HOME/journal-lesson/revision2.pin"
python3 "$W/source/library_project.py" --root "$ROOT" --bind "$B" run --directory "$HOME/journal-lesson" --pin "$HOME/journal-lesson/revision2.pin"
~~~

原Gate/CAS保持4个旧端口、9个原业务例；旧Pin不自动变化。所有业务批准/宿主权限保持原样。保留 [原V83辅助脚本](../bind-v83-library-workflow/source/library_project.py)，不是第二程序权威。
