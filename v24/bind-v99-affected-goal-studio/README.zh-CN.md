# 普通工程图形工作台 · 多入口独立目标复测（V99）

用户不需要手写每个 `--goal ROOT STORE REV SHA`。同一普通 Studio 页面，在共享函数/稳定节点导航下，增加「共享函数修改 · 受影响入口」面板。先点击「自动定位受影响入口」，再从每根本机预先授权的已有独立目标中选择；点击「复测选择的独立目标（只读）」。调用链上的真实 DefID/NodeID 按钮展开同一共享定义，非复制源码。目标未提供、路径无法确认或实际证据截断时明确 UNKNOWN；无静态路径且同 checked IR 仅 NOT_REVALIDATED，绝不是目标通过。

后台只调用原 V97 `project compare-impact --all-root-dependency-impact` 和 V98 `standard-affected-goal-review`，不重新实现程序/目标/Gate。可选明确本机有限文字候选，用户打勾才调用原全门禁隔离草案；浏览器不能选另一个文件路径/新审批/任意代码/提交。答复不包含原 GoalStore 文件路径、owner密钥或候选提交token。默认无目标目录就不开放复测。当前多入口普通权威只读浏览（明确历史Pin或已有目标目录当前Pin）；现有单入口 Graph 编辑/批准工作台与旧多目标工作台保持原功能。Role scope、外部效果、动态未知、任意业务全域验证不在此入口支持范围。

本机所有者一次性固定目录文件（不是每次浏览器请求），字段是：

    {
      "schema": "bind.affected-goal-studio-v1",
      "base_pin": "/absolute/path/previous-pin.json",
      "base_pin_sha256": "<raw-file-sha256>",
      "current_pin": "/absolute/path/current-pin.json",
      "current_pin_sha256": "<raw-file-sha256>",
      "index_cache": "/absolute/path/private-existing-index",
      "targets": [{
        "root": "Package@1::rootA",
        "label": "人工确认的目标名称",
        "store": "/absolute/path/independent-goal.sqlite",
        "revision": 1,
        "approved_sha256": "<existing-approved-target-sha256>"
      }],
      "repair_family": null
    }

根可以有多个明确已批准目标选项，每次选择每根一个；没有目标的根不偷偷取另一个。原独立批准版本/SHA从现有 `bind goal view --store ... --head` 获取，具体已批准输入仍由原V98在原项目Policy按精确hash对应。有限文本修复候选可把 null 改为由本机明确授权的 `{"node_id":"N123","values":["a","b"]}`，没有自动猜测。启动同一个已有 Studio：

    python <installed-cli>/studio.py --workspace workspace.json \
      --affected-goal-manifest local-targets.json \
      --affected-goal-manifest-sha256 <raw-file-sha256>

本机浏览器打开显示的 loopback URL；旧Pin不重新解释为当前Pin。认证缓存必须是当前精确安装CLI和同一真实已接受ProgramPins构建，不跨版本复用旧HMAC。只读静态影响查询不读源码；普通Studio源导航和实际目标复测会读原权威，母编译器级完整源验证较慢，不将整个UI冒称暖查询零源码。

集成：V67 active bind 的 multi-entry-edit 只读原标准workbench query路由小hunk；原 standard_view_query 对 exact ordinary multi-entry graph engine pin 增只读分支；standard_studio/studio.py 同一页面，新增 adapter 与两个静态页面hunks。最终包 root 必须将 Studio CORE_CLI_SHA 重新精确固定到最终active bind，保留原check；本候选独立Copy V67 compact实际更新自己的manifest进行真实测试，不改任何正式历史包。

独立物理候选真实母121定义/6包/3根，5次真实HTTP+Node DOM：定位两受影响入口的真实调用链，点击N3528进入同一check.with_budget原定义与局部节点；选择两独立目标实际CONFLICT，Linker NOT_REVALIDATED；明确候选metadata冲突，imports原6 Gate和5独立具体输入真实MATCH，仅草案。取消Front选择后真正UNKNOWN/no proposal。旧单入口Graph真实历史会话2定义、原Gate4、面板关闭、源DB字节不变。启动含4项启动负控到真实session 80.7秒（仅首次session耗时未单独计），DOM实际执行2候选和缺目标约4分钟，暖认证影响仅15 records/0source，不声称整个页面暖。实际浏览器渲染未测；为真实HTTP、Node DOM脚本，未伪装截图。

真实母历史rev1只读session同一普通Studio成功，关闭当前目标面板，不将旧Pin当当前。11个实际拒绝（含未批准SHA/错目录hash/run/commit/旧Pin/越权路径和目标/无同源token）皆按原权限拒；原r2 DB/Policy/Pins/两独立GoalStore逐字节保持。
