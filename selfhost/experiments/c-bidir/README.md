# 合法 C ↔ Bind 权威对象的确定性翻译机（第一版）

不是发明第三套人读语言。C 是已经存在的、可用 GCC 编译的 C11 源码。
Bind 仍然只有一个权威程序对象；C 是可编辑投影，也可以是迁入的原始
代码。此实验独立于正在进行的 Wave3/4，自举编译器 canonical 文件不动。

例如原 Bind `arith.affine`（3 个 stable 参数）投影后是：

```c
#include <stdint.h>
#include <stdbool.h>
#include "bind_checked.h"
int64_t arith_affine(int64_t offset, int64_t sample, int64_t weight) {
    return bind_sub(bind_mul(sample, weight), offset);
}
```

函数名仍熟悉；源名 `arith.affine` 与合法 C 标识符 `arith_affine` 的映射
由投影 map 保存。实参位置→stable PortID 也同样记录，不因显示/声明顺序
变化猜测旧连接。`bind_add/sub/mul/div/mod` 是确实可编译执行的受检整数
辅助函数，防止普通 C signed overflow 引入未定义行为；它们不是伪语法。

## 实际入口

目录 `experiments/c-bidir` 下 `bridge.py` 使用环境已有 pycparser 3.00
解析真实 AST，逐节点进行封闭类型/控制/顺序映射；不调用AI、不执行
任意预处理、无网络依赖安装。最终使用当前实际 Bind Stage0 独立检查图。

```sh
# 权威对象 -> 合法C及身份投影
python3 bridge.py to-c source.json --out view.c --map view.map.json
# C -> Bind候选对象；原始C可不带map，此时以声明的C标识符作为新稳定ID
python3 bridge.py from-c view.c --map view.map.json --out roundtrip.json --notes-out notes.json
# 改动文本后更新权威对象，要求精确旧快照哈希与身份连线map
python3 bridge.py apply source.json edited.c --map view.map.json --expect OLD_CANONICAL_SHA
# 重放实测
python3 test_bridge.py
```

`apply` 使用原有 Bind checker 门槛，校验精确旧快照 SHA 后从旧权威对象
重建 projection map，核验 entry/DefID/PortID/局部ID/原有端口顺序信息。
伪造map即使复制旧SHA也不能暗换stable ID。合法更新经同目录临时文件+原子
替换提交；使用协作 advisory 文件锁防止本工具并发写，不能阻止不遵守
该锁的外部编辑器，也不是现有 VersionStore 的通用替代品。C文本和map
不作为第二份发布源；新快照产生以后必须重新投影才能继续 CAS 编辑。
注释作为独立 notes 原始文字及行列记录；使用 `--notes` 可以保留已有的
明确stable anchors，自身不猜测注释的语义或归属。无注释的C只是一份视图。

## 真实语义范围

- 支持 `int64_t`/`bool`，普通本地函数、标量参数、外层无重名局部声明、
  赋值、带花括号的 `if`/`else`/`while`、返回、整数算术与比较、布尔
  短路、普通函数调用。生成的函数是合法C翻译单元（可链接实际调用者）。
- C整数加减乘除/取余转换为现有Bind checked i64；原来 C 在定义域内
  行为保留，未定义溢出域**不声称等价**，生成的C明确产生受检错误。
  `INT64_MIN / -1` 报溢出，而 `% -1` 返回0，符合真实Bind实现，
  避免原生C除法溢出。负最小整数应写 `INT64_MIN`。
- C某些操作数/实参求值顺序未规定；若两个兄弟表达式都有可能trap，
  不能擅自选择顺序。本版返回 E_ORDER，要求拆分成有序赋值。纯且最多
  一个可trap的其他操作数才允许安全重排，`&&/||` 按真实C短路。
- 入口显式指定 stable DefID（单函数可由声明确定），不接受 C process
  `main` 的 int ABI 与 Bind函数入口混淆。`int64_t`/`bool` 必须明示，
  不接受默认 `int`、无类型实参、隐式布尔真值、指针、全局变量、任意
  extern、宏/未授权include、函数指针、任意C++类/模板和外部效果。
- Bind动态 `any`、复杂容器、闭包、泛型、事务、并发、多出口、非空
  while-else 等没有实现无损C投影的构造明确拒绝，而不是替换成伪代码。
  新增/删除函数或改变原C签名要求显式更新稳定身份映射，不能以同名猜测
  自动改原权威。原有工程迁移本轮只做此合法子集。

## 实际验收（最终版本）

`evidence/receipt.json` 保存原始结果；最终桥接脚本 SHA256
`9e95d8192e807fac3a721426c2249bdc735a06b1fb1073e3c6ac690ca12d19bd`。
6组完整结构精确往返，18项实际GCC原生机器码、Bind VM、独立期望三者
一致；17项负控均按预期拒绝。

- 直接输入普通C `int64_t add(int64_t left,int64_t right)`；保留真实
  用户注释，原函数GCC在安全输入域得到10；往返后的受检C处理加法溢出。
- 原 `bootstrap_sample.json` 有动态 any，**原版明确拒绝**。单独明确
  将入参/返回专门化成 i64，主体一字不改，保留原显式空else；精确往返
  后GCC和Bind计算 -3/0/10/100 分别为0/0/55/5050。
- 原 `contract-heldout` 全图含容器/动态值，因此明确拒绝；抽取其中
  原样4个标量函数，加一个真实反序端口调用小包装组成多定义图。保留
  原算术/条件/除零/溢出，actual GCC直接运行，所有6例一致。原完整
  compiler master也因动态/容器边界明确拒绝。
- C两个可能trap操作数/多个可能trap的参数拒绝E_ORDER；显式先绑定
  `x=1/0` 再绑定 `y=MAX+1` 的真实C往返得到严格前者E_DIV_ZERO。
  布尔短路的未求值分支也不会发生除零。
- `a.b`/`a_b` C展示名碰撞及同名局部遮蔽实际生成可编译标识符，稳定
  原ID、端口和调用完整保留。
- 编辑合法C把add改sub，经真实Graph检查及CAS，权威程序7,3的输出由
  10变成4；拿旧SHA再次提交E_STALE。伪造map复制旧hash但改stable
  PortID，E_MAP且原对象未动；重复稳定端口ID、错误参数数/类型、未知
  函数/变量、非法语法和禁止构造全部拒绝。

| fixture | 紧凑JSON字节 | C字节 | 额外map字节 | 同一简单词法代理 JSON→C |
|---|---:|---:|---:|---:|
| add | 214 | 277 | 396 | 137→69 |
| bootstrap专门化 | 833 | 470 | 468 | 543→122 |
| heldout标量部分 | 1380 | 901 | 1283 | 849→206 |
| 显式顺序 | 437 | 312 | 293 | 278→88 |
| 布尔短路 | 368 | 249 | 300 | 249→79 |
| stable ID碰撞 | 459 | 504 | 655 | 287→102 |

最终小图四次测时中位数（含实际Stage0检查的完整API）：转C 3.75–6.35ms，
转Bind 4.44–9.66ms。C视图更容易直接扫读，不是全项目性能外推、不是
特定模型实际Token计费、也不是含sidecar总存储必然减少。C/C++/Python
更广的兼容要从真实语言前端逐步扩大共享语义IR与adapter，不应创建
无法验证的任意语言之间完美可逆承诺。
