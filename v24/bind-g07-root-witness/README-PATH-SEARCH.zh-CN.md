# 有限根输入路径预测：选择后实际验证，而不是遍历全部

同一个旧 Bind 图，用户显式列出有限候选根输入和独立业务期望，工具结合之前实际根→局部激活轨迹与独立 checked 局部模型，自动选择一个有新颖性的测试输入，随后走已验证的 root-witness.py --test-only，实际执行完整根 Source 和独立 checked IR。自动选择、预测、观察是三个不同步骤；预测不产生批准，不修改原规则或图。

限制：最多 8 个明确根输入；选中的局部纯同步标量闭包必须与既有独立 schema1 检查模型 exact normalized 相同，并且实际 checked IR 的局部条件直接读取一项 Bool 端口，两条分支分别只有直接调用后正常结束。显式 root→local 参数映射是待验证的假设，必须与既有完整实际根局部激活一致；不是证明其他根输入一定可达。结合已有实际局部输入和用户指定的根上下文端口，优先选择未观察过的「根上下文+已知分支」组合、其次新局部输入、再其次预计来源冲突。这一限定仅支持已知 model class，不能冒充任意 schema5 符号求解或新的完整局部分支。

## 操作

与 `root-witness.py` 放在同一可信源码目录，复用已有经核验的 `schema5-observe.py`。准备旧项目当前精确 Pin、当前实际 checked IR、同一旧 Pin 先前实际局部和 test-only 根报告、独立 schema1 模型报告及 exact normalized closure 对照报告。所有外部报告用经核验 SHA-256 明确绑定，工具会校验当前 Pin、原 policy/DB/WAL 身份、模型与 checked IR 一致性，以及先前实际根的映射假设。不变更这些输入。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B path-search.py \
  --helper /absolute/root-witness.py --helper-sha256 <trusted-helper-sha> \
  --bind /absolute/trusted/bind --bind-sha256 <trusted-cli-sha> \
  --core /absolute/attested/bind-core --core-sha256 <trusted-core-sha> \
  --locator /absolute/project/locator.json --pin /absolute/project/pin.json \
  --intent /absolute/example/predict-root-intent.json --intent-sha256 <raw-sha> \
  --prior-local /absolute/old-local-report.json --prior-local-sha256 <raw-sha> \
  --prior-root /absolute/old-test-only-root-report.json --prior-root-sha256 <raw-sha> \
  --checked-ir /absolute/checked-ir.json --checked-ir-sha256 <raw-sha> \
  --local-model /absolute/detached-schema1-search.json --local-model-sha256 <raw-sha> \
  --closure /absolute/closure-comparison.json --closure-sha256 <raw-sha> \
  --output /absolute/new-evidence
```

实例为先前六模块采购报价旧图，独立目标要求实时和缓存分别走正确来源。候选域 account 1/2 × unit_price 1/4 × live false/true，其他参数固定，八个根输入均有完整独立目标。旧根报告实际观察 account=1、价格3/6、真假两个分支；旧局部报告及独立模型表明两种局部分支均已观察，不应宣称出现全新局部分支。

实际自动选择 search_04（account=2、unit_price=1、live=false），因为 account=2/false 组合和局部 (1,false) 均未观察，checked IR 预测该路径会调用 verified_price。原 test-only 真实完整 Source/IR 一对验证：报价2正确，局部参数与分支精确匹配，实际调用 verified_price 而独立业务目标要求 cached_price，报告 OBSERVED_CONFLICT。原图 DB/WAL/locator/Pin/policy 不变，七个未执行候选仍 UNKNOWN；仅执行一对根测试而非八对，不意味着更优的墙钟时间或比任意其他选择策略更好，本例其他候选也可能发现冲突。

将 trace-limit 改为 1，实际测试的轨迹不完整，预测不能确认，报告 UNKNOWN；错误独立模型 SHA 拒绝，不执行。这个入口只提供有限选择和真实观察，不自动接受修复，不证明任意根输入、安全性、完整覆盖或全域不可达。
