# 配置修改预览：JSON Patch + JSON Validate

V148 实际核验：普通目录102项，精确新增 Bind.JSON.Patch@1；新合成应用原 Gate8 和8次普通 source run 全部通过，Ready 2、PatchError 3、Invalid 2、ValidationError 1。八例独立 checked IR 已验证传输；不是另做八例 IR 或原生运行。正式实物已独立核验，用户当前已有 V147；V148 私有交付另行处理。Bind.JSON.Patch@1 原公开研究的49个有限独立用例已经过真实 Source/独立 IR/原生三路一致验收（147次），不是本例的新验收。

Example.SettingsPatchReview@1::preview(target_text, patch_text, rules) 先应用精确有序补丁，再用原 Bind.JSON.Validate@1 检查调用者明确给出的规则。Ready 只返回已验证候选文档和操作数，尚未写文件；PatchError 保留全部补丁错误；Invalid 保留完整规则问题列表；ValidationError 保留原规则/资源错误。其余结果不返回可提交的文档。没有文件/网络操作、自动批准或事务回滚声称。

合成示例：服务配置端口从8080改8443，先 test 旧值避免把过期配置覆盖，然后通过明确 allowed keys、port 1..65535、非空名称和 bool 开关规则。策略草案 policy.draft.json 中8个独立预期覆盖有效预览、无修改、过期 test、晚期失败、非法端口/多条诊断、错误类型、非法规则和严格额外成员。所有例子都未获生产批准。

取得已核验的 V148 完整安装后（不是 GitHub 源码 ZIP），先把 KIT 设置为其真实绝对目录，在终端运行：

    export PYTHONDONTWRITEBYTECODE=1
    BIND="$KIT/bind-public-cli-release-v148-next/bind"
    python3 "$KIT/verify-scoped-kit.py"
    "$BIND" project doctor

核验失败或 doctor 不是 V148 时停止。核验通过后，到本示例的目录中运行：

    "$BIND" project library find JSON.Patch
    "$BIND" project library inspect Bind.JSON.Patch@1 --export apply
    "$BIND" project library plan Bind.JSON.Patch@1 --entry apply
    "$BIND" project library prepare --package examples/Example.SettingsPatchReview@1.json --entry preview --args-file examples/args.json --directory new-preview

在 kit 外生成准确普通依赖锁并执行纯预览，不手算锁或自动部署。要创建实际工程，必须另行明确审阅独立规则并提供该新合成策略实际 canonical SHA；策略中的 entry 使用完整 Example.SettingsPatchReview@1::preview。

沿用原 JSON Patch 严格有界子集（add/remove/replace/test、无 move/copy/root remove、拒绝额外成员、整数 JSON），不是完整 RFC 6902 或 HTTP PATCH 实现；Validate 也不是完整 JSON Schema 标准。原实现各自内部资源上限仍有效，本组合仅上述8条独立合成规则实测。
