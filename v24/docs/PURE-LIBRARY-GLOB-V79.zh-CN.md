# 文件名筛选积木 Bind.Glob@1（纯值入门）

不访问文件、网络、数据库。输入有限的名称字节列表和筛选模式，返回类型化结果；输出原顺序和payload保持，不猜UTF-8、不递归、不看实际文件。实际 Debian Linux x86-64 精确纯值源安装。

```sh
python3 v24/install-pure-starter-v79.py "$HOME/bind-glob-learn" --pure-libraries
D="$HOME/bind-glob-learn"
B="$D/bind-public-cli-release-v24-next/bind"
CORE="$D/bind-v37-flow-fix/bind-core-flow-fix"
APP="$D/bind-v97-stdlib-glob/demo/attachments.json"
"$B" package-lock --package "$APP" --package-entry run --library-dir "$D/library" \
 --output "$HOME/attachments-new.lock.json" --core "$CORE" \
 --core-sha256 72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
"$B" check --package "$APP" --package-entry run --library-dir "$D/library" \
 --library-lock "$HOME/attachments-new.lock.json" --core "$CORE" \
 --core-sha256 72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
"$B" run --package "$APP" --package-entry run --library-dir "$D/library" \
 --library-lock "$HOME/attachments-new.lock.json" --core "$CORE" \
 --core-sha256 72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8 \
 --args '{"names":[[105,110,118,111,105,99,101,45,48,49,46,112,100,102]]}' --budget 50000000
```

得到 `Ok` 中原样 `invoice-01.pdf` 的字节列表。这个普通纯值例不会读任何目录或修改用户文件，派生新lock也并不意味着批准业务规则。另有 backup 与 symbols 两个纯值样例，首次安装实际自动测试三者。旧六个纯库样例仍保留。

`directory-backup.json` 是另一个明确宿主组合示例，需对应准确 V96 目录组件、两个真实锁定包，以及调用者独立选择授权的绝对目录；源码入门不包含该宿主运行时，不能从包锁推断 grant。不要把纯值例的通过当作目录访问授权或任意原生能力。

这里是普通显式精确核心解释执行路径，不选择需要完整原生链接kit的 named `pure-typed-exits-v37`；该旧profile在源码安装缺原kit时仍正常E_ENGINE，不伪造旧manifest或放宽。安装验证器对每个纯包先做实际独立check，再确认实际run使用同一受检IR。
