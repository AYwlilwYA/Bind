# V28 小白实际操作：新建程序、运行、按稳定节点编辑
在已安装 V28 的 Linux/WSL 终端，从安装根设置：
~~~sh
B=./bind-public-cli-release-v28-next/bind
$B new-project --template hello --directory "$HOME/my-hello"
$B run --source "$HOME/my-hello/main.bind.json"
~~~
返回 hello bind。新目录必须不存在，不覆盖旧项目。无需手写JSON或哈希。

下一份真正可编辑的**稳定NodeID**练习（先看固定例和独立教程规则，再明确使用它）：
~~~sh
$B new-project --template add --describe
$B new-project --template add --demo-policy add-three-cases-v1 --edit-profile node-edit-v1 --directory "$HOME/my-node-add"
python3 bind-public-cli-release-v28-next/studio.py --workspace "$HOME/my-node-add/workspace.json" --allow-run --allow-commit
~~~
在同一台机器的浏览器打开终端显示的localhost网址。运行该练习目录的README中给出的 a/b 输入，查看共享定义。点击流程中的“检查稳定节点”，从真实持久ID查看目前位置、前后关系和子树；插入前/后、替换或删除后先预览，独立测试通过才允许提交，原ID不会随数组下标漂移。业务错误、陈旧版本拒绝；删除的ID不能复用。打开网页并不是访问互联网。
另有旧工作区明示 node-fork 流程，先计划只读再明确新目录（不是直接升级原DB），原规则/旧历史不改。未支持的迁移会拒绝。

## 高级类型/循环的解释及原生明确profile
默认核心仍是原稳定核心，避免现有host/兼容项目被默默改变。新的高级纯值统一核心和匹配direct native可显式使用：
~~~sh
C=./bind-v30-unified-core/bind-core-unified
CS=626cea87e5b4e6993f08cc2ea5333e09c0e456908c582dc85ceea7b965cef72c
$B check --source bind-v30-unified-core/fixtures/cross-filter.json --core "$C" --core-sha256 "$CS"
~~~
这个例子实际使用 record、静态字段、break/continue。编译器能在静态阶段拒绝拼错的常量字段；运行合法数据时可直接编译真实x86_64纯值机器码。不能认为所有现有外部宿主/Float/JS/C profile支持这些新节点。AI可查询 reference/updates-v28.json 的明确范围。
