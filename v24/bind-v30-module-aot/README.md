# V34 stable-ID 增量原生模块对象 + 可信同产物链接复用
独立实验 profile，V30/V31真实普通多包项目，不改历史公开默认CLI/旧原生限制/权限。V31证明完整 checked 描述可依稳定 DefID 对应；V34只对**每次实际全量检查后的精确 typed IR** 做目标码增量，未省全量语义检查。仍使用原冻结AMD64 driver、runtime、完整IR嵌入、原链接器和链接输入pins。无外部缓存读取。

    ./reproduce.sh /path/to/Bind-V29-independent /tmp/new-v34-result

需要确切历史 V26 public CLI/core/native kit 及系统工具链；第二参数必须新目录。脚本重跑V30对照、V34、完整真实VM/native有限目标观察、schema1与guard控制、三对交替重复测量。evidence/objects中的 .o 是事后证据，不是任何缓存输入。

## 实际修复
V30原模块key包括整个密集索引列表和数字entry。新增排序更早的实际被调用函数，导致63个老函数全部dense索引+1，原本无关包全部机器码重编。V34将静态call目标改为稳定DefID符号，机器码真实AMD64 PC32重定位加载只读4字节当前索引表，仍使用原 native gate 的同一 esi 32位实参（零扩展，不改flags）。旧绝对 R_X86_64_32 relocation 在PIE实测拒绝，未关PIE或放松旧权限，采用合法PC相对数据访问。Dispatcher仍按当前真实global checked IR索引跳稳定region；完整独立已检查IR原字节与hash只有一处嵌入。

- 新对象冷编码保持原指令路径，非符号模式同冻结原emit逐字节比较；符号模式只允许显式call索引加载变体，原gate序列与真实目标稳定DefID再核对。对象内真实 PLT32 gate 与 PC32 data relocs。
- 进程内包机器对象与region级key使用归一化完整typed descriptor、精确Defs、transitive checked implementations、全局元数据及精确工具链/ABI/driver pins；不是源文件局部hash或忽略传递依赖。包依赖变更必导致包key失效；只有自身/传递描述未变区域才可在重建包对象时复用。
- 每轮进行真实 whole-source translate + independently check-ir + 原kit/tool/driver/system文件校验。新增任意工件完整真实link时验证输入set/order，随后解析最终 ELF 符号和段，检查每个稳定索引表值精确对应当前dense IR、只读/非执行段；所有已链接region/dispatcher实际指令字节和每条reloc displacement精确符合经过核验的缓存模板，且runtime dynamic relocation不可能修改这些数据或代码。完整IR嵌入也与新checked bytes/hash相同。
- 额外补充：exact checked IR、dispatch和每包对象字节/顺序、工具链/目标ABI完全相同的已真实链接并审计的ELF，可在同一可信进程中复用（3项/12MiB有界）。即使复用旧linked bytes也重新全量源check、reload、对象key/driver/kit与最终ELF字节审计；receipt明确 new_link_invoked false 和 prior_verified_link_input_trace，而不伪造新链接。区域/包有界进程内缓存，无持久外部机器码输入。

## 真实项目结果
原63函数 / 9包 / 3098指令，新增实际可达普通包 A.ReleaseVersion 后64函数/10包/3100指令，63个旧dense index全+1。V30全部10包、64区域重编；V34仅2包（新A.ReleaseVersion、真实依赖report）、3区域重编，8个旧包 ELF.o 字节结果逐个完全相同，61/64区域复用。随后 stock Enough ge→gt 使 stock/orders/workflow/report 4包均失效，V30 13区域重编，V34 6区域重编。回原63版本，9包/63区域全部复用，且exact ELF真实复用、无需新link。目标码绝不是C/C++源码生成。

四次成功构建、每次四输入（16组），实际 VM / 较旧V30原生 / V34原生 的完整业务值与steps全相同。同一旧独立synthetic库存目标的6字段在 q30-59/60/61 的输入hash精确匹配，原/新增包一致；ge→gt改动独立相等边界 q30-60 如预期冲突，另外两边界正常。本测试未改变旧目标，非用户实际业务批准。另有实际schema1库存VM/native对照和 guard 原public fallback真实成功。类型错误E_TYPE、原115函数母本E_PIN均无新产物；旧成功产物精确摘要保留，不覆盖输出，错误CLI pin拒绝。

## 三对交替重复（中位秒，普通OS cache）
阶段 | V30 wall | V34 wall | V30对象生成 | V34对象生成 | V30/V34真实机器区域编码数
---|---:|---:|---:|---:|---:
冷 | .414 | .551 | .0550 | .1171 | 63/63
插入新包 | .410 | .443 | .0545 | .0269 | 64/3
局部库存 | .369 | .447 | .0301 | .0330 | 13/6
回到完全相同checked IR | .399 | .287 | .0257 | .0265 | 0/0

插入对象生成约2倍加速，真实区域重编数量少95.3%，但整构建并没有更快；局部库存和冷构建更慢，带额外双编码/linked-image核验等代价。重复或回滚到精确已构建IR的全流程约28%缩短（真实原链接 .110s→0，独立检查仍执行）；不是全量编译普遍加速。具体瓶颈全源码翻译、独立IR admission、kit检查、真实link依然占主体。务必保留这些核验，而非用删检查换速度。

边界：原64function/4096ops/1MiB limits不变，没有宣称完成母编译器或任意大型项目。仅旧已验证纯直接调用schema1/5范围，其他host/资源/约束/scheduler等不进入本profile，原公开fallback。无长期机器码缓存、无通用增量语义authority、无用户现有项目发布。后续目标是让语义/checked IR组件独立可合成，降低完整重做成本，不是单纯继续码缓存。

独立归档重放检验同样通过全部程序/拒绝、逐字节对象/ELF及16组三引擎对照，再三对计时结果记录 evidence/replay-timings.json：结构对象生成 .0583→.0266s、整wall .424→.404s；局部库存 .426→.457s；完全相同IR回滚 .441→.283s。两轮足以说明结构整体收益受噪声/新审计影响，不能保证加速；exact return 在两轮都实测省完整link约0.103–0.110s，整wall缩短28%–36%。冷构建仍较慢。

## Public source-preview note

The integrated public CLI has the new original source components. Historical verification descriptions refer to the corresponding verified installed kit, not another source authority or standalone preview. See [V30 small actual test entry points](../v30-tests/README.md). The public tests use fresh synthetic inputs and temporary-cache/goal directories; no previous keys, approvals, existing private workspaces, large repeated program fixtures, or compiled ELF objects are redistributed. Module AOT experiments retain all exact historical gate/runtime/toolchain dependencies and remain separate from default compilation.
