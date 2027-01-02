# C↔Bind：固定数组扫描、库存更新与提前退出

**源码增量，不是正式安装包。** 继 [结构体和固定数组部分初始化](../bind-v167-c-partial-initializers/C-ROUNDTRIP.zh-CN.md) 后，此次补的是数据处理工程中常见的组合：结构体里的固定数组，加有界循环、动态下标、跨文件调用及 `break`。

此前普通 C 结构化转换已经支持纯标量控制流（for/while/do、break/continue），而结构体数组的另一条转换入口只有赋值、if、return。这两个能力此前没有在该数组入口合起来。现在实际使用原 GCC 预处理、成熟 AST 及独立 libclang 声明/调用/字段和 For/Break 核对来补上，不新增核心原语或新的语言 profile。

## 1. 一个实际库存例子

[examples/](examples/) 里是一份头文件及三个自编写的 C 编译单元。扫描函数从初始数组开始，逐个更新，遇到业务停止条件则提前结束，最后由另一文件计算报价：

```c
for (i=0L; i<8L; ++i) {
    if (i>=stop)           { break; }
    if (s->rows[i]<0L)     { break; }
    if (s->rows[i]==8L)    { break; }
    s->rows[i]=s->rows[i]+delta;
    total=total+s->rows[i];
}
s->matched=i;
```

这是原 C 真实循环，不是展开 8 份代码。导入为现有 Bind `activate keep` 和当次共享 record/list 状态的更新，保留提前退出，跨文件借用已初始化对象仍采用已存在的逻辑对象标签。独立 clang AST 实际核对这一函数的 For、三个 Break 以及真实字段/调用身份。无任意机器内存地址、外部原生 ABI 或额外宿主许可。

已支持的窄范围：

- 已初始化的可变 signed-long 局部索引，从 0 开始，固定正上界不超过 64；实际访问的数组容量必须覆盖该上界。
- 每轮恰好加 1（`++i`、`i++` 或 `i=i+1L`），循环体不能改索引，不能声明新的循环局部变量或嵌套循环。
- 显式复合体内允许原有赋值、固定结构体字段及数组访问、已知借用调用、if、return 和最近循环的终止 break。
- 此入口仍拒绝 `continue`、可变步长、任意动态上界、越界证明不足、任意指针、无根据的机器地址或有副作用外部接口；不是任意 C 数组/循环转换。

## 2. 导入真实 C

实际测试分离两个工具：`TRANSLATE_BIND` 为精确独立的 C 转换候选，`AUTH_BIND` 为实际已安装的 V169 普通图工具。公开本机学习版不自动具备这条转换入口。只下载源码增量文件不是完整安装。

```sh
TRANSLATE_BIND=/path/to/exact-reviewed-c-adapter/bind
AUTH_BIND=/path/to/genuine-installed-toolkit/bind
EXAMPLE=/path/to/Bind/v24/bind-v176-c-array-scan/examples
mkdir my-stock-scan && cd my-stock-scan

"$TRANSLATE_BIND" translate-language --from c --to bind \
  --standard bind-0.1 --profile c-lp64-embedded-array-project \
  --source-dialect c11 --source-abi lp64-signed-char \
  --source "$EXAMPLE/project.json" --target-package App.StockScan \
  --target-version 1 --output original.bind.json
```

导入得到图和来源记录，不批准业务。请审核七条有限、独立的 [baseline.rules.json](examples/baseline.rules.json) 规则后建立自己真正的工作区：

```sh
"$AUTH_BIND" project plan --source original.bind.json \
  --policy "$EXAMPLE/baseline.rules.json"

# 手动填入你已审核的 plan 返回 policy_sha256。
REVIEWED_SHA=填写你审核过的规则哈希
"$AUTH_BIND" project start --source original.bind.json \
  --policy "$EXAMPLE/baseline.rules.json" \
  --approved-spec-sha256 "$REVIEWED_SHA" --edit-graph
```

真实原工具将三个 C 单元映射为三个包的定义，而不是假装一个文件就是整张图。

## 3. 用稳定节点修改业务值

需求改变：扫描停止标记由 8 改为 9，原七条业务规则不变。

当前已安装 V169 的快捷 `standard-find-expression` 对该未锁多包图真实返回 `E_SCOPE`。不要伪造包拥有权或绕过限制；现有正规的普通多包 API 足够：先查询目标函数的局部结构，再查询稳定节点列表。

```sh
DEF='App.StockScan.scan@1::scan'
"$AUTH_BIND" query --standard bind-0.1 --workspace workspace.json \
  --pin pin.json --request '{"relation":"standard-definition","definition_id":"App.StockScan.scan@1::scan","max_bytes":65536}' > definition.json

"$AUTH_BIND" query --standard bind-0.1 --workspace workspace.json \
  --pin pin.json --request '{"relation":"node-list","definition_id":"App.StockScan.scan@1::scan","cursor":0,"max_bytes":65536}' > nodes.json
```

