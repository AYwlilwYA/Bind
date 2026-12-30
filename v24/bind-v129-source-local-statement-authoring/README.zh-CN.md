# V129：本机源码工程，从修改数值进一步到新增一个条件返回

保留 Bind 0.1、原图、原执行核心、独立业务规则和原 Gate/CAS。V128 可读运行参数及旧 JSON 输入保持；原普通 locator 的单同型字面量编辑保持。新增的是用户明确选择、严格限定的源码编辑工具，不是新的语言标准、运行引擎或项目权限系统。

## 已有自己的明确接受本机源码项目

从 [源码本地构建](../bind-v115-source-local/README.md)、[文本建双库练习](../bind-v116-source-local-text/README.md) 开始，不改原批准。使用真实当前本机 locator、原已接受 Pin 和应用自身函数。此功能只接入一个顶层条件：一个实际 i64 参数等于明确 i64 值时，提前返回一个明确 i64 值；只能插到既有顶层语句之前。不是任意文本编程、宿主效果或结构编辑。

先用原 locator 查看真实函数并另存草稿：

```bash
"$BIND" project source-local text view --locator "$LOCATOR" --local-pin "$PIN" \
  --definition "$DEF" --output original.bind
```

保留全部原文字、稳定节点标记和结构；将原输出复制到全新 draft.bind，选择真实存在的顶层语句前，插入恰好两行。下例仅说明形状，必须使用原视图显示的真实参数名及端口标记，不能自己猜 PortID 或业务值：

```text
  if (实际参数及其原端口标记 == 0):
    return 0
```

不要给新行手写节点号；系统原预览派生新节点身份，所有旧文字/节点/连接保持。

若本人明确需要使用此限定工具，先为**当前原 Pin** 产生自己的新本机 authoring locator：

```bash
"$BIND" project source-local adopt-authoring \
  --locator "$LOCATOR" --local-pin "$PIN" \
  --output authoring.json --approve-statement-authoring
```

这一操作只写新的本机选择描述文件，不写原数据库、不新增或迁移独立业务批准，不换运行引擎。**authoring.json 是可信本机范围内可由本机所有者构造的普通描述文件，不是签名、密码学认证、ACL、安全访问控制或生产批准。** 不采用来自不可信第三方的描述文件，原 authority 权限边界仍由原工具维护。实际检查当前 Pin、原 locator/DB identity、原 engine/policy/lock 及精确工具 SHA；本机描述符不是新的业务权威。任何 head 变动后它失效，不能自动续用。

通过明确选择的新描述文件，而非旧普通 locator，预览新增语句：

```bash
"$BIND" project source-local text preview \
  --locator authoring.json --local-pin "$PIN" --definition "$DEF" \
  --text-file draft.bind --review new-review.json --next-pin new-pin.json --receipt compact
```

原审阅文件及 Pin 目标均必须新且不存在。预览只产生候选，尚未运行完整业务 Gate，也不接受版本。检查插入语句、实际稳定参数、候选、独立现行规则；确认想尝试后，使用预览真实返回的 commit_command（可加 --receipt compact），它包含原精确审阅身份。不手算哈希、不复制程序结果来改规则、不跳过原检查。原独立 Gate 与原 CAS 都成功才真正接受新版本；新 Pin 单独保存。如果明确已接受但 Pin 保存失败，按原恢复回执处理，不重复提交；结果不确定也先停止。

收到实际确认的新 Pin 后，可继续通过原普通 locator 读取、运行（保留 V128 的 --args-text 或旧 --args-file）。若要再插入一处，必须基于新 Pin 再明确选择限定工具。旧描述文件不能用于更高版本。原历史仍按原历史阅读路径。

## 怎样取得这个源码能力

这是在 V128 五模块投影基础上的精确累计六文件源码，不是完整安装或新核心。要执行，需原可信本机源码构建证明、原本机核心、原全部实际 CLI 源/组件和自己的已接受本机项目；在独立新源码投影的真实 CLI 同目录准备全部原完整精确组件，将本目录 cli_payload/ 六文件一起纳入（实际目录名 bind-public-cli-release-v122-next）。[实际依赖与原新身份](DEPENDENCY-SCOPE.json)。不得覆盖旧安装、伪造正式清单或把这些单文件当成完整编译器。原 V128 五模块与历史源码仍保留。V124/V127 等单独附加工具不是自动合并到这套 CLI。仅源码的真实 guide 仍只能查注册命令，不等于完成安装或业务批准。

## 实际验证：分开两轮证据

**原限定语句工具的独立 A/B/C 试验**：一个自有新合成双库 Store 先由原工具合法接受 r1/r2，各实际完整 Gate3。原 r2 明确选择作者工具，错误 guard 实际 E_VALIDATOR，未创建 r3、旧原权威不变；正确 guard 真实原 Gate3/CAS 接受 r3。原1458个稳定身份全部保留、新增7个，无旧节点退休，逆向恢复原源精确。原引擎、规则、锁和旧历史不变；旧未经修改的 V117 原读取可真实读取 r3 及 r1/r2/r3历史；旧 r2 工具描述在当前 r3 拒 E_STALE。原之前证据 Store 未改变。

**本次累计 V128+V160 六文件实际冒烟**：17个原差异段无冲突合并、原 V128 可读输入保留；实际502个活跃源码与1598个原始行核对，6/6通过。source-only guide 两个真实注册入口可查；原普通 r3 读取源与实际 Gate 相同；同一当前 r3 的旧 JSON 与新可读数据运行同一原核心，实际金额8/Ok(10)、589步、checked IR 与派生规范输入一致，文本/JSON 原字节独立。旧 r2 描述配 r3 实际 E_STALE、无审阅和新 Pin；新合成13与旧证据11原文件均保持。初次合并测试准备缺嵌套目录，执行前纠正，候选源码未改。此次累计冒烟没有新采用、Gate、编辑、CAS、Store 或 native，不能称第二次结构提交或完整安装验收。

代码原冻结 helper 第33行注释 authenticated capability 在这里仅指上述实际已核对的描述身份，不是密码学认证。保持真实测试过的源码字节，权限与安全边界以上明确说明为准。无任意语句、组合批量结构编辑、跨官方 Pin、宿主权限或通用 IDE 声明。
