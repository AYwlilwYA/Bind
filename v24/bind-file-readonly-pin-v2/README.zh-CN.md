# 独立只读文件图 v2：正向小提交与新Pin原子发布

原只读候选 v1 的原图和源码保持不变，v1 实际拒绝结构表达式修改。本版本是另一个明确的新本地 readonly profile（bind-0.1-local-readonly-pure-file-project-v2），不迁移或覆盖旧工程。仍固定同四个小公开依赖，原文件Core、原 source/formation/PortID/Project/Gate/CAS、明确 stdlib-readonly 输入权限均不变；无输出、任意宿主或正式安装授权。

## 1. 建立新合成项目

按原已验证 only-read file project 指南准备真实当前521学习环境、既有已源码构建的文件Core，并选用不曾存在的新路径：

    export PYTHONDONTWRITEBYTECODE=1
    REPO="$(pwd -P)"
    T="$REPO/v24/bind-file-readonly-pin-v2"
    CTX="$HOME/BindReadonly2-context-New.json"
    DEMO="$HOME/BindReadonly2-Project-New"
    REVIEW="$HOME/BindReadonly2-Review-New.json"
    (set -C; "$REPO/bindlang" context --repo "$REPO" --learning "$LEARN" > "$CTX")
    RECEIPT="$BUILD/local-file-build.json"
    pf() {
      python3 -B "$T/project-file-readonly.py" --repo "$REPO" --context "$CTX"         --build-receipt "$RECEIPT" --build-receipt-sha256 "$(sha256sum "$RECEIPT" | cut -d' ' -f1)"         --directory "$DEMO" "$@"
    }
    pf plan --text-source "$T/file-text-fields.bind" --policy "$T/rules.json" --review "$REVIEW"

独立规则明确要求读到EOF后的完整UTF8结果一致，不把读取块大小或read_calls数量当成业务语义。包含100字节跨块Unicode输入、缺等号、坏UTF8三个自造案例。审阅规则后真实接受该新项目：

    pf start --text-source "$T/file-text-fields.bind" --policy "$T/rules.json"       --review "$REVIEW" --review-sha256 "$(sha256sum "$REVIEW" | cut -d' ' -f1)" --accept-reviewed-rules

实际新r1独立Gate3双Source/IR全通过。没有授予任意文件访问。

## 2. 自己的合法传输参数小改

原源码首次读取64字节、后续48字节，循环直到EOF且显式限制累计输入。将首次读取块64改为32，不会改变批准的业务结果；真实长文件仍完整读取，但读取次数可能不同。不是完全一样的文本空提交，不修改独立规则，也不新加权限。

    pf nodes --pin pin.json --definition Local.FileTextFields@1::parse_file > "$DEMO/nodes.json"

定位返回中唯一的整型常量64及其实际 node_id、old_node_sha。构造一个 standard_replace_leaf_v1 请求，将 value 改成 {"op":"const","value":32}，保留原真实节点和旧指纹，将请求存为新的 edit.json。原真实preview不执行业务Gate：

    pf preview --pin pin.json --request "$DEMO/edit.json" > "$DEMO/preview.json"
    TOKEN="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["preview"]["preview_token"])' "$DEMO/preview.json")"
    pf commit --pin pin.json --request "$DEMO/edit.json" --preview-token "$TOKEN" --next-pin pin2.json --accept-edit

本次真实原Gate3全部通过、原CAS发布r2，实际 next Pin 原子发布成功；旧Pin、locator、规则、锁字节保持。原节点N446保留、现值32；旧Pin真实E_STALE。已有 pin.json 的碰撞请求在原提交前实际E_OUTPUT，未改变当时r1。

## 3. 文件读取与Pin恢复边界

使用新当前pin2.json。将独立案例 long-cross-chunk 的明确输入字节复制到自己的新 work 文件（下面只取自己已接受的合成规则中明确的输入）：

    python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));print(bytes.fromhex(d["execution"]["cases"]["long-cross-chunk"]["input_hex"]).decode(),end="")' "$DEMO/independent-policy.json" > "$DEMO/work/long.input"
    pf run --pin pin2.json --case long-cross-chunk --input long.input --grant stdlib-readonly

实际r2现场重新Gate3、原Source及另独立IR读100字节，read_calls4、结果/步数8785相同，output_capability=false；IR 611c24368a895b08a8213f20920ba6f0da329b199c80ac054190e3d2cbe20d6b。运行后数据库、两Pin、locator、独立规则和锁字节无额外变化。

v2 在目标同目录预先创建排他临时文件，原Project合法commit后完整写新Pin、fsync文件、复用原Linux renameat2 RENAME_NOREPLACE 原子发布，再fsync目录；不会覆盖已有名字。若发生合法DB提交之后的发布失败，代码返回 committed=true、实际head、暂存完整性和明确的恢复提示，不假装回滚、不自动重试旧Pin。可显式只读查询真实head，并选另一个事先不存在的文件名恢复当前Pin：

    pf head
    pf recover-pin --next-pin recovered-new.json

这一后CAS竞争碰撞及恢复分支仍待独立新项目实际验证；已实际验证的是正常正向原子发布、已有Pin碰撞拒绝、旧Pin拒绝、真实现场r2双执行。不要把尚未实测的竞争恢复宣称为完整并发保障。

本候选仍是固定小依赖的只读leaf编辑profile；不开放结构表达式编辑、不修改原v1项目身份、不提供默认注册、通用宿主或输出授权。