本例节点列表只有一页；更大程序按 `next_cursor` 继续查询。下面从当前局部源对象定位唯一 eq 的右操作数，通过真实列表取得稳定节点 ID，而不是把同值的循环上界 8 误改掉。

```sh
python3 - <<'PY'
import json
d=json.load(open("definition.json"))
ns=json.load(open("nodes.json"))
assert d["ok"] and ns["ok"] and d["program"]==ns["program"]
hits=[]
def walk(x,p):
    if isinstance(x,dict):
        if x.get("op")=="prim" and x.get("name")=="eq":
            hits.append((x,p))
        for k,v in x.items(): walk(v,p+[k])
    elif isinstance(x,list):
        for i,v in enumerate(x): walk(v,p+[i])
walk(d["source_object"],[])
assert len(hits)==1
x,p=hits[0]
assert x["args"][1]=={"op":"const","value":8}
nodes=[n for n in ns["nodes"] if n["path"]==p+["args",1]]
assert len(nodes)==1
n=nodes[0]
with open("node-query.json","x") as w:
    json.dump({"relation":"node","node_id":n["node_id"]},w)
PY
"$AUTH_BIND" query --standard bind-0.1 --workspace workspace.json \
  --pin pin.json --request-file node-query.json > node.json

python3 - <<'PY'
import json
d=json.load(open("node.json"));n=d["node"]
assert d["ok"] and n["value"]=={"op":"const","value":8}
with open("edit.json","x") as w:
    json.dump({"op":"standard_replace_leaf_v1","node_id":n["node_id"],
               "old_node_sha":n["node_sha"],
               "value":{"op":"const","value":9}},w)
PY
"$AUTH_BIND" project preview --pin pin.json --request-file edit.json > preview.json
```

预览不代表业务通过。确认新业务需求后，再提交并保存新版本票据。

```sh
TOKEN=$(python3 -c 'import json;print(json.load(open("preview.json"))["preview"]["preview_token"])')
"$AUTH_BIND" project commit --pin pin.json --request-file edit.json \
  --preview-token "$TOKEN" --next-pin pin2.json
"$AUTH_BIND" project snapshot-source --pin pin2.json --output current.bind.json
```

实际错误 8→2 被原独立 Gate 拒绝，无新 Pin，数据库不变。8→9 则通过原七条规则，真实 r2 保留稳定节点 ID。因为原规则没有覆盖所有停止条件，还要用独立数据检查新需求，不只看 Gate。

## 4. 反向生成 C，再独立导入

```sh
MAP_SHA=$(python3 - <<'PY'
import json,hashlib
x=json.load(open("original.bind.json.origin.json"))
print(hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest())
PY
)
"$TRANSLATE_BIND" translate-language --from bind --to c \
  --standard bind-0.1 --profile c-lp64-embedded-array-project \
  --source-dialect c11 --source-abi lp64-signed-char \
  --source current.bind.json --standard-base-source original.bind.json \
  --identity-map original.bind.json.origin.json --expect-map-sha256 "$MAP_SHA" \
  --output reversed
```

实际两版自然反向 C 都经过原 GCC 实际编译/链接、新 Clang AST 导入、完整 canonical 图比较，精确一致。反向重建保留原固定循环边界和 +1 次序，不拷贝原函数体。源程序编辑不覆盖原输入。

## 5. 实际验证

- 原 GCC 合法三编译单元，旧 V169 数组适配器真实拒绝 For。新版导入成功；旧的 V167 部分初始化图及来源记录逐字节不变。
- 两版各 36 个独立定义域输入。原始 C 和两版反向 C 都使用真实 GCC 普通/UBSan 路径验证，216 个实际业务数值；两版 Bind 源/独立 IR 144 次运行一致。16 个目标数值如预期发生变化。
- 额外独立完整状态验证：原始 C + 两版反向 C 的真实 GCC/UBSan 108 个完整返回和对象观测；Bind 两版源/独立 IR 144 个完整状态结果。每例核对返回总和、matched、debt、全部 8 个数组元素，而不是只比较最终报价。
- 原 Gate 七条、真实拒绝错误修改、真正小提交。原多包快捷 finder 的此次真实拒绝保留，随后采用既有标准定义/节点查询完成修改。
- 四种仍超范围但 GCC 语法合法的循环真实拒绝：超容量上界、步长 +2、循环体修改索引、continue。选中的 signed-long 溢出在 Bind 源/IR 两版均明确拒绝（4 次）；未把该 C 未定义行为交给 C 运行。

以上是有限可复验结果，不是完整 C、跨平台、物理指针 ABI 或全 Linux 内核转换证明。源码增量仅改变原数组适配器的 AST 控制、反向和实际 Clang 站点核对及依赖指纹，原核心和业务权限不变。
