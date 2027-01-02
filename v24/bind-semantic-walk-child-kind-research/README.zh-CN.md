# 语义位置遍历：每个容器只查一次子节点种类（研究候选）

原已索引母图实际 profile 中 semantic_nodes 累计4.112s、
3,850,145调用。本候选只在精确内建str的block/expr_list/edges和
expr_map/type_map/match_arms中一次局部确定子kind，而不是对每个
子节点构造同一常量字典。非原生str仍走原逻辑。原exact_fields、
need、错误消息和逐节点原严格检查不变；不做跨Pin缓存。

实际原已接受118定义大型母图r2，通过原真实wire转换得到定义，
比较原/候选完整19,784位置、原walker所有path/kind与原对象
身份，11对正序轮换实际位置扫描，配对耗时中位−6.93%
（原/候选各自中位110.17/99.82ms），9/11候选更快。
9项原/新实际坏节点和自定义节点控制一致；另30项原子kind/坏
形状/空容器/custom str哈希hook、list/dict子类控制实际错误路径、
效果顺序、对象身份均一致。

最初较宽的组合修改配对−8.36%，拆分后加入严格普通类型卫兵的
重复set构建优化反而+24.19%（仅1/11候选快）。因此仅保留child-kind
最小方向，不采用set调整。真实共享环境负载可波动；这是位置扫描
局部成本，不是全CLI、机器码运行或整个语言性能。

## 精确可复建源

SOURCE-MAP.json 给出固定公开v122源码commit/blob/SHA、child-kind.patch
候选SHA及两套现有源投影（indexed522、LLVM524）的内存计算20文件
精确静态闭包。必须从固定公共对象核对原文件；在独立副本上严格
patch --fuzz=0 -p1 应用补丁，核对新文件SHA。原模块保持不变。
真实原文件/补丁/原候选皆为本项目自有源码，不提供实验私有图或票据。

全源码闭包算法：读取原定522或524全部精确源及模式并核aggregate；
以64位小写hex独立SHA字面量识别源间依赖（不识别任意文本），按
SOURCE-MAP的1/4/11/4层闭包，递归先算依赖新SHA，再只在对应文件内
替换原精确SHA；逐路径核对old/new，拒绝歧义、循环或额外变化。
原Builder SHA不变。两套新aggregate只在内存实算，**尚未物理投影、
新引擎注册、新项目或全CLI测试**。原学习/正式工具不允许覆写。

benchmark.py 提供实际测试同逻辑的可复用有限比较器。由原正常工具
读到已独立核验的同一 canonical graph，按原严格wire转换取得defs，
保持原Tool身份；传入原 standard_bundle_nodes module、独立补丁后
semantic文件路径，candidate_bundle另载原bundle副本（只替换导入）。
benchmark(old,new,defs,canonical,pairs=11) 比较真实完整位置、
有序walker及对象身份、正负控制、配对时间。只接受调用者已有的
独立核验定义，不读取或伪造Pin/Store，不做任何原权威编辑。
