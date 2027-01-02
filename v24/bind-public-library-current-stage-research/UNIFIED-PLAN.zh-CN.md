# 使用同一目录发现两个常用库

本例是原21项可选目录的实际统一 plan，并不是已经接受的项目。
库存摘要以两个绑定的版本处理数据：Bind.Data.MapPatch@2::plan 找出实际变动项；Bind.Stats.Integer@1::histogram 把新的库存数按明确的边界分组。未修改任何库、原语言标准或既有锁。

在公开 Git 仓库根目录、已经准备好学习工具后，使用原工具绝对路径 BIND、原实际 attestation 路径 ATT。选择新的空目录，先执行：

    REPO="$(pwd -P)"
    T="$REPO/v24/bind-public-library-current-stage-research"
    DEMO="$HOME/BindInventorySummary-New"
    export PYTHONDONTWRITEBYTECODE=1
    python3 -I -S -B "$T/public-libraries-current.py" --repo "$REPO" --manifest "$T/catalog-extended-values.json" --manifest-sha256 5e86e5513796fe2eea128ef417deee81453a2e51d5246972b7515f6b21eceedc prepare --bind "$BIND" --attestation "$ATT" --attestation-sha256 "$(sha256sum "$ATT" | cut -d' ' -f1)" --text-source "$T/examples-extended-values/inventory-summary.bind" --rules-text "$T/examples-extended-values/rules.bind" --output "$DEMO" --package App.InventorySummary --entry summary --require-coordinate Bind.Stats.Integer@1 --require-coordinate Bind.Data.MapPatch@2

原真实521 CLI先自动选择语义依赖，再按同一精确锁重新检查，12项事实完全相同。实际仅锁定 MapPatch@2 (d90342e6…) 和 Stats.Integer@1 (d43825b2…)；原六个默认候选保持但没有用到，其余13项明确可选候选没有进入工程。原17候选逐行原样，分别通过旧/新同一工具查整个旧17列表，返回字节完全相同；此前日期项目的原确切 lock 也与旧原plan及新清单保持一致。

本例的四条独立业务规则已经实际被原 plan 阅读、固定并检查格式；尚未执行这些业务规则的 Gate，没有启动、运行或创建 Store。程序 source 和独立规则是不同文件；确认自己要的业务行为之后，才能按原工具提供的精确 review SHA和明确接受选项执行 start。之后编辑应使用已接受图的稳定节点，而不是重复覆盖文本。

第一次互相嵌套的两个 match 使用了重复的 payload 名，原实际解析器以 E_TEXT 拒绝。当前示例只改为不同的 payload 名，第二次真实双plan通过。检查 IR hash 4fb749043bccb4475f5eca87e01126b8f307792914715abc638c46275b30afe0、effect0；这证明本例可进入实际独立审核路径，不是通用语言全部行为证明。
