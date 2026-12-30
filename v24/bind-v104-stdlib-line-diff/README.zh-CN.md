# 普通文本行比较与精确修改预览（纯数据）
Bind.Text.LineDiff@1 无依赖；diff(old:list<text>,new:list<text>) 返回 Result<list<Keep|Delete|Insert(text)>,Error>，apply(old,edits) 返回 Result<list<text>,Error>。以完整原行文本为单位，字符大小写、空白和 Unicode 原样比较，不作规范化。最短的定义是插入和删除成本各1，保留成本0；替换由删除和插入表示。固定回溯顺序：末尾相同先 Keep，等长可选路径优先回溯删除旧行；不承诺与 Git 的 Myers、语义图差异或任意工具的显示顺序相同。支持重复行、稳定确定性结果，逻辑 DP 有界；不声称物理内存优化。

apply 完整消费原输入，每一处 Keep/Delete 都须与原相应行完全相等，错误先拒绝，无模糊定位或静默合并。如果提供同值重复行，差异仅为内容，不表示稳定图身份；结果仅表示文本修改，而不是文件或规范图发布。Insert 不会碰原磁盘。真实范围：每侧最多128行、每行512 UTF8字节、每侧总16384 UTF8字节（不含行分隔），至多256个编辑；超限和 stale 原行都返回 typed Error(kind,index,actual,limit)，index 从0开始。独立业务批准、权限、原始文件版本/图 Pin 必须仍由调用者自己的原规则管理，本函数不是这些权威。

实际合成配置审阅应用 Example.ConfigTextReview@1 只接受两份明确文本字符串，原 Bind.Std@9 text.split 按 LF 分行（CR 保留，不归一 CRLF），经新库生成脚本和准确应用，然后原 text.join 重建新文本及 Keep/Delete/Insert 计数。example.args.json 展示原 PORT=8080 对比 PORT=9000 并新增 MODE=local；输出明列变化和重建文本。它不判断改动是否业务上正确，不读取或修改真实配置文件、不执行 host。这个功能与已存在 Bind.Text.Distance 的字符距离、Bind.Merge 的键值三方合并不同，也不替代 Bind 的正式语义图编辑工具。

独立 Python 成本最短路径 DP 参考在 oracle/，不是 Bind runtime。真实 source VM / 独立 checked IR 44例（diff23、apply12、review9）结果/步数一致；真实128×128、16KiB边界、256 edits、Unicode、重复行、同值歧义确定性、旧行不一致、尾换行和 CRLF，以及64行实际配置变更和重建。当前产品先证明源/IR；原业务 Gate、新 native、用户批准以及正式目录自动发现需另行真实验证。

显式普通 package-lock/check/run 已实际使用锁。基础 LineDiff 独立无依赖；应用明确依赖旧 Std9 与本包，不改变旧 Std9。真实目录扩展完成后，普通 project library find line diff / inspect Bind.Text.LineDiff@1 --export diff / detached prepare/run 才可据实际使用。
