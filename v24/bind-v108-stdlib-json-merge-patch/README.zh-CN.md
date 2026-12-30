# JSON Merge Patch：纯配置覆盖

普通库 `Bind.JSON.MergePatch@1::apply(target_text,patch_text)` 使用现有严格 JSON 解析器和编码器，返回一个有类型的 Result。成功是合并后的规范 JSON 文本和实际遍历的 patch 成员数；失败包含 kind / depth / member。不是文件操作，不读取宿主、环境、网络，也不会实际部署配置。

语义：RFC7396 的有界 JSON 文本子集。对象 patch 只覆盖声明字段；其他值保留；对象内 null 删除已有字段（不存在则无操作），数组整个替换，不合并索引；非对象 patch 整个替换目标，根 null 可作为真实值。目标不是对象而 patch 是对象时从空对象开始。原 JSON 严格解析拒绝重复键、浮点、超出有符号64位整数等，不声称完整 RFC JSON 数值域。输入各≤16,384 UTF-8 字节，输出规范 JSON≤16,384字节。从深度1开始的递归 patch 对象遍历最大16层（数组作为整体值，不遍历其内部；原解析器仍有自己的限制），全局遍历成员≤256。按原 record.keys 规范键序处理；边界失败不提供部分合并结果。错误顺序：目标长度、patch 长度、目标解析、patch 解析、合并深度/成员、输出长度。无完整用户业务验证、JSON Patch、URI 路径或文件更新。
  
示例 `Example.ServiceConfigMergeReview@1` 组合新 MergePatch 和旧 JSON.Pointer：先在值中合并，再用固定五个路径展示 host/port/enabled/storage mode/首个 feature 的值或明确逐项错误。删除端口时显示 missing_field，不默认替换，不推测实际业务。附带合成 64 模块配置，模块数据保持而 service/storage/features 修改，独立 Python 参考计算所有给定期望，不是批准规则。没有权限或真实部署。

当前未正式安装的开发候选需用显式现有库目录（包括原精确 Schema@1 / Std@9 / Pointer@1 和本库）及附带 lock，通过实际 `bind check --package ... --package-entry review --library-dir ... --library-lock examples/review.lock.json` 和 `bind run` 同参数加 `--args-file examples/example.args.json`。正式 catalog 实际纳入之后，可由普通 `bind project library find 'JSON.MergePatch'`、`inspect ... --export apply`、`plan ... --entry apply` 发现，并对本示例按现有 `project library prepare --package ... --entry review --args-file ... --directory NEW`、`project library run --directory NEW` 创建 detached 练习；此段是待正式复验的普通工作流，不是已经批准项目。实际开发候选 source/独立 IR 40直接 + 9组合，值与步数一致。未宣称原生或完整业务批准。
