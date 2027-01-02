# AI 日常局部查询：一次看清真实节点、参数、调用和业务角色

不要把整张程序图导出给模型重写。已有当前521 source-local 项目 context（含明确 current locator/Pin）时，用这个只读入口查一个真实 DefID、NodeID 或 DefID+PortID：

    PYTHONDONTWRITEBYTECODE=1 python3 -B v24/bind-intent-text/focus.py \
      --context /absolute/project-context.json --node-id N87 \
      --output /absolute/new-focus

增加前置已生成的同一 Pin 独立目标包，才能关联明确业务期望：

    PYTHONDONTWRITEBYTECODE=1 python3 -B v24/bind-intent-text/focus.py \
      --context /absolute/project-context.json --node-id N87 \
      --goal-package /absolute/studio-goal-package.json \
      --goal-package-sha256 <verified-raw-sha> --output /absolute/new-focus

查端口则使用 --definition-id ACTUAL_DEF_ID --port-id ACTUAL_PORT_ID。也可单独查 --definition-id；若同时给出 --node-id，必须是真实节点所属定义。不会把节点显示路径当作身份，不会猜测不存在的 PortID。

入口复用原 bindlang tool-info、原 graph-guide node/ports/refs/affected、原 standard-definition 关系以及目标包与当前 checked IR 对照。返回一张最多16KiB的局部卡片：真实 DefID 及指纹、NodeID/指纹与真实调用实参 PortID、端口类型、反向调用稳定身份、原静态影响和潜在 Gate case，以及实际重新验证指纹的独立目标角色/预期次数/顺序/静态约束。原始有界查询留在新结果目录；模型无需读取全图。显示条数有明确上限，不完整不冒充全量。关联独立角色不表示程序行为正确，不自动推导业务目标；静态影响不允许跳过原完整 Gate。

六模块原采购图实际：查 N87 返回 select_price、cached_price 调用、N86→port:3 price，select_price 真实两个端口，main 的 N77 反向调用，静态影响两个定义及潜在八个原 Gate case；cached/choose/verified 三个独立角色当前指纹验证。查 cached_price 的 port:3 返回真实 i64 端口、N87 调用实参和 cached 角色。错误节点归属、未知 PortID、错误独立目标摘要均拒绝；原程序 DB/WAL/locator/Pin/policy 不变。没有生成编辑或批准权限，浏览器未参与。
