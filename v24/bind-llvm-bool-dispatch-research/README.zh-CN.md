# Bool谓词：普通detached源码入口的限定候选

前一阶段已经实际证明闭合i64输入/Bool返回谓词DAG的独立O2
lowering（106次原Source/独立IR、490个机器调用、2个重叠拒绝）。
现补齐从普通source-local compile进入该独立研究分支的精确身份闭包。
**这是源候选和实际新组件测试，不是完整新CLI、正式安装或已注册525。**

原真正source-local adapter在原check/translate/check-ir、原signed
schema4 admission成功后才选择。仅含Bool返回签名时调用新独立
`llvm_local_bool_return.py`（捕获精确SHA且验证实际import路径），
新分支严格要求O2、2–8函数封闭图、全部Bool返回/有界i64输入、
无宿主/效果/暂停/原子或多退出；仅原load/LT/call/end，原完整
类型与稳定边检查仍由独立mixed admission执行。复杂情况拒绝。
原i64返回路由仍调用原 `compile_signed_i64_schema4`，原正式
`ordinary_llvm_compile.py` 与原 signed lower 文件均不改变。

新组件实际使用原ordinary helper及资源限定、真实原checked IR
和独立check-ir记录，完整捕获新/原精确lower/build/ELF/机器stack
组件，逐一完整proof指令、stable port边、原计费、优化前后验证、
机器对象SHA验证，最终新scope与契约明确Bool规范0/1输出，并
保持原状态码及可访问对齐不重叠carrier要求。实际23件组件捕获
前后逐一同一身份；生成O2机器对象完全同前一阶段实际执行验证对象
SHA af6ee53f901d78489eb5737a8c5877ef0507515350c7d86c0cfc37a9fd916248。
原真实Core生成旧i64返回DAG，select实际选择原路；原Core另生成
Bool输入、eq、原Bool图O0三控制，实际分别拒绝E_SCOPE、
E_TARGET_UNSUPPORTED、E_SCOPE。尚未物化该新526树并执行整条新
CLI；原ordinary unified524真实拒绝Bool返回，其失败保留。

## 精确新独立源码

从已验证统一524源根（aggregate e8879082…），用同目录的
`construct-closure.py`、两件新模块和独立新空工作目录：

```sh
python3 -B construct-closure.py --base /absolute/unified524/source \
 --candidate-modules /absolute/this-public-research \
 --output /absolute/external/empty-review-dir
```

它不生成完整新树，仅在内存计算并输出精确闭包/adapter补丁；新
`SOURCE-MAP.json`给出原524→新526的全部变更/文件模式：新增
两文件，修改 `local_llvm_compile.py`，按精确SHA更改其调用者
`bind` 和依赖其身份的 `studio.py`。实际新aggregate
862b6e3c142a7a10b73d7e124af7175a26a08717eb6035ead48fc3948d4658f3，
CLI SHA 0906866b20511d2921706a7e40414fd21e38361eee36d8b7fa4555e8046a7e3b。
所有原其他源、原Builder、原正式adapter与原signed lower原样不变。
不要手工替换原安装或接受Pin；真正新的独立源码树必须重新核对
完整源码、真实原attestation、完整正常新CLI的成功/拒绝及旧路
原证，才可考虑注册。525正规setup仍是独立问题，不尝试绕保护。
