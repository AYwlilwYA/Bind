# 一次性接入旧版 Bind 命名端口独立图文件

如果你已经有旧版经工具导出的独立纯静态 `bind-bundle-v1` 图文件（不是 Java/C/Python 源，也不是已接受工作区），可请求一次明确的标准 PortID 规范化。日常新 Bind 工程不必反复转换。

先确认文件是你确实要接入的旧图，计算原始文件SHA；指定一个尚不存在的输出文件，输出放在工具链目录之外。例如 Bash：

```bash
B=/实际安装目录/bind-public-cli-release-v112-next/bind
OLD=old-graph.json
H=$(sha256sum "$OLD" | cut -d' ' -f1)
"$B" standard-port-canonicalize --source "$OLD" --expect-source-sha256 "$H" --output new-canonical.bind.json
"$B" check --standard bind-0.1 --source new-canonical.bind.json
```

这里只支持有界、精确、无导入或动态调用的纯静态既有图；旧命名参数与新的PortID 映射逐项保留，原调用参数值及求值顺序不变。相对/全限定调用目标写法允许不同，但实际解析目标必须完全一致，逆向恢复原写法后整个原图字节必须相同。原图和新canonical实际原检查、完整独立 checked IR 与解析图必须一致才写入新文件。输出原子不覆盖既有路径，旧图不改。

这不是接受工作区、并行发布或迁移原审批。结果明确 `approval_granted=false`、`business_accepted=false`、`workspace_created=false`。若想真正建立可编辑工程，另用独立本地规则明确审阅和原 `project plan/start`，原完整 Gate 决定能否接受。既有 `--workspace --pin --output` 路线仍然用于原兼容的已接受工程，不与 `--source` 混用。

一项私有真实三类 Java 工程历史图（233定义）已实际验证：新旧 checked IR SHA相同、341个原命名端口明确映射、518个同一目标写法规范化、15,863个源结构位置。此事实只证明该实际静态范围；不是全 Java/C、所有旧图、全部项目维护、任意类型编辑或编译速度的保证。
