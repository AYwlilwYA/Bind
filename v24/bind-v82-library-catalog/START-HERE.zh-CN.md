# 第一次使用 Bind 库

**先分清你有什么：**
- 已完整安装 V61：可以按下面步骤直接找到库、生成版本锁并运行。
- 只有 [GitHub公开源码](https://github.com/AYwlilwYA/Bind/tree/a5697d6c6e3f7ce81decd2d9e6f36e05533e8546)：可以查看/复制已经确认的准确库源码，但不能把源码克隆当作完整运行时。请看[源码和安装范围](源码与安装范围.zh-CN.md)。

## 例子：库存批量更新，不重建每行的五个字段

原五项库存只修改编号0与3的库存数量，删除原编号1、加入编号10，按显式掩码选择部分记录。我们使用V61新增真正普通泛型库 **Bind.Sequence@1**。库负责对齐、取指定位置、批量替换、插删；业务程序只修改stock字段，原name、price、active等未变。整个例子是已核实的合成教学库存，不是真实客户数据。

在本目录，先查库：

    python3 catalog.py search 序列
    python3 catalog.py show Bind.Sequence@1

再准备自己的临时工程目录（ROOT替换为实际完整V61安装根）：

    ROOT=/你的/Bind-V61-完整安装
    BIND="$ROOT/bind-public-cli-release-v61-next/bind"
    WORK="$(mktemp -d)"
    APP="$ROOT/bind-v80-stdlib-sequence/fixtures/business.json"
    python3 catalog.py stage --root "$ROOT" --directory "$WORK/library" Bind.Sequence@1
    "$BIND" package-lock --package "$APP" --package-entry apply --library-dir "$WORK/library" --output "$WORK/library.lock.json"
    "$BIND" run --package "$APP" --package-entry apply --library-dir "$WORK/library" --library-lock "$WORK/library.lock.json" --args-file demo/args.json

检查输出 core.value（完整预期也在demo/expected.json）：

- 更新后SKU顺序：0、10、2、3、4。
- SKU 0 的 stock=0（price仍为100），SKU 3 的stock=97（price仍为103）。
- 明确删除SKU 1；选中0、2、4，其余10、3保留在另一结果中。
- 这是实际V61默认核心运行的结果，不是示意输出。

想把它变成可持续维护的统一标准工程、按原27条独立规则检查并编译？看[完整运行步骤](运行原库存例.zh-CN.md)。想查其他库？看[标准库目录](标准库目录.zh-CN.md)。

Bind 0.1 是语言标准，V61是实现版本。此目录辅助只是本地找库和复制准确源包，不自动取得宿主权限或修改旧项目。
