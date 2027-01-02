# 索引优化之后的图转换局部clone研究：尚无总体收益

原新索引已有真实大程序改善，但剩余的母图r2查询 profile 显示 deepcopy
累计约11.93s（仪器化观察，不是正常墙钟）。本实验不重复慢的最初原
索引实现，而以已经改过索引的真实候选作为基线。精确基准模块需先按
[公开索引源码重建](../bind-direct-wire-index-research/SOURCE-CANDIDATE.zh-CN.md)
取得，其标准 direct_large.py SHA 为 ac9c3ce00219bc171ea94f815fcdabd95ccdb7c0ddfe31d85683382b89263385。
两份补丁分别独立应用于同一基准，不叠加；精确SOURCE-MAP.json
配套。实际独立小源码严格patch --fuzz=0重建逐字同真实候选。

两个候选均保留原registry语义/顺序、独立完整转换检查、逆转换一致性、
错误门槛；不改原Gate、Pin、源图、真实引擎或缓存，不跳过原检查。

1. plain-clone.patch：只替换正向/逆向转换7处深复制。精准JSON
   list/dict/不可变标量，memo保持别名/循环，非字符串键、自定义
   类型、超过深度阈值先退回原完整deepcopy。后续编辑不改。
2. atomic-leaf.patch：仅visit的非dict叶处理，精确内建不可变类型
   str/int/bool/float/None直接返回同对象（原deepcopy也是同对象）。
   其他对象仍按原copy处理，复杂字典、列表和后续路径不改变。

真实118定义已接受大型母图r1/r2独立只读纯转换配对，原输入/Pin/DB
未改。所有预测输出、正逆图精确、原错误与alias模式一致。plain-clone
16项真实成功/错误对照，atomic-leaf r2有8项；额外11项精确标量/
int子类/tuple/自定义copy hook/抛错，原/候选一致。

| 候选 | 真实配对 | 配对中位 |
| --- | --- | ---: |
| plain-clone r1 forward | 7 | +0.45% |
| plain-clone r1 inverse | 7 | +2.65% |
| plain-clone r2 forward | 7 | −10.36% |
| plain-clone r2 inverse | 7 | +6.26% |
| atomic-leaf r2 forward | 7 | −6.39% |
| atomic-leaf r2 inverse | 7 | +11.74% |

负数为候选快。并发运行环境噪声明显；plain-clone仅12/28快，
atomic-leaf仅8/14快，方向收益彼此冲突。保留不利结果，暂不默认合并。
这不是完整项目/全编译命令性能，更不能当作机器码程序执行速度。
若未来重新评估，需要新独立源身份、真实完整原项目/独立Gate及机器
正确性对照；不可直接替换原正式组件或重绑旧Pin。
