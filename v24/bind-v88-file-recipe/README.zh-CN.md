# 同一个 `bind project` 普通文件工程入口（V88）

这不是另一种Bind语言，不是新执行器，也不自动授予文件权限。它把已有独立的V86有限文件工具和V87明确额外属性合同工具收敛到现有 `bind project file` 命令，输出、栈、Graph与Gate仍是原 Bind 0.1。现有 `bind project new/start/run/compile/...` 原行为保持；普通已批准文件工程使用同一原Project、同一 `workspace.json`+`pin.json`。

## 用户操作（不手写参数JSON）

```sh
bind project file review --recipe recipe.json
bind project file start --recipe recipe.json --directory inventory \
  --approved-recipe-sha256 <review的配方摘要> \
  --approved-spec-sha256 <独立已批准原业务规则摘要>

bind project file cases --directory inventory
bind project file run --directory inventory --case normal \
  --grant stdlib-stream --input incoming.csv --output new-output.csv

# 真实新数据：先独立审阅上一步形成的 property-contract.draft.json，
# 然后明确给出该绑定当前ProgramPin的独立已批准摘要。
bind project file run --directory inventory --minimum 17 \
  --approved-contract-sha256 <明确批准的合同摘要> \
  --grant stdlib-stream --input new-file.csv --output new-filtered.csv

bind project file compile --directory inventory --output inventory.elf
```

`review` 只读列出原独立规则与属性合同template，不验证运行或批准。`start` 必须明确给 recipe hash 和原独立policy hash，原 actual package-lock与明确锁文件完全匹配、实际原 `init --standard bind-0.1` 经过原独立file Gate 后才创建真实权威Project和pin。只生成 `property-contract.draft.json` 与其 canonical SHA：将独立template绑定新工程真实ProgramPin、现有旧批准policy digest，**不是批准**，不会运行live文件，也不会自动增加任何权限。新项目目录排他发布，已存在目录不改。如果原 init已完成但后续输出pin/draft异常，保留接受状态和路径，禁止盲目重建或覆盖。原有限case和独立属性运行选项互斥，额外独立合同摘要只能由实际业务负责人确认，不能从程序源或者旧有限规则猜；每个live run显式grant和输入输出。`compile` 不需要 live grant，只是原独立Gate中的私有测试环境生成真实ELF。

## Recipe 仅工程配置（无新执行语义）

`bind-file-project-recipe-v1` 描述相对recipe目录的本地 app、独立policy、精确锁文件、每个本地精确库、独立属性template及原stream scope。每个文件路径必须本地真实相对路径并带raw SHA；包坐标及 canonical hash与锁完全一致，actual package-lock再次求证。拒绝路径越界、符号链接、缺失/多余或被替换依赖，禁止下载、猜版本或更改原程序规则。属性template仅V87已冻结验证器的 `bind-independent-csv-selection-contract-v1` 固定有界CSV选择配置；没有通用任意validator或任意用户代码执行。template不允许包含虚构的ProgramPin或旧policy digest。`start`使用原真实绑定生成草稿，新旧Store不自动迁移或继承合同认可。

本例用真实已有普通Bind库存文件筛选程序（V86）及原本独立合成11例策略、V87有界属性template，现独立建立新真实Store后分别使用有限输入和新CSV/新minimum，旧11例原Gate、真实原生及独立属性均验证。旧脚本不改，源与策略不重复成为第二程序真值。

## 安装边界与复验

仅将 `source/project_file_recipe.py` 及精确两处CLI注册/dispatch hunk合入当前活动CLI（修订root当前文件，而不是覆盖冻结旧CLI）。原V87精确工具依赖安装在 `bind-v87-property-file/source/{approved_file.py,csv_contract.py,property_file.py}`；这些文件必须完整匹配原固定SHA和活动pack manifest。没有任意插件路径选择。原 `project` 命令回归保留。

`fixtures` 中完整独立合成配方（recipe引用app/lock/原policy/template/本地精确库）。用户只用上述CLI，无需手动拼JSON参数。真实验证脚本 `verify.py` 只在独立新目录本地演示；此样例的独立规则摘要由测试owner批准，不替用户批准生产业务。现有V86旧窗口的历史pin用于回归；其实际DB不作为本例新工程的authority。测试overlay基于精确物理V63，实际V44 native kit必要历史资源只复制可验证字节；普通CLI、原Gate、FLAT Project真实执行。原V63冻结历史未修改。
