# G11：真实 accepted graph → 独立 checked IR → 有界值 C 可执行程序

## 明确边界（不绕原项目 Gate）
原普通工作区 project snapshot-source 真 E_SCOPE：需明确 ordinary graph/multi-entry 编辑权限。没有将旧普通 Store 提升权限或读取数据库绕过。另以已证独立测试规则在两个全新目录执行原 project plan/start --edit-graph，各原 Gate8/8 真接受、真实 revision1。实际 project snapshot-source 以当时真实当前 accepted Pin 导出原标准源快照，旧图/Store/源码不改。研究逆向仅使用这个来源，不读取原 C body。
原正式 translate-language --from bind --to c --standard bind-0.1 --profile c-gcc14-byte-memory --source-dialect gnu11 --source-abi lp64-signed-char 对两接受图实际 E_TARGET_UNSUPPORTED：原 C emitter 已能处理其所有图 body，但 root 末端检查拒 scalar root ABI only。两拒绝原 raw stdout/stderr保留，不绕正式注册。

## 新的最小值接口（非指针 C ABI）
span_reverse.py 通过原正式项目 snapshot-source，必须是 selected_current_at_verified_observation，head/base/selected三实际Pin对象完全相同并与标准源 canonical SHA相符。原 standard check、原 direct.checked_transport_for_target / qualify_target_transport、原 pinned core translate 及原 memory_projection exact independent IR equal；任何变动或效果拒绝。已有函数及控制流派生照原 memory_c.py 实际生成机制；原 pinned emitter SHA7319b965... 保持文件不变，候选仅精确锚点增加 root 两值列表类型分支，且该分支内部生成的函数声明/体均 static。未输入或复制原 C 源体；原旧 scalar root emitter 源生成结果+map 实际 byte equality，先前 le 标量 fixture program.c SHA4247032161bc8d72ae3b292568a932fb3a994ccd3f3df13515ccc540b72fb860 不变。

新候选接受精确两个值参数 list<u8>、list<bool>（真实 checked graph 类型），标量整数返回。C CLI 接收两个普通文本值——字节 hex 与初始化 bit 字符串——解析为原 bounded inline structs（物理容量各1024，先边界检查、清零全结构，再写入；graph 本身的64上限及同长度/读取初始化检查仍原样保留）。不是 C 外部函数 raw pointer ABI；不会从任意地址读取，生成程序也没有把 graph 继承的内部 static 提升外部 export。实际 C 是可编译的 checked graph 派生执行形式（包含有限 CFG/state machine 和 checked helper），不能声称自然原 C 源结构逐字符还原。

## 如何实际从真 accepted project 使用
先有用户独立审核并通过原 Gate 的普通 graph-edit workspace；前序 replay-project-test.py 的默认普通测试项目不具备 snapshot-source 权限。若在测试新独立项目，先按独立自编测试 policy 真 plan，然后使用返回的准确 approved-spec SHA 显式 test-only start --edit-graph；不复用他人批准/既有 Pin。实际原命令：

    /path/to/exact-kit/bind-public-cli-release-v186-next/bind project snapshot-source --pin /path/to/workspace/pin.json --output /path/to/NEW-source.json

需在该已接受 workspace cwd 内执行。研究命令直接自动做此事（仅从用户指出的当前 accepted editable Store取真实 snapshot），验证 DB/pin/workspace 读前后 SHA 相等：

    PYTHONDONTWRITEBYTECODE=1 python3 -B hosted-research/span_reverse.py /path/to/exact-kit /path/to/workspace /path/to/workspace/pin.json /path/to/NEW-external-C-output
    gcc-14 -std=c11 -m64 -fsigned-char -O1 /path/to/NEW-external-C-output/program.c -o /path/to/NEW-program
    /path/to/NEW-program 0b1f 11

对于 tally 示例最后结果42。early示例例子 program 64ffc8 110 →100，证明 marker 之后未初始化字节不读；非该范畴的图不承诺支持。CLI 值编码只是实验工具边界，不是普通 C API。输出不覆盖源/kit/accepted Store，原源码/authority保持不变。仅固定可信本机工具链和实际受限制证据，不声称防恶意并发文件系统篡改之沙箱。

