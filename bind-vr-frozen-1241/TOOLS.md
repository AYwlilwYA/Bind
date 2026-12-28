# VR 工具链入口

在 `bind-vr/` 根目录，依赖 Python 标准库。所有命令使用同一 checker / Engine / VersionStore；图以 JSON 传输，不以 CLI 的摘要替代事实源。

```sh
python -m runtime.cli check examples/legacy_closures.json
python -m runtime.cli map examples/legacy_combined.json
python -m runtime.cli run examples/legacy_closures.json
python -m runtime.cli run examples/legacy_scan.json --args '{"input":[["skip",{"fault":"ignored"}],["found"]]}'
```

参数为稳定端口 ID 对应 JSON 值。用户可给本地模拟注入共享数据格和外部根事件；不会访问真实网络或支付。

```sh
python -m runtime.cli run examples/composite_tasks.json \
  --args '{"ids":[1,2,3],"initial":10,"counter":"count","workers":2,"pending":4,"cancel_mod":0,"append_event":true}' \
  --cells '{"count":0}' --post '[{"event":"append","value":[4,5],"delay":1}]'
```

## 唯一结构编辑：bind

示例把同一个共享闭包样例中的 Set 实参从20改为30：

```sh
python -m runtime.cli bind examples/legacy_closures.json \
  --path '["defs","Demo","body",4,"value","args",0,"value","value"]' \
  --value 30 --output /tmp/closure-edit.json
python -m runtime.cli run /tmp/closure-edit.json
python -m runtime.cli bind /tmp/closure-edit.json \
  --path '["defs","Demo","body",4,"value","args",0,"value","value"]' \
  --value null --output /tmp/closure-unbound.json
python -m runtime.cli run /tmp/closure-unbound.json
```

每个输出是完整 VersionStore export envelope：包括base、local overrides、resolved graph和校验摘要。跨进程restore后，null解除本地覆盖而恢复共享原始值；不是把JSON null当成可执行缺失连接。原始输入及已有目标文件不覆盖。可提供 `--expect-version` / `--expect-hash` 校验输入。该文件保存一个版本的运输信息，不是多版本持久任务数据库。持久业务恢复由 `runtime.durability` 独立负责。

## 实验与限制

- `stdlib/core.json` 包含动态List.sum/map_plus/positive/append/remove及泛型Box.make/get/set的真实图定义。示例生成脚本合并同一份定义进入各图，调用按稳定DefID引用；尚未有跨项目标准库导入/链接器。
- `examples/legacy_combined.json` 组合旧闭包、扫描与stdlib。旧平面格式不直接兼容，见 LEGACY-MATRIX.md。
- `examples/integrated_vr.json` 同图包含递归闭包、动态任务、共享状态与DurableRuntime支付业务。
- `python -m experiments.composite_oracle --tasks 10000 --workers 8 --output RESULT-composite.json` 独立预期实际跑10k级图动态任务、OS线程执行同图闭包、热版本切换、真实进程退出后恢复手递的完成结果。不是将活跃线程或堆栈跨进程序列化。
- 图内spawn由协作调度器执行；真实OS多线程证据来自TaskGroup实际调用同一Engine。两类性能及结果单独报告。
- CLI run 的 `cells` 只展示这次本地运行状态，不持久化外部状态。等待没有结果时返回实际状态，不能伪称成功。返回的Ref JSON仅用于检查，不可作为可重新授权的指针。
