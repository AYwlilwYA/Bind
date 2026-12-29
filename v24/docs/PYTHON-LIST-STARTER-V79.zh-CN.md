# 受限 Python 类型列表和 for 的双向源入门（V79）

实测 Debian Linux x86-64，固定 CPython 3.12 AST/编译器/symbol table；不是全面 Python 支持。仅闭合精确模块，显式 list[i64] / list[bool]、有限普通 for、len、受检 bind_get；无列表突变、任意动态迭代、生成式、宿主副作用或未知控制。

```sh
python3 v24/install-pure-starter-v79.py "$HOME/bind-python-learn" --python-projects
B="$HOME/bind-python-learn/bind-public-cli-release-v24-next/bind"
python3 "$HOME/bind-python-learn/python-project-verify.py" --bind "$B" \
 --fixtures "$HOME/bind-python-learn/bind-python-keyword-project-v93/tests" \
 --directory "$HOME/bind-python-demo"
```

源码入口必须是精确 `project.json` 确认原模块哈希；翻译不会执行外来输入，逆译精确检查AST/原PortID/原source身份；验证器仅执行此仓库已审合成样例的独立CPython oracle。可看到原始和逆向所得样例的266业务/边界结果对照，不是实际用户程序审批或全Python兼容。此源安装不生成该样例原生机码。

样例 `tests/main/policy.json` 是脱离旧批准和工程的合成业务规则正文（214个正常预期），不是授权凭证。若自己随后建立新工作区，先人工确认独立规则和当前候选，明确决定是否批准，实际原业务Gate仍必需，不能复用旧审批、Pin、DB或把预检当接受。审批摘要要针对当前实际规则文件重新计算并由你明确使用；本验证器不会批准或创建业务工作区。

V74 实际独立冷安装及仅此选项的独立精确源投影均成功266，V79 独立冷安装保留同一266例，canonical `edc1ef7b6b06b2d580aac4bdc7ab567300819c5d8935e9040971749880efc49a` 与 checked IR `10fc6cbbd7eb530b31a0b689295a45150578159e882fe1870f1d51771553109b` 同原合成例；无业务接受。完整精简工具链的独立原生回归另有实际证据，不扩充本源入门范围。

## 新字典练习
同一个 `--python-projects` 另实际运行原三模块有序字典350例的源逆投影；不创建已接受工作区。若需真实工程，独立审阅本安装的 `bind-python-keyword-project-v94/tests/main/policy.json` 合成规则，取得你实际批准的摘要后才允许正常init。不得复用过去的批准。

## 新增原生下标练习（V79）
在明确安装 --python-projects 后执行：

```sh
python3 "$HOME/bind-python-learn/python-project-verify.py" --raw-index --bind "$B" \
 --fixtures "$HOME/bind-python-learn/bind-python-keyword-project-v98/tests" \
 --directory "$HOME/bind-python-index-demo"
```

原作者合成三模块实际194组，81正常、86原生IndexError、22旧SDK BindTrap E_BOUNDS、3 DIV_ZERO、2 OVERFLOW，原CPython与逆投影同值同错误类型。不会建立工作区，不能用此预检代替自身独立批准。只支持明确typed i64/Bool列表范围；切片、列表突变、不受限Python仍非此例。
