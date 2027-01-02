# 一个只读入口：自动反推根参数

这是已有两个有限求解器的统一请求/报告接口，不是新编译器、运行时或正式已注册的 bindlang 子命令。它不自己推断业务目标、不执行或提交图。

**如果你已经有真实当前图，优先使用[自动生成请求的一条命令](GRAPH-PREDICT.zh-CN.md)。** 以下是独立接口契约，供工具集成和审计。

## 从实际图使用

先用可信原工具对目前接受的 ProgramPin 执行 source-local flow 的只读静态目录查询，得到实际 checked-ir.json、independent-check-ir.stdout 与 catalog 回执；再用同一 Pin 的 source-local query node-list 获取选中根条件语句的 NodeID 和当前 node_sha。不要使用旧快照冒充现 head。本工具检查这些证据相互一致和固定 SHA，不替代原工具的即时 head 查询。

按下面统一 JSON 形状填实际值，保存 request.json。path 为绝对路径；sha256 为真实文件摘要。仅允许原 solver 精确源码。

    {
      "schema": "bind-root-prediction-v1",
      "target": {
        "kind": "stable_graph_node",
        "definition_id": "实际根DefID",
        "node_id": "实际条件语句NodeID",
        "node_sha256": "真实node_sha",
        "condition": true
      },
      "program": 当前原工具完整ProgramPin对象,
      "root_domain": 明确的全部根参数类型及有限域对象,
      "max_control_paths": 4,
      "strategy": "auto",
      "evidence": {
        "ir": {"path":"...","sha256":"..."},
        "independent_receipt": {"path":"...","sha256":"..."},
        "catalog": {"path":"...","sha256":"..."},
        "nodes": {"path":"...","sha256":"..."}
      },
      "solvers": {
        "unique_root_call": {"path":".../root-invert.py","sha256":"..."},
        "bounded_paths": {"path":".../path-invert.py","sha256":"..."}
      }
    }

整数域示例 {"type":"i64","min":-100,"max":100}，Bool 域 {"type":"bool","allowed":[false,true]}，单路径求解器短文本须固定 {"type":"text","value":"19"}。不得省略根参数。上述含示意占位，不能照抄成有效 JSON。

    python3 -B predict.py --request /absolute/request.json       --request-sha256 REQUEST_SHA --output /absolute/new-evidence

原 root-invert.py SHA 300ad5075f7b85ba05320a3e9574b4f96b01f621a330fc5c910e9b7043ca437d；原 path-invert.py SHA 96e0dcef94a749a0465279cb582899b3cbc7f5009ecca9a094d5c2c63e6f45d2。代码及求解语义不改。auto 对实际图先使用单路径跨调用求解，如果它明确因为多个结构前驱而拒绝，则把同一个选中目标转交有限多路径 solver，不换目标或指纹；不支持的调用/数据依然 UNKNOWN。可显式指定 unique_root_call 或 bounded_paths。多路径 solver 当前不是通用调用求解器。

纯 detached schema5 测试源没有稳定图身份；同一契约此时 target.kind=detached_checked_path，使用实际 definition_id/source_path/condition，program=null，evidence 仅有 ir 与 independent_receipt，auto 走 bounded_paths。报告真实 node_id/node_sha256=null，绝不伪造图 NodeID/Pin。

## 读结果

新证据目录保存两套原 solver 的完整 stdout/stderr、派生请求，以及报告中各自的文件 SHA；可逐字审计。所有 witness 标记 PREDICTED_NOT_EXECUTED，尚须进行真实独立 Source/IR 测试、与外部独立目标比较。

UNKNOWN 原因区分 NO_WITNESS_IN_SUPPLIED_DOMAIN / CONTROL_PATH_LIMIT / UNSUPPORTED_IR / UNSUPPORTED_CALL_SCOPE / IDENTITY_OR_SCOPE_REFUSED 等。有限域无见证不代表全不可达。有可行见证同时还有未知路径时标记 PARTIAL_PREDICTION。错误不自动补业务批准或扩大权限。

实际统一接口已在现有真实 G06 图上重新原只读查询同一 N60 指纹，单路径候选与无域拒绝，以及独立短路图 true/false 多路径、超预算拒绝共五个原 solver stdout 全逐字等于先前真实求解结果。错误 stable node 指纹被阻断、solver 不启动。旧图 DB/WAL/locator/Pin/policy 真实 SHA 不变。前次实际执行原证据分别有单路径 1 对 Source/IR、多路径 5 对 Source/IR；本接口不重复执行、不冒领新运行证据。没有任何自动批准或写入。
