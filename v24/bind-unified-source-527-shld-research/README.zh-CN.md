# 同一527源码：收敛严格SHLD机器审核

这不是528或另一个profile。现有527已合并原子批次与受限Bool
返回源码，现在只加入真实测试通过的三组件严格机器审核，保持
文件数527、默认工具不动。没有物化新源码树、注册、修改接受图
或重试此前原保护拒绝的525 setup。本次只有内存源闭包与旧
机器对象的真实回归审核。

固定公开 Git commit f981edb3f8339943ca367460c6de95d1f72e19ff，
tree 6c2f342c3b98c0bd79480385045b753aed801ab8：
- 原 [527合并](../bind-unified-source-527-research/README.zh-CN.md) 三件
  原创源码/映射/说明；
- 原 [SHLD审计](../bind-llvm-shld-audit-research/README.zh-CN.md) 四件
  原创补丁/测试/说明。

逐件验证固定Git对象与实际checkout文件SHA、原真实物化524
全部字节及模式，完整重算原527及其公开map（精确相同），才
严格逐行应用原三组件实际SHLD补丁，不接受fuzz。全真实源图
重算唯一十件SHA依赖闭包，两种独立算法得出完全相同527
字节/模式。三件实改、七件仅精准SHA重绑，517件原样，零新增。
原批次editor/source_local_locked/source_local_workspace、
原Bool及旧signed lowering、Builder及输入文件逐字节保持
不变；原普通LLVM及Bool helper、project_llvm_schema1只是
原依赖审核组件的SHA重新绑定，业务/语言/编译算法没有额外改动。

原527 aggregate
`d7e7f0d015d7b065ebe931b3e60be40fe452e7e70dc351ac6d5a93eb1a3b6013`
→新527 aggregate
`2302e8f2eef7b0629e7b8c841f350443fd9b1f887f94db86d87b4d2795add14c`。
新候选CLI SHA
`4a1d70127a4a93dadd3b08ee3b4f84ee5295b043d4bf379656b2d48337fe4752`。
`SOURCE-MAP.json`逐件列出old/new SHA、确切六层依赖（2/1/2/2/2/1）
和两个算法相等的输出身份。

## 实际审核回归

对先前真实保留的正常signed O2机器对象（SHA bc6f2549860f7c6424f60ac2b8b468a4ead907ce03c9d7e12fcbf9b3fa3ce122）
和独立Bool O2研究机器对象（SHA af6ee53f901d78489eb5737a8c5877ef0507515350c7d86c0cfc37a9fd916248），
再次使用新三组件跑完整机器审计。二者原报告所有字段逐项完全
相等，只额外提供空SHLD证明。原批次源码及原身份闭包保持原样，
不宣称新的完整批次运行。原SHLD实际独立新对象已在前一阶段
完成完整审计和146原生矩阵；这里不再次执行机器码，不运行原
被拒对象。

## 内存复建

```sh
python3 -B merge-shld.py --checkout /absolute/public/Bind \
 --base524 /absolute/verified/unified524/source
```

默认只在内存重建，显式可加
`--map-output /absolute/external/new-map.json`（新不存在文件、
不在原源码/公共checkout内）写出映射。没有descriptor或权限操作。
要宣称新的完整工具可用，必须由真正新独立源码投影完成普通
完整CLI、原Core/IR/Gate、批次CAS、旧Pin拒绝、各原LLVM/O级别、
新SHLD与Bool真实验收，保留旧正式权威与目录保护。当前不做
物化或注册，不提供绕过原保护的办法。

[后续同一527件的窄 checked-add 历史源码闭包](../bind-unified-source-527-shld-add-research/README.zh-CN.md) 已独立按固定Git字节重建，不是旧当前工作树校验通过或新注册。
