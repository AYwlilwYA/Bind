# 真实新 checked-i64 add 候选：机器对象从673B减到517B

只为原受限 signed-i64 checked add 使用 LLVM 的
llvm.sadd.with.overflow.i64，返回低64位和溢出布尔；当且仅当
无溢出，才在原安全分支保留结果。不改变 sub/mul/div/mod、类型规则、
根ABI、输出写入、燃料及原所有机审。Z3实际全64位输入反例式
UNSAT，旧128位数学区间与新低位/有符号overflow flag等价。
这只证明局部数学等价，不是完整机器或语言证明。

实际同一公开小图重新经过原 Core check、translate、独立 check-ir、
原实际 IR 资格及新独立 lower：IR SHA 与原相同（6f28e8cc…），
完整逐PC下沉证明字节也完全相同（fccd2893…），静态35个
load volatile 和35个 store volatile 都保留，O2实际优化后正常
路径31个各自保留；原常量与重复算式的折叠不绕过燃料。新候选
原LLVM19前后 verify、原ELF审计、原完整机器/栈审计（未修改）均实际
通过；新严格SHLD机审（同先前固定源码，也未改）除新增空SHLD数组
外与原机审完整一致。新对象无SHLD，新真实机器 add/jno/jo 路径
保持当前错误返回与位边界。

| 同一图 | .text | 指令数 | 最大栈 |
|---|---:|---:|---:|
| 原已新审核 Bind O2 | 673B | 207 | 8B |
| 独立新 intrinsic O2 | 517B | 185 | 8B |
| 同保护 C/GCC O2 | 556B | 189 | 未同式实证 |

新独立对象 33fab9af7261c29b530ddbf51412241d85513ad39f7736bb82eabc3b25f9c318；
实际146条与独立数学预期完全一致，24正常、21溢出、101预算，
out/fuel/status/canary记录同原 SHA1dc99ec4…，另5个坏载体均拒绝且
不改变内存。新原机器审核SHA0297d080…，新严格审计SHAb6e7c953…；
未执行原旧被拒O2，不变正式安装/原accepted Pin，不自动加入新根。
代码体积减少23.2%，不据此推断任何普遍运行速度。

## 独立复建

在独立空目录复制原项目自有
llvm_lower_signed_i64_schema4.py（原SHA
b8b8309474756a3541674e284c684d4a09c329f93d966fa4e2851bf024c29d23；
[固定公开原源码](../bind-public-cli-release-v152-next/llvm_lower_signed_i64_schema4.py)）。
仅对这副本应用 checked-add.patch，精确零 fuzz，候选SHA：
1debc8f2b76a8cd868c5930e1b139b71649eea737a2b8900d3e4edfd6ec2f4c4。
check-add-equivalence.py 使用实际现有 libz3.so.4 验证局部等价。

使用原已合法物化的[独立524](../bind-unified-source-524-research/README.zh-CN.md)、
实际原核心 attestation、[公开小图](../bind-llvm-constant-optimization-research/source.json)、
已经从[SHLD审计研究](../bind-llvm-shld-audit-research/README.zh-CN.md)
精确构造的独立三组件和从其正常原下沉保留的真实 lower-proof.json：

    python3 -B verify-intrinsic.py --root <实际独立524源根> \
      --source <公开source.json> --attestation <实际原Core attestation.json> \
      --attestation-sha256 <真实已核验SHA> --audit-dir <独立严格三组件目录> \
      --candidate-lower <独立新patch文件> --original-lower-proof <实际原lower-proof.json> \
      --work <新的独立外部目录> --levels O2

仅当原资格和两项原机审均真实通过，脚本才运行新对象的146+5验证。
任一步失败，保留真实拒绝，不运行被拒对象。不是新正式编译器安装。

## 同一4096批次的实际计时

三档各先146同oracle通过；原同一C harness的batch函数未改，
实际构造/验证4096/4096输入，八轮每样本524288调用，checksum同原。
原Bind O2中位8.799ms，新O2 7.467ms，GCC O2 7.272ms；
新比原耗时低15.1%（6/8轮胜），比GCC中位高2.7%（5/8轮胜）。
各档分别5.650–16.850、5.566–9.150、5.526–11.742ms，
波动大，不宣称普遍领先。首缩档harness误替换4096为3096的
无效计时保留且不计入；最终采用compare-timing-fixed.py。
