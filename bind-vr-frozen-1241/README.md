# Bind VR
AI-native语言的统一Python参考运行时（2026-12-28冻结）。这不是Python业务源码，程序由Bind JSON结构表示。

先看 RESULT.md（最终验收）、DESIGN.md（设计）、SEMANTICS.md（精确定义）、TASKBOOK.md（验收目标）。技术细节：RUNTIME、MEMORY、CONCURRENCY、VERSIONING、DURABILITY、BENCHMARK。实际复现无第三方Python包依赖，Linux/Python3已验证。

```sh
python3 -m runtime.cli check examples/integrated_vr.json
python3 -m runtime.cli run examples/legacy_closures.json
python3 -m unittest discover -s tests -v
python3 -m experiments.composite_oracle --tasks 10000 --workers 8 --output RESULT-rerun.json
python3 experiments/dynamic_pressure.py
```
原始V2版本仅作为历史基线；VR新图统一由runtime/engine.py执行。ROOT前缀日志是独立冻结验收，SOURCE-SHA256.txt固定核心/测试源码。未宣称原生编译器、生产级分布式一致性、视觉编辑器或任意活跃栈透明恢复。
