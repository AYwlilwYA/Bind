# 同一张程序图：多调用方签名小提交怎样协作

例如将私有函数 `add(a,b)` 变为 `add(a,a1,b)`。不是全局文本替换，而是一次涉及原定义、选中的函数体叶节点和**全部实际静态调用点**的结构事务。新参数在每个调用点的值必须明确选择，不能由 AI 随意猜默认值。

先按[第一课](../../LEARN.zh-CN.md)、[图编辑](../bind-graph-guide/README.zh-CN.md)及[原逐调用点签名迁移](../bind-v174-explicit-site-signature/README.zh-CN.md)取得真实项目、原 refs、原 affected、原 signature-draft、显式绑定请求及原 preview。当前辅助工具仅适用于自己可信的已核验 Linux source-local 工具和工程。

## 其他人已提交时，先查完整足迹

从真实成功接受回执取得新 head Pin，保留旧 Pin、旧 draft、旧 refs/affected、旧请求及旧 preview。BIND 与 BIND_SHA 应来自同一份自行核验的可信 tool-info；绝不从外部请求或预览里读取可执行文件路径。

```bash
export PYTHONDONTWRITEBYTECODE=1
python3 -B v24/bind-signature-reproposal-guide/signature-reproposal-guide.py \
  --bind "$BIND" --bind-sha256 "$BIND_SHA" --locator "$LOCATOR" \
  --base-pin "$OLD_PIN" --head-pin "$ACTUAL_HEAD_PIN" \
  --request-file original-signature.json --prior-preview original-preview.json \
  --prior-draft original-draft.json --prior-refs original-refs.json \
  --prior-affected original-affected.json
```

原 affected 请求形状是：

```json
{"relation":"standard-affected-definitions","targets":[{"definition_id":"App.Local@1::add"}]}
```

实际 DefID 来自原图查询。工具仅调用当前 Pin 的原 `standard-signature-draft`、`standard-refs` 和 `standard-affected-definitions`，核对旧请求与旧资料一致，然后比对完整静态足迹：原定义与函数体叶指纹、所有 call NodeID/SHA、原参数求值边、可选实际同型形参 PortID、静态反向依赖及原规则范围。全局索引统计量不是此足迹，不拿它推断业务无关性。

- 成功：`suggestion: obtain_new_signature_draft_and_explicitly_review_every_binding`。只是观察到同一份静态足迹，**旧请求仍不可复用**（`old_request_reusable:false`，draft SHA 绑定旧版本）。
- 拒绝：任意调用改变、丢失、新增、原指纹/类型/调用关系变化、原查询不确认 head 或历史资料与原请求不一致时返回 E_SIGNATURE_CONFLICT。可能给出变动的调用 NodeID，但不会替换指纹或重写旧请求。

无论建议成功还是失败，工具都没有执行 preview、接受、提交或修改任何原文件。它不验证历史资料的来源真实性，不赋予权限，不证明业务等价或今后 head 不变。输入文件限定可信绝对路径、单链接普通文件，前后检查身份与字节；原 CLI 仍自行打开其可信路径，不是恶意文件系统隔离器。

## 真正迁移仍要用原工具

按原教程再次查询当前 head 的真实 draft，重新阅读每个真实调用点的可选来源，再由开发者明确填写全部绑定。例如本次三模块合成项目：

| 私有调用方 | a1 的明确输入 |
|---|---|
| quantity_total | 调用方实际 i64 q 形参 PortID |
| constant_total | 常量 i64 1 |
| dispatch | 调用方实际 i64 q 形参 PortID |

当前真实草案会给 PortID，不硬编码其他工程的 ID。旧请求不改；另建新请求，独立审查业务意图后原 preview。只有再明确执行原 commit、完整原 Gate/CAS 通过且发布新 Pin，才承认图已更新。

本工具只支持已有 `standard_signature_add_v1` 的精确私有 i64 参数插入、带明确原选中函数体叶、1–256 个完全静态实际调用及同型显式常量/未重绑定caller formal映射。不支持动态调用、其他语言 ABI、一般签名迁移、自动默认值或新 profile。


## 实际三模块协作验证

独立合成项目有 maths、orders、app 三模块及真实锁定纯值库，原五条独立规则初始全部通过。add 的三个实际调用跨 orders/app 两模块，原 affected 返回 5 个定义、6 条静态调用边以及原五条规则的潜在范围。

1. r1 同时产生三份实际预览：add 参数签名迁移 S、独立 delivery 比较符 D（< 改成 <=）、涉及 add 一个实际调用内部参数的 E（q+0 改成 0+q）。原图不变。
2. D 明确接受，完整原 Gate 5/5 真正提交 r2；独立边界 q100,b1 从 209 改为 204。本助手实际核对 S 在 r2 的完整足迹都不变，只建议重新取得草案、明确每个绑定。旧 r1 Pin 提交及带真实 r2 Pin 的旧签名草案预览都被原工具 E_STALE 拒绝。
3. E 的目标在 r2 确认不变，另行原 preview 并明确接受，完整原 Gate 5/5 真正提交 r3；原独立运行结果不变。但 add 对应 quantity_total 的实际调用指纹已经改变。本助手对旧 S 明确拒绝，指出恰好该调用 NodeID；原 r3 旧签名请求预览也 E_STALE，不替换原指纹。
4. 在真实 r3 重新查询完整 refs、affected、draft，逐个明确选择上表来源，产生**新**请求。错误 Bool→i64 新绑定的原 preview 被 E_TYPE 拒绝，正确候选实际 preview 后明确接受，完整原 Gate 5/5 真正提交 r4。
5. r4 实际查询 add 端口顺序 [a,a1,b]，原 a/b PortID、三个原调用 NodeID、原参数求值顺序逐项保持；每个调用仅新增一个实参节点，新增 PortID 对应原选中函数体叶稳定 NodeID。最终受影响定义/边和原完整 Gate 范围保持。保存图真实运行 q100,b1=204，q7,b4=27，q-2,b4=9，非法输入=-1，与独立期望一致。

三个真实接受版本的全部原规则编号、输入与独立期望相同。没有改旧 Pin、旧请求去“让测试通过”。这不是任意程序的等价证明，而是上述明确合成意图及有限规则/运行结果。

最终源码的两条建议分支（r2 静态足迹一致的只读建议、r3 单一调用指纹 N56 变化的冲突拒绝）又在第二个独立新建的同样三模块项目上复验。该复验只到原 D/E 接受后的 r3，没有再提交签名；前述真正签名迁移与最终运行来自第一个完整项目。
