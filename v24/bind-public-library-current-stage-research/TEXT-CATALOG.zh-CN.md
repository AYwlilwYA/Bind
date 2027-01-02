# 统一可选库目录：文本首次分隔和全部分隔

现有22项原样不变，新增两个显式可选坐标 Bind.Text.Delimiter@1::split、Bind.Text.Partition@1::partition。它们没有外部依赖；旧17/21/22目录继续支持，原六个默认候选保持不变，不自动升级旧工程、不改语言核心或正式安装。

在完整公开Git仓库根目录：

    export PYTHONDONTWRITEBYTECODE=1
    REPO="$(pwd -P)"
    T="$REPO/v24/bind-public-library-current-stage-research"
    python3 -I -S -B "$T/public-libraries-current.py" --repo "$REPO" --manifest "$T/catalog-extended-text.json" --manifest-sha256 ea407a407c871524bd99c31ea32902a4f2879ca9431cb391febf7dfd739d7ff5 find Bind.Text.Delimiter

原候选校验器实际读取固定公开Git commit 799993fc2a7b0e4a8db1aa7a124a3395cdcb146f、tree cba2fa8028ef771306fc5390cfa12e88f565f538，24行共876582字节，实际找到两个新坐标。旧/新工具分别查询旧17、21、22项完整清单，输出逐字节相同；旧坐标原路径/大小/内容摘要/导出保持。

需要新普通项目时，继续用同一 prepare 明确选择 --require-coordinate Bind.Text.Delimiter@1 和 --require-coordinate Bind.Text.Partition@1，并以真实原完整锁和独立规则审核。后续已在真实普通新项目完成自动/显式锁双plan、原 Gate 8/8、保存后8次原运行与8次独立IR运行，并且实际错误图提交被 E_VALIDATOR 拒绝、不产生新 Pin。[完整可读草案与操作教程](ORDINARY-TEXT24.zh-CN.md)。原21双plan与原默认保持不变。

## 实际小应用：键和值列表

示例原生 Bind 图 App.TextFields@1::parse 先用 partition 按第一个等号保留完整后缀，再用 split 按逗号解析值列表。例如 name=a,b,,c 返回 {key:"name",values:["a","b","","c"]}；k=a=b,c 保留值中的第二个等号；缺少等号、空键或超字段限制时返回明确错误。

只需原公开的这两个小库和示例精确锁；请选择事先不存在的新目录，不覆盖现有工程：

    DEMO="$HOME/BindTextFields-New"
    mkdir "$DEMO"
    cp "$REPO/v24/bind-text-delimiter-library/Bind.Text.Delimiter@1.json" "$DEMO/"
    cp "$REPO/v24/bind-text-partition-library/Bind.Text.Partition@1.json" "$DEMO/"
    cp "$T/examples-extended-text/split-partition-example.json" "$DEMO/"
    cp "$T/examples-extended-text/text-fields.lock.json" "$DEMO/"
    "$BIND" run --package "$DEMO/split-partition-example.json" --package-entry parse --library-dir "$DEMO" --library-lock "$DEMO/text-fields.lock.json" --core "$CORE" --core-sha256 "$(sha256sum "$CORE" | cut -d' ' -f1)" --args '{"text":"name=a,b,,c","max_fields":4}'

BIND、CORE为实际工具绝对路径，避免 Bash 内建命令冲突。原521真实check与6次独立正反例（3成功、3明确Error）全部通过，原独立checked IR transport真、effect0、IR SHA 89532f3a72bb3a4af420999192dc7cb9f2eeb3ed19ce2f986b9d70cdd7931a93。此处的直接纯包示例不批准业务工作区，也没有另调独立IR执行；实际项目仍要用独立规则、图节点编辑与小提交。