## 实际运行结果
- tally：实际 accepted standard SHA6d032b8c...，IR4bbda6dd989bd4b03617e7e3bee94144992f726c5cbb957c4bf7aba524cd45fb，派生 program.c SHA4177926a94fc431bf0f1d9c126e4e8e2175c9871e17f5e8f3960dd125e601a6e。326组×原C GCC/UBSan652、exact accepted-flat graph source/IR652、派生 C GCC/UBSan652，独立 oracle 精确一致，source/IR steps一致。
- early：实际 accepted standard SHA1665928c...，IR94351153eaa18a629fbc9025c307d63008e5b76252a722ef351320115a54545b，派生 program.c SHAc3574f5c3b6d41742648ca41f10212f74cff1279865fac7f38441be771f859de。391组×原C及UBSan782、accepted-flat source/IR782、派生C及UBSan782，独立 prefix oracle 精确一致，source/IR steps一致。
- 合计4302真实执行。两派生C actual GCC14 C11和UBSan成功，负控tally14拒、early16拒（实际 E_BOUNDS / E_TYPE，异常 rc70，无 stdout）+2后缀未初始化不读成功。原 scalar 旧输出完全不变。再次从真实 current snapshot 派生两组 program.c/flat.json/accepted.json/header/receipt 五文件逐字节一致。
- 实际 reimport 对照：把派生 program.c 当普通陌生 C11 输入当前 strict hosted_leaf，两个都真实 E_SCOPE 类输入拒绝（消息 alternate preprocessing or non-ASCII source outside research scope），无输出。实际生成C中有字符串转义、helper头、多个生成static函数和CLI main，超出普通入口的一个单静态有限scan约束。没有放宽或把原图作为 sidecar 重新拷贝，也未宣称源级 C→Bind→C→Bind 已完成。

可复建两 fixture 的完整 inverse C 测试（需真正已接受的对应 graph-edit workspace）：

    bash hosted-research/replay-span-reverse.sh /path/to/exact-kit /path/to/workspace /path/to/workspace/pin.json tally /path/to/NEW-test-output

early 替换模式。脚本保留测试输出/原生成C、原始失败日志、专属本地测试编译目录，不删失败证据。

## 下一步实际再导入（尚未做）
普通陌生 C 的原 source/header/CFG/host/ABI 限制不放宽。可另设明确 compiler-owned derived C provenance 研究入口：绑定真实 accepted canonical 源SHA、独立checked IR SHA、真实 emitter 与 bounded value envelope identity、实际生成 C SHA/头闭包/目标；从真实生成C重新运行固定 GCC AST/SSA，在受控重放和完整依赖证明下，识别并验证实际生成的值结构、checked helper semantics、明确CFG及全部effect约束，再从新 GCC evidence 重新构造图、独立比对原 checked graph/IR 与功能域。不能只拿原图 sidecar/源码字节嵌入C，也不能仅凭生成C哈希承认任意程序或伪造 reimport。正式通用 direct C ABI、陌生C完整闭包及原标准注册仍未解决。该方案须先实现且真实正负验证才可说再导入。

## 仅候选公开白名单
在此前 hosted 研究脚本/独立测试源/说明白名单基础上，独立评审后仅增加：
- span_reverse.py beab220a9e3eb3efb73b7b2c85025029ffa30394fec24ff15d976a03d171e1b6
- test_span_reverse.py 1f19805f37f19203712eb5b23b8d697a79a37dbe9c9a60370aff19754f87a331
- replay-span-reverse.sh 5be2c8dc7275524470ad6dd08ac3f8220dc9b5597e7ed388bac840f6b233d7c8
- 本解释 README。
实际 accepted snapshot、private graph/IR、派生C（可能包含用户业务材料）、原 checked helper 头、Pin/DB/receipt/实际批准、raw失败stdout/stderr及半成品全部只保留本地，不公开。候选仅原创外围源，尚未正式注册，不修改 formal 源，不push。

### 完整脚本复跑的额外核验
两模式 replay-span-reverse.sh 实际完整重复派生/编译/运行，五文件逐字节一致、717组4302次真实执行及32项派生CLI控制（30拒绝+2成功）全部复现。首次脚本的 reimport 目标写在派生源目录内，因此另有真实 E_OUTPUT 路径拒绝；该失败也保留。随后将目标改为专属独立临时目录、新输出之外，直接实际复跑两个相同生成C的严格 hosted 入口，得到预期语义拒绝 alternate preprocessing or non-ASCII source outside research scope、无输出；最终脚本已要求该精确拒绝，未把路径拒绝冒充真实再导入语义拒绝。
