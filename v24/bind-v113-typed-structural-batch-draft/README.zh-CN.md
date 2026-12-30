# 在一个固定版本中组合多个带类型的结构改动（只读草案）

先在原普通 `--edit-graph` Graph 工程中取得已接受的当前 Pin，以及原稳定 BlockID、NodeID、旧指纹和对应真实 PortID。使用新 `preview-typed-structural-batch` 将两至八个明确操作放在一个请求内；操作按给出的顺序处理，先插入保护条件，再改明确的同类型参数引用。例如：

```bash
bind preview-typed-structural-batch --workspace workspace.json --pin pin.json \
  --request-file structural-request.json --output draft.json
```

请求格式 `bind-typed-structural-batch-request-v1` 包含 `program`（完整原当前 Pin）和 `edits`（原 `standard_statement_insert_v1`、`standard_replace_leaf_v1` 精确字段）。限定每个原函数入口一个有限 typed integer 比较保护块（可嵌套第二条件），直接返回同宽签名参数；替换只允许明确的同一函数所有者、同宽同符号现有参数引用，不接受任意局部/闭包/动态/宿主操作。重复、错锚、错宽、过期Pin和隐含操作拒绝。现存原普通编辑、运行、提交皆不改变。

草案只组合原稳定语句插入和叶替换的纯规划操作，期间不写工作区、不发布中间改动。最终对完整候选调用原实际 checker/独立 IR，并复核原调用目标、参数求值顺序、未选择的原节点及定义、PortID、旧NodeID和显式词法控制事实。新草案文件中含完整候选源和身份注册表、原Pin/请求及实际检查收据。新输出不得覆盖或落在安装根。它没有权威审批，不运行业务 Gate，不是已接受新版本，也不能直接提交到旧政策。若独立期望变化，需要用户另行明确规则与原合法接受路径；不能修改原批准或半更新。现有旧工作区和历史保留。

私有真实大软件试验（233个定义、15863旧稳定节点、341端口）：四项候选改动一次完成，全部旧身份保留、新增30节点、原完整逆向源及词法控制/调用顺序证据成立。实际独立新规则192输入，完整候选 source/独立 checked IR 各运行192次、值与步骤全一致（未接受新业务规则、未创建新候选 Store；旧独立12项试验 Gate 已接受的旧工作区不变）。这不是当前一般类型编辑、全部1979样例本轮复验、原生速度、窗口绘制或生产批准。
