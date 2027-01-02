# 由目标分支反推根输入（有限 Checked IR 实验）

这不是穷举输入、让 AI 猜测试数据，也不是完整符号求解器。指定当前图的一个真实根分支与明确有限输入域，利用原编译器 checked schema5 IR、实际稳定节点/调用锚识别唯一前驱路径，内联有限纯标量返回表达式，逆向约束根参数区间。输出是待验证见证，不是通过证明或新的业务批准。

当前支持根函数唯一结构路径、前向无环控制、直接 app-owned 标量返回函数、exact Bool formal/not 与 i64 formal 对常量比较（eq/ne/lt/le/gt/ge），包括真实调用的形参槽及求值边顺序。要求每个根参数都有独立声明的有限类型域：i64 闭区间、明确 Bool 可取值、固定短文本。对多个路径、循环、锁定/动态调用、复杂表达式、无可行域或缺字段，输出 UNKNOWN，绝不代替实际执行。

## 使用步骤

通过现有受信任的原 source-local CLI，对自己的已接受纯锁定图执行 flow（无参考）得到真实当前静态 catalog、checked IR 及原独立 checker。再以同一个当前 Pin 查询目标根的 node-list，获得实际稳定 statement NodeID。输入目标中的 NodeID 必须来自本次真实查询，不从例子照搬。

独立目标文件形状：

    {
      "schema": "bind-root-inverse-domain-v1",
      "definition": "实际根DefID",
      "branch_node_id": "实际选中条件语句NodeID",
      "branch_condition": true,
      "root_domain": {
        "some_integer": {"type":"i64","min":-100,"max":100},
        "some_flag": {"type":"bool","allowed":[false,true]},
        "some_text": {"type":"text","value":"19"}
      }
    }

root_domain 必须明确包含实际根全部参数，不能缺失。对每份原实际证据与独立目标提供准确的 SHA：

    python3 -B root-invert.py \
      --ir /absolute/checked-ir.json --ir-sha256 SHA \
      --catalog /absolute/catalog.json --catalog-sha256 SHA \
      --nodes /absolute/node-list.json --nodes-sha256 SHA \
      --goal /absolute/goal.json --goal-sha256 SHA

只输出预测的约束、稳定调用绑定、缩窄域、一个候选根输入。工具本身不运行 Core、不修改图、不访问或批准 policy。必须沿真实原只读 Test-only Source/独立 IR 路径执行候选，按原完整生命周期检查实际分支与调用顺序。数值与独立业务目标均匹配才可称相应有限见证 MATCH；这是测试而不是替代原 Gate，也不自动提交或扩充批准规则。

## 实际有限示例

使用公开六模块合成订单错误图。选择真实审计拒绝条件（本次 stable N60，checked PC23）。独立输入范围分别是 stock/account/audit -100..100，unit_price 11..31，Bool 任意，quantity_text 固定为 "19"。理论根输入域 341,065,242 个元素。

算法真实沿三个稳定应用调用 N35/N38/N41 的形参边取得条件，自动反推：

- stock_level >= 0
- account_level >= 1
- audit_level < 2

没有枚举任何候选输入，挑出区间内一个新见证 stock=0、account=1、audit=-100、live=false、price=11、quantity_text="19"。该完整根输入不等于提供的13个此前已观察/原批准输入；不是此前从未出现的分支边。不声称遍历过整个341M域。

真实原 Source 和独立 checked IR 各执行一次，完整事件及生命周期一致：PC11 false→15，PC17 false→21，PC23 true→24；结果 -30，独立审计拒绝目标也要求 -30。原独立业务角色 stock/account/audit 各一次，parse/choose/total/cached/verified 均零，两个明确顺序约束 MATCH。原 Gate 未新增这个输入、原五份 DB/WAL/locator/Pin/policy SHA 不变。

真实负对照：把 account 的独立域限定至 -100..0，反推无可行域，UNKNOWN，不执行；选择越过锁定字符串解析库的后续数量比较，反解未支持，UNKNOWN，不执行。不能把这两个负例或其他未运行输入计作通过。
