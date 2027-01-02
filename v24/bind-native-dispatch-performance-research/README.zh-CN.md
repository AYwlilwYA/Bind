# 原生机器码性能研究：两类不同结果

本目录不替换默认编译器或任何已接受程序，不发布机器码安装包，不代表
正式工具链、完整语言运行时或通用性能指标。

## 固定 gate 字节拼装：微观有效、总体没有证明加速

真实原 native 生成代码的 115 函数、20,803 条指令，原 cProfile
显示 gate 调用 86,590 次，占 0.835 秒累计时间（整个原生成 profile
3.440 秒，不是墙钟）。候选只直接拼装编译器已知的固定机器字节前缀，
保留每个 gate 序号、checked 索引检查、原 u32、调用及重定位，独立
原 frozen region 对照原样执行。

16 对真实原/新机器 region 生成：27 函数9对配对中位 −15.95%，
115 函数7对 −7.47%，每份 plain 机器、symbolic 机器、relocation
及原 frozen 比较精确一致。完整的7分区实际冷/暖生成继续测试：

| 整体机器对象生成（7对） | 原中位 | 候选中位 | 配对中位变化 |
| --- | ---: | ---: | ---: |
| 冷 | 1.207 s | 1.181 s | +10.14%（变慢） |
| 暖 | 0.168 s | 0.174 s | +0.80%（变慢） |

两边每轮经同一真实 Core 重新 translate 加独立 check-ir；冷生成
115 regions，暖命中全部7分区、0 regions重编码，2,292,400B 机器对象
和2,741,632B dispatcher逐字相同，但新老cache identity不同。
墙钟配对受并行环境噪声影响，未证实全生成收益，所以不默认启用。
没有完整链接或应用执行速度结论。

`gate-byte-assembly.patch` 仅包含一份机器编码实现及其两个精确 SHA
引用变化；从任何其他基线套用都不成立。`GATE-BYTE-SOURCE-MAP.json`
给出三个精确旧/新 SHA。既有公开 native-branch-encoding-research
目录保存该原后端精确基准源的适用说明。请独立另建研究源码副本，
先核对三个原始SHA，再严格应用补丁，复核三个新SHA；不修改旧正式
编译器、Pin 或原冻结检查，不以这项微测试证明整编译器速度。

## 函数二分 dispatcher：隔离原生机器执行的正结果

实际原 typed native dispatcher 对函数索引采用线性 `cmp/je`。
`dispatch-tree-source.py` 是独立的机器编码及独立解析/证明算法，
不是已集成后端。它只接受已检查的连续函数索引所对应的1～256个
明确唯一 ID，输出AMD64机器字节与重定位；原入口ABI既不改变
合法索引的 rdi/rsi，也使用原 invalid 路径保持错误行为。

对真实115个已独立检查函数的原实际 dispatcher 机器段进行隔离：
独立解析器识别限定机器指令，逐个验证外部 target/relocation、
内部跳转目标和无循环，传播完整 uint64 输入区间。证明全部2^64个索引
均保持映射：115个合法值到原对应函数；其余到原 invalid。
七种破坏（越界比较值、错外部符号、有符号跳转、错误目标、
改 invalid 寄存器传递、缺重定位、自循环）全部被拒。

| 真实115个 checked 函数 | 原线性 | 新二分 |
| --- | ---: | ---: |
| 合法索引最坏比较次数 | 115 | 7 |
| 777个静态 call-site 频率加权比较 | 55.56 | 6.01 |
| 机器段大小 | 1,511 B | 2,077 B |

777个调用点覆盖114个真实被调用函数；计时按其静态频率随机固定顺序
重复，**不是动态实际应用 trace**。真实原/新 ET_REL 分别与同一独立C
哨兵实现链接执行；每执行246个ABI/错误控制（合法索引、NULL及极端值）
和15,540,000次计时调用。7对14次实际执行全部正确，每对候选更快，
配对中位 −55.84%。这只是隔离机器 dispatcher 的真实执行成本，
不代表真实 Bind 程序全运行速度，也没有替换正式ABI/原冻结后端。

独立公开源码接口：从同一已验证原 checked IR 取得按索引排序的
`ids`，以原后端 Code、u32 及 region_symbol 作为明确编码助手：

```python
body, relocs = binary_dispatch(ids, rc.Code, rc.u32, E.region_symbol)
proof = prove(body, relocs, ids, E.region_symbol)
assert proof["whole_u64_domain_verified"]
```

实际重新加载公开模块，从同原 checked IR 得到与试验完全相同的
新机器SHA `9c60c58be9b32d03a8b6f2de0c2f0d4852763f45aefed2604dea4cb45ff1d141`，
以及完全相同的全值域证明。禁止用 Python -O 关闭研究证明，
必须保留真实独立 Core check-ir。后续若集成需新后端身份、重新独立
审计真实可执行机器布局/重定位/ABI/错误路径及正常语言程序执行；
不能拿原冻结字节相等冒充不同机器的语义证明。

[真实独立新后端完整链接](../bind-native-dispatch-linked-research/README.zh-CN.md) 已以原相同checked仓储图、独立新dispatcher进行真实原生验证：14业务规则、每边1421实际重定位和错误/跨身份对照；5对整程序耗时未获益，不默认合并。

[原生启动中不可变IR摘要复用研究](../bind-native-startup-digest-research/README.zh-CN.md) 实测局部三次vs一次SHA，原源和新源码可从公开基复现；原始canonical及独立检查保留、语法/依赖核对完成，尚未完整重建后端，不声称整体启动提速。
