# Bind 0.1：准确更新运行与可视编辑组件身份，保持既有 C 兼容

程序主体是图，不是源码文件。建立工程后，应查询真实当前 Pin、定义、节点并小提交，不能通过重写文件、改 Pin 或编辑数据库代替图操作。Bash 内建的 bind 不是编译器；下面始终使用变量 BIND 指向实际可执行路径。

本页是**开发者源码补充**，不替代[外部入门](../../README.md)和语言参考，不是公开正式二进制安装或生产授权。实验版本仍遵循统一 Bind 0.1 标准。

## 1. 公开源码路径的两处组件修复

V183 公开学习源码的 bind 中，普通可读参数运行适配器的精确 SHA 仍指向较早版本。这里不关闭检查，而是将两个完全相同的严格校验绑定到当前真实 ordinary_readable_run.py：

- 旧 CLI SHA-256：92ce8fea2ee766b4704de884f411bcef20690e5d35a48d7e89295507f5e8af68。
- 当前适配器 SHA-256：3b782afe0e86ab62943711a5a673aa469d682afc1d8718536e4b0f8547c69caa。
- 修正 CLI SHA-256：8c11a275dcf11eaaeb93aabf6e61d23d53a8b77d8c2f37dc2ba6d1220d4ad01f。
- 同时 Studio CORE_CLI_SHA 由旧 CLI SHA 严格绑定到上述新 CLI SHA；修正 Studio SHA-256：839c3cad0c041e8470efe6b256c5455bc95c9ae16cad71ed457a3abccb2e1090。只改变三个精确 SHA 绑定；不改变核心、原门禁、类型检查、旧 Pin 拒绝、业务授权或语言标准。

开发者先按 [V183 公开学习源码说明](../bind-v183-source-local-reviewed-order-commit/README.zh-CN.md) 获取新鲜原始 V183 公开源码投影及两个公共示例库，不应使用已改写的投影、既有业务数据库或旧测试 Store。若原目录已含 Python 缓存等非选件，重新投影到新目录即可，不要删除任何未确认内容。

~~~bash
# REPO: 本地公共 Git 仓库的绝对路径
# V183: 原教程得到的完整 520 文件源码投影目录
# FIXED: 新的、尚不存在的目录
export PYTHONDONTWRITEBYTECODE=1
python3 -I -S -B "$REPO/v24/bind-v186-cli-studio-guard-repair/project-source-repair.py" \
  --base-projection "$V183" --directory "$FIXED"
export BIND="$FIXED/source/bind-public-cli-release-v169-next/bind"
"$BIND" project guide --topic graph
"$BIND" project source-local --help
~~~

验证脚本检查原520个源码路径的完整聚合指纹及两个公共库，且新旧 CLI 只允许出现上述两处相同的 SHA 替换，Studio 仅允许上述一个 CLI SHA 替换；保留原目录、新建独立投影。它不会复制 Core/attestation、业务数据库或任何 Pin，也不会产生安装收据。运行程序仍须使用原教程真正本机构建的 Core/attestation，并按 project source-local 的原局部图模式新建工程。此520文件源码投影不包含完整网页静态资源，不能据此声称完整浏览器工作台已可用。此投影不等于正式安装入口；不要把可导航、源码通过或读到业务规则当成生产批准。

## 2. 正式工具整合时为什么要保留 C 适配器

当前公开学习投影保留的是较早 C 适配器接口；直接用其覆盖 V169 正式版本会回退已经实现的能力。正式整合必须保留四个 V169 实际组件的原字节和精确 guard：

- c_closed_callback_project_cli.py，使用 V169 已知闭合局部函数回调组件；
- c_embedded_array_cli.py，使用 V167 已有固定数组/部分初始化组件；
- standard_language_translation.py，继续校验这两个实际组件的确切 SHA；
- language_translation.py，继续严格校验原标准转换桥。

它们的源代码已经公开，见 SOURCE-MAP.json 的 Git blob 与对应历史路径，包括 [V169 C 局部回调](../bind-v169-c-callback-local-rebind/) 和 [V167 C 部分初始化](../bind-v167-c-partial-initializers/)。该映射列出四个入口及其8个外部原依赖的准确源码锚点，并列出19项整合代码，17项在公共仓库已有字节完全一致的对象，新增的仅为严格身份绑定修正后的 CLI 与 Studio；避免复制同一份代码或混用旧版接口。源码路径图不是安装清单；单独的 C/Python/跨平台研究更新仍须各自完整实测，不应宣称自动全部并入。

外部开发者无需读内部版本史才能入门。正式工具如果缺少对应完整运行时、严格安装验证或匹配的实际测试，停止并使用相应的公开学习路线。不得伪造发行或授权。
