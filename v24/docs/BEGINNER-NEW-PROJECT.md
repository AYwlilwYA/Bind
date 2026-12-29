# Bind：从零开始建好第一个项目

这一页适合还没学过编程的人。先按发行包安装说明完成解压和运行。当前实测是 Linux x86-64 / WSL 可用的工具链范围；不要把本地 Python 入口当成已验证的 Android 或任意平台原生支持。只用自己的终端，不需要网站账号或联网。

## 1. 打开终端，找到 Bind

在发行包的实际公共 CLI 目录找到 bind 和 studio.py。下面用 bind 代表该可执行文件；如果没有加入 PATH，直接用它的实际完整路径执行。比如执行该目录下 ./bind --help 可以看到可用命令。不要把发行版目录和自己的项目目录混在一起。

## 2. 第一个程序

在你想放练习项目的父目录运行：

~~~sh
bind new-project --template hello --directory my-hello
cd my-hello
bind run --source main.bind.json
~~~

第一次命令会先真正检查和运行模板，再新建文件。目录必须不存在，不覆盖旧项目。运行回执里的 core.value 是 "hello bind"；这是函数的返回值，不是自动向外部控制台打印。README.md 会告诉你下一步，不需要你手写 JSON，也不需要你自己算哈希。

## 3. 练习输入和函数

回到项目父目录，另建一个加法练习：

~~~sh
bind new-project --template add --directory my-add
cd my-add
bind run --source main.bind.json --args '{"a":2,"b":3}'
~~~

core.value 应该是 5。a、b 是输入端口，把值换成其他整数，例如 -2 和 5，结果应为 3。--args 后的引号把这组输入作为一个参数给程序；复制这两组例子即可。当前模板里 main 把 a、b 连到共享 add 函数，真正的加法只定义一次。

## 4. 从运行转向可视化开发

普通文件模式支持检查、运行和只读图形查看。此时没有批准的可写工作区，不要把查看当作发布改动。想学实际可编辑小提交，先在终端查看完整示例规则：

~~~sh
bind new-project --template add --describe
~~~

你会看到固定练习规则：2+3=5、-2+5=3、0+0=0。这不是全部输入的证明，更不是你的真实业务规则。愿意接受这些练习规则才执行：

~~~sh
bind new-project --template add --directory my-add-edit --demo-policy add-three-cases-v1
cd my-add-edit
bind run --workspace workspace.json --args '{"a":2,"b":3}'
~~~

这里只生成一个可写程序数据库 project.sqlite 和定位文件 workspace.json，完整示例策略另存在 demo-policy.json。没有重复留一份可写 main.bind.json；以后都用 --workspace 来操作同一程序权威。

想打开图形工作台，用安装目录的 studio.py 实际完整路径：

~~~sh
python3 /实际安装目录/studio.py --workspace workspace.json --allow-run --allow-commit
~~~

终端显示 http://127.0.0.1:... 后在本机浏览器打开。只在你想让网页运行和提交时使用这两个权限参数；仅查看时不要加。展开 main，再展开所调用的 add。同一个 add 只有一份实现。修改先预览，检查受影响对象，再明确提交；有限示例、类型与引用检查失败时不会更新工作区。历史版本保留。当前平台实际验证为本机 HTTP/工作区，真实浏览器触屏体验并非本功能测试范围。正式业务项目不能自动套用这三个练习用例；先独立明确实际需求和约束，再用原有真实工作区初始化及审批机制。

注意：当前版本是开发中的语言。标准库、更多原生类型和复杂平台能力按发行说明支持；不要以入门两程序运行成功推导所有高级能力。
