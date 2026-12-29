# Bind 0.1：普通新工程自动选择已实现的纯值执行范围

还是同一门 Bind 0.1，不引入语法、底层操作、运行时、标准编号、编辑器权限或新的工程 scope。已安装精确工具链的普通新工作目录，准备你自己的 `app.bind.json`（唯一规范源）和独立业务规则 `policy.json`。不使用已有 `workspace.json`、`program.sqlite`、`pin.json`，不复制旧工程批准。

```sh
bind project rules
bind project plan
# 只有你阅读并明确同意自己的独立规则后，填入实际返回的 policy_sha256。
bind project start --approved-spec-sha256 <你明确同意的实际规则摘要>
bind project run --args '<你的实际参数 JSON>'
bind project compile --output app.elf
```

`plan` 是只读精确源检查，展示规范源摘要、独立规则摘要、单入口、实际独立 checked IR、选择结果；不执行原业务规则、不创建工程、不批准。当前仅明确一个纯值 direct-static 根、没有执行授权和约束，默认先使用原严格普通检查器。如果具有明确名义角色并遇到原检查器唯一已知的 role/keep 不支持诊断 `E_SCOPE: only existing once activation in role block`，再使用已实现的原严格 role-control 检查器；只有它成功才由 `start` 在内部选择同一已验证 scope。其它失败不猜测，不自动加 host 权限、atomic/callable/动态执行权限或编辑器权限。既有多入口普通源仍走原已支持入口及全部独立规则；当前单根 `plan` 不对多根或外部执行声明作全域判断。显式 `--edit-graph` 或 `--edit-multi-entry` 的老工程能力选择保持原行为，并不是另一门语言。

`start` 仍需要明确原独立规则摘要、原精确 `init`、全部原 Gate、真正接受的原 ProgramPin 和原无覆盖语义；`plan` 成功不代表业务通过。自动选择的角色源在一次调用内使用同一份临时捕获字节进行原严格检查和原 `init`，没有第二份持久权威。独立策略仍由原路径和实际批准摘要核验；真实原 Gate 拒绝不写 workspace/Pin。原 init 有时留下未接受的 SQLite 路径，CLI 明确说明；不擅自删除、继续或自动重试。请复核原规则并在新的本地目录重新开始。旧已接受 Store/Pin 不参与自动选择或迁移。真实检查器、原生链接器和原权限条件不变。

实际验证：新隔离合成 C++ 名义角色范围 fixture 通过 `project plan` 和无内部旗标的 `project start`；原68门禁及原生68用例重新执行，机器 artifact 与旧明确路径逐字节一致，实际样本返回13。旧普通 Python81门禁、旧简单名义角色3门禁、多入口24门禁及显式图编辑4门禁继续选择各自原 scope。旧版本没有转移批准。真实错误摘要拒，未知执行拒、身份不明多根角色组合拒不建库、重复 JSON 拒、原业务不符 Gate E_VALIDATOR 且无接受 head，原已接受工程拒绝 start/plan 并保持原文件不变。不是全语言自动 scope 选择，也不是任意权限或源码转换自动可用。

这是精确版本化安装工具链的本地 `project` 工作流；不是不带版本化安装清单的源码入门器全能承诺。
