# Bind 0.1 图形入门练习
图形入门：同一个 add 被调用三次；两条练习语句供真实复制和移动，最后一次调用返回相加结果。

本项目没有新增语言规则。使用同一个冻结标准现有 graph-move 编辑能力；默认图形工作台只预览；可选本机明确授权当前练习小提交，不授予运行或批准。四条演示规则需要你明确接受，它们不代表正式业务批准。

终端在本项目目录。若 bind 命令未安装，把 B 设为发行包实际 bind 路径（双引号不得省略）。

~~~sh
B="/实际安装目录/bind"
# 已接受四条独立演示规则。
python3 "$(dirname "$B")/studio.py" --workspace workspace.json
~~~

终端给出 127.0.0.1 地址，打开自己的浏览器。Ctrl+C 停止工作台。默认仅预览。需要真实小提交时 Ctrl+C 停止旧工作台，在启动命令后加 --allow-graph-commit。静态检查通过后，点击“复核这份候选”，再点击“确认小提交并运行原业务门禁”，原规则全部通过才更新。不得擅改原独立规则；不要加 --allow-run 或 --allow-commit。

## 1. 展开共享定义与调用
选择 Starter@1::add，点击展开，看到 a、b 和返回相加结果。点击“查看真实调用处”，三处共享同一 add。进入任意实际调用所在函数仍是原定义，不复制函数。

## 2. 练习 add(a, middle, b)
在增加共享输入端口区域输入 middle，类型 i64，展示位置1。读取每个真实调用缺槽，三处都明确填0；不填时预览拒绝。点击预览所有显式绑定。此练习不使用新参数来改变原结果，旧a/b真实求值顺序保持。未提交，刷新后仍是原签名。

## 3. 复制与移动
展开 Starter@1::main，在稳定节点列表选根 block（路径 body）。从复制源区域选 scratch 的 bind 语句，按 Ctrl+C，选同块真实空隙，Ctrl+V，给明确外部 a/b 选择目标同一 a/b PortID，再按实际检查预览。图复制新增独立局部身份。

再选里面有 demonstration 声明的内部语句块（初始路径 body/1/body，接受复制后路径可能移动；以真实积木为准），在移动区起始和结束均选唯一 bind，标记移动来源。展开根 body block，选最后 end 前的空隙，读取真实移动计划并检查；这次不复制，原稳定身份保持。

## 4. 只调整显示顺序
展开 add 或 main，在参数显示顺序区域将 b 向上，再预览完整显示排列。原编译器核实机器wire、IR、原调用求值顺序保持；尚未提交。

## 5. 从原接受版本运行并编译
另开终端进入项目目录，仍用前面的 B 路径。默认 pin.json 固定初始接受版本；若已明确接受小提交，先取得最新已接受版本另存 current-pin.json，再编译。未接受候选不能冒充当前版本。
~~~sh
"$B" check --workspace workspace.json > current-check.json
python3 -c 'import json; print(json.dumps(json.load(open("current-check.json"))["program"]))' > current-pin.json
"$B" run --workspace workspace.json --pin current-pin.json --args-file input.json
"$B" compile-large-workspace --workspace workspace.json --pin current-pin.json --output app.elf --manifest app.manifest.json
./app.elf --args-file input.json
~~~
run 的 core.value 与独立 app.elf 的 value 都应为 5；实际编译要求受支持 Linux x86-64 工具链。若只看到候选静态通过，不代表旧业务案例已重新运行。

四个原演示规则：
- {'a': 2, 'b': 3} → 5
- {'a': -2, 'b': 5} → 3
- {'a': 0, 'b': 0} → 0
- {'a': 5, 'b': -8} → -3
项目唯一可写程序权威是 program.sqlite；app.bind.json 是初始种子，不再是被编辑工作区。历史 pin 不能用新内容冒充。
