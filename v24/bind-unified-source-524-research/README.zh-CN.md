# 统一524源码候选：图编辑和LLVM编译由同一个工具提供

这是独立源码候选，不是正式安装、已注册默认工具或对旧项目引擎的迁移。
它合并已证明的索引522、两件公开LLVM依赖和 child-kind 局部遍历优化。
原工具和旧接受图保持不变。所有普通运算、独立规则门禁、IR 检查和 Pin
身份检查仍由原机制执行。

## 精确复建

### 推荐：自动生成，不需要自己替换SHA

将 `build-unified-source.py` 与 `verify-unified-source.py` 放在同一目录。
准备已经核验的 indexed522 源根、原公开 Git 仓库，以及已公开 child
补丁和源映射。下列命令默认只在内存重建全部524文件，不写入任何树：

```sh
python3 -B build-unified-source.py \
  --checkout /absolute/Bind \
  --indexed-source /absolute/indexed522 \
  --child-source-map /absolute/SOURCE-MAP.json \
  --child-patch /absolute/child-kind.patch
```

它自动向固定 Git 对象读取两件 LLVM 依赖，严格无模糊应用 child
补丁，并完成19件精确SHA替换；全部旧/新哈希、模式和最终aggregate
都会核对。已有新524树：加 `--compare-existing /absolute/new524`，
将逐文件直接比对实际字节与模式。本次实际 dry-run 以独立物化的统一
524 进行全文件逐字节/模式对照，GO。首次自动运行的模块文件名
不一致造成导入失败，改为验证固定SHA的同目录 verifier 文件后通过。

确实需要输出时可添加 `--output /absolute/external/new524`；目标
必须不存在，父目录必须是真实普通外部路径、与输入树互不包含。
不覆盖，不创建 descriptor，不执行 setup 或授权；无法确定仓库边界
则拒绝。输出失败保留部分新目录用于诊断，不删除原任何文件。
**本轮只验证 dry-run 和现有树比对，没有另落一棵新树，输出模式
尚未做成功物化测试。** 下面保留精确来源与手工复建说明供独立审核。

1. 以 indexed522 原公开源码/索引补丁及其精确93文件源映射生成独立
   522源码（aggregate
   `4631a1163289a439f4855f8c97ad6a5a76ed867024a265d1d3f2a457e49d5bf7`）。
   不覆盖、软链接、硬链接原工具或正式安装，也不跳过工具安装保护。
2. 在**另一个独立普通可写目录**复制精确522源，保持文件模式。加入两
   个公开自有源文件，原Git commit
   `d82bd86eb7385ccc7fc840f7dc5143429f165123`：
   - `v24/bind-native-scalar-next/src/abi64.py` → 源根
     `bind-native-scalar-next/src/abi64.py`，SHA
     `fffb9c49c142ecba5aa7650dc68ea01f7fd50b3931f66d9385673527aa3a9d3a`，
     Git blob `36a2523e9339c30b773f971d015bffb53152504a`。
   - `v24/bind-native-mixed-next/src/mixed_admission.py` → 同相对路径去掉
     v24，SHA `79cdfaad72f00de888b1988261c5e07437b34d3b2c6058a84f8cd70c8558c41b`，
     Git blob `872b3947bb25f2f2cb01a09a1421e511f362cf28`。
   此时524 aggregate
   `2767813ea9687dcda13651cb22bc554ac4f5ac0b67d708264001983b833cb479`。
3. 依 child-kind 的独立公开 `child-kind.patch`（SHA
   `5853a7e41da56c5be2cf44fbf5f040df6890c976b6f565a9e2c31d657bd0f040`）
   对源根的 `bind-public-cli-release-v169-next/standard_semantic_nodes.py`
   原精确内容应用无模糊补丁，在独立副本生成新内容。参照精确
   `SOURCE-MAP.json`（SHA
   `35e960050626e54ccc3e9d4aa670e26e19592e947840e3cd5a39858dbdd7855a`）
   中 `indexed_522.paths_old_new` 的其余19件，从各自原始内容同时
   替换完整SHA字面量到对应新SHA（ASCII小写hex边界），逐一核对原、
   新SHA及模式。不要按给出的分层列表逐层盲改：首次真实物化检测到
   同层有依赖，首轮哈希断言正确拒绝，之后从原精确字节使用完整
   20项映射逐文件重算并验证通过。不能修改任何未列文件。
4. 运行：
   `python3 -B verify-unified-source.py --indexed-source /absolute/indexed --unified-source /absolute/new524 --child-source-map /absolute/SOURCE-MAP.json`
   它只读核验两棵树的精确文件与模式、19件逐字SHA替换、20件旧/新SHA、
   两公开新增文件与完整aggregate。不建新引擎、授权或注册。
   新 aggregate `e8879082a398f007f0be470ea8dfdef9200741cc8c35b0452e9495557430f87a`，
   新 CLI SHA `1bb5cb40b4d868d08f922841f5b29b10e33b1f4bcb09110fd5ba44f19932d023`，
   原真实 Builder SHA保持 `79d783401d9fefd4dca8d6dda2c3e823edb119bc0b2e598a0365ccd82d7cbfa6`。

## 普通开发入口

请先依原正常本地Builder取得真实 attestation，再以此新源码绝对路径
`.../bind-public-cli-release-v169-next/bind` 为 CLI（避免Bash内建同名）。
原规则文件由开发者独立编写和审核。使用 `project source-local plan`，
真实review和SHA经确认后按原命令 `start --accept-reviewed-rules`；
随后以新项目真实 locator/Pin 进行 `query --request-file`，
`preview --request-file`，`commit --preview-token ... --next-pin ...`，
再使用新Pin执行 `run`。完整参数用各子命令 --help 获得，原外部
图优先入门文档提供请求结构。旧引擎/旧Pin不可代替新接受项目所用引擎。
独立的 detached LLVM入口是
`project source-local compile --source ... --attestation ... --attestation-sha256 ... -O 0 --target x86_64 -o ...`
或 `-O 2`，不等于已经接受工作区的一键 native 编译。

实际使用同一个新源CLI，新自主小项目 plan/start、3条独立规则、
独立IR通过，稳定N5图查询及精确替换预览，实际commit后 revision 2、
再次3条规则和独立IR通过、运行返回29；原indexed522工具查询该新项目
真实 E_PIN，original revision 1 在提交后真实 E_STALE。另在同一新CLI
实际 detached O0/O2 生成对象，二者与原正式源码真实对应对象逐字节
相同，每份manifest除实际文件名造成的disassembly SHA外完全相同，
objdump仅规范化精确唯一文件路径头后相同。并不声明此阶段重复完整
75k native矩阵、完整母图重验、普通学习注册成功或全CLI额外提速；
原setup保护HOLD不变。实际私有收据、图、Pin、Store和对象不公开。
