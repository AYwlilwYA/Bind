# V162 外部使用补充：先查看业务规则，再定位程序图

这段说明只使用当前 V162 已有命令。不要把它当成新的语言配置，也不要求你读编译器源码。始终使用已核验的真实绝对路径 "$BIND"，不是 Bash 裸 bind。

## 新工程要读的是独立业务规则，不是 140 KB 的内部运行记录

在新工程目录，建立文字草案和独立 rules.bind 后，命令：

~~~bash
"$BIND" project plan --text-source modules.bind --rules-text rules.bind \
  --text-package App.Warehouse --text-entry main --review review.json > plan-result.json
~~~

modules.bind、包名、规则文件名按自己的真实新工程填写。上面是实际四模块仓库练习的输入，不是复制已有已接受项目。它只准备候选程序图和原独立规则预检。当前还没有已接受 Pin。不要重写 review.json，不要按实际程序输出反抄规则。

完整 plan-result.json 和 review.json 保留：实际中型项目的两个文件为 143,358 字节和 142,630 字节，重复展示了大量输入。你不需要让 AI 每次都读这些内部依赖、文件身份和重复 JSON。以下小工具仅显示**同一份准确审核文件**的规则与模块，不能接受项目、不能调用编译器、不能改图。现在可在 Bash 同一个终端定义：

~~~bash
bind_review() {
python3 - "$1" <<'PY'
import hashlib,json,sys
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def fail(msg):raise SystemExit(msg)
raw=open("review.json","rb").read()
plan=json.load(open("plan-result.json"))
r=json.loads(raw)
if not plan.get("ok") or hashlib.sha256(raw).hexdigest()!=plan.get("review_sha256"):
    fail("审核文件与原实际审核令牌不一致，停止")
p=r["policy"]
if hashlib.sha256(canonical(p)).hexdigest()!=r["policy_sha256"] or any(r.get(k) is not False for k in ("approval_granted","business_accepted","workspace_created")):
    fail("不是准确的未接受审核规则，停止")
view=sys.argv[1]
cases=p["cases"]
if view=="index":
    print(json.dumps({"entry":r["entry"],"modules":r.get("module_mapping"),"review_sha256":plan["review_sha256"],"rule_count":len(cases),"status":"未接受，必须查看全部规则"},ensure_ascii=False,indent=2))
    for c in cases:
        b=canonical(c)
        if len(b)<=768:
            print(json.dumps(c,ensure_ascii=False))
        else:
            print(json.dumps({"id":c["id"],"case_bytes":len(b),"case_sha256":hashlib.sha256(b).hexdigest(),"input_fields":{k:len(v) if isinstance(v,(list,dict)) else type(v).__name__ for k,v in c["args"].items()},"input_fields_note":"容器成员数，不是业务结果","full_case_shown":False,"next":"bind_review "+c["id"]},ensure_ascii=False))
elif view=="start-command":
    print("只有已完整读完独立规则并亲自认可，才执行下面原命令；此显示不是批准。")
    print(plan["start_command"])
else:
    rows=[c for c in cases if c["id"]==view]
    if len(rows)!=1:fail("未找到唯一实际规则")
    print(json.dumps(rows[0],ensure_ascii=False,indent=2))
PY
}
bind_review index
~~~

每条小规则完整展示；大的规则明确标出未展示完整及准确规则 ID。用实际返回的 ID 查看每一条大规则，不能仅凭索引批准。例如真实仓库练习的两条大规则：

~~~bash
bind_review warehouse_multi_line
bind_review warehouse_last_missing
~~~

你要审核的是输入、实际期待结果和边界处理（例如最后一行存在缺货/版本错误时是否允许部分更新），不能只相信名字或测试数量。对 AI 同样如此：如果业务所有者没有明确提供认可的预期结果，不得自行批准。如果规则有错，改独立草案再进行新审核，不修改已生成的审核文件。

只有读完并且明确认可全部独立规则，才运行 `bind_review start-command`，检查它是原计划返回的真实完整命令；首词若是裸 bind，则替换为真实 "$BIND"，其余参数不动。这个命令仍由人决定执行。原完整 Gate 通过且新工程未被覆盖，才形成真实 accepted Pin。紧凑界面、摘要和 SHA 本身不是授权。

## 已接受程序怎样找某行语义：查一项定义，再查稳定节点

不是“找到并重写源码文件”。如果图已建立，初始 reservation.bind 只是历史草案。先通过实际标准定义查询找到你想要的 DefID：

~~~bash
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request '{"relation":"standard-definitions","max_bytes":8192}'
~~~

从实际返回的定义选准确 ID；这里真实实例为 App.Warehouse@1::reserve。其他项目不能直接套这个 ID。把实际当前 Pin 路径带入两次局部查询：

~~~bash
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request '{"relation":"standard-definition","definition_id":"App.Warehouse@1::reserve","max_bytes":65536}' > reserve-definition.json
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request '{"relation":"node-list","definition_id":"App.Warehouse@1::reserve","max_bytes":65536}' > reserve-identities.json
~~~

第一份只给选中的函数规范结构，第二份给同一函数每处节点的稳定 NodeID、路径和指纹。把两个结果按实际 path 对应起来，从规范结构匹配你明确要找的表达式，不必逐个查一百多个节点，也不是读取整项目。示例：寻找判断 new_qty < 0。下面代码只做局部查询结果的结构匹配：

~~~bash
python3 - <<'PY'
import json,hashlib
d=json.load(open("reserve-definition.json")); n=json.load(open("reserve-identities.json"))
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
if not(d["ok"] and n["ok"] and d["program"]==n["program"] and n["next_cursor"] is None and n["total"]==len(n["nodes"]) and sha(d["source_object"])==d["definition_sha256"]):
    raise SystemExit("定义或节点不是同一准确完整版本；停止")
target={"op":"prim","name":"lt","args":[{"op":"ref","id":"new_qty"},{"op":"const","value":0}]}
matches=[]
for row in n["nodes"]:
    node=d["source_object"]
    for step in row["path"]:node=node[step]
    if sha(node)!=row["node_sha"]:raise SystemExit("节点指纹不一致；停止")
    if row["kind"]=="expr" and canon(node)==canon(target):matches.append(row)
if len(matches)!=1:raise SystemExit("没有找到唯一目标，不能猜节点")
hit=matches[0]
children=[r for r in n["nodes"] if r["path"]==hit["path"]+["args",1]]
if len(children)!=1 or children[0]["node_sha"]!=sha(target["args"][1]):raise SystemExit("未找到准确右操作数")
print(json.dumps({"comparison_node":hit,"right_literal_node":children[0]},ensure_ascii=False))
PY
~~~

真实 V162 仓库 r1 执行证实：定义响应 6,955 B、节点列表响应 33,429 B（共 40,384 B）；函数有 159 个节点，其中 112 个表达式。两次局部查询得到比较 N208、右操作数 N207，真实指纹一致，没有修改原图；可选首次导航 2,577 B。这些 ID 是一次真实实例的结果，下一版必须重新查询。读图不是预览或编辑许可。特别是这里的 new_qty 是局部变量，不可仅因为找到比较节点就假设当前运算符专用编辑允许此类型。实际支持什么，接着查看对应具体节点或当前编辑能力，才做小提案。成功提交才使用新 Pin，失败保持原权威图。
