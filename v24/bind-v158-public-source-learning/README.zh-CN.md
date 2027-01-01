# 从 GitHub 运行 Bind V158 对应的公开源码学习版

Bind 的程序是图，不是某个文本文件。第一次写程序用简短文本草案；通过规则后，真正的程序保存在图数据库中。之后用稳定的定义/节点/端口身份查询和修改，预览、门禁、提交成功后使用新 Pin。不要整图重写，不要直接编辑 SQLite。

本页是公开源码学习路线，不是 V158 正式安装包。实际从完整公开 Git 对象核对 500 个源文件、97 个编译器构建输入及一个示例库，在 Linux x86-64 使用 GCC 14.2 本机构建成功，独立确认的两条规则首次运行返回 Hello, Bind!。随后真实图改为第2版、稳定节点身份不变，错误修改和旧 Pin 均拒绝；同一明确泛型库的库存更新、缺键和重复键3个案例实际通过。它是自己构建的学习版，不是正式安装。

## 1. 准备（Linux x86-64）

需要 Python 3.11+、Git、GCC/G++ 及其开发头文件、make、sh、patch、zlib 开发文件和静态 libz，至少额外 2 GiB 磁盘空间、建议 4 GiB RAM。Windows 用户先在 Linux 环境（如 WSL2 Linux x86-64）准备对应工具。不是直接运行 Windows EXE，也不需要下载私有安装包。

在终端执行（完整克隆，不用 GitHub 的 Download ZIP，也不用浅克隆）：

```bash
cd "$HOME"
git clone https://github.com/AYwlilwYA/Bind.git bind-public
cd "$HOME/bind-public/v24/bind-v158-public-source-learning"
printf '%s  %s\n' \
  b7e10a2eca299fe008daa04fb3dc9149a08ce3ddc39048041e939995da726d70 projector.py \
  beadd6afc0d498e9a22af3eedb4462b0fa4f82c165ad3b41960c11d74a55ebfa overlay-map.json | sha256sum -c -
```

## 2. 本机编译并建立第一个练习程序

新目录必须不存在。脚本从两个固定的公开 Git commit 读取真实源码、核对每个 Git 对象和编译输入，然后调用原有本机构建器。不同本机编译器可能产生不同核心哈希，脚本只认证该本机核心，不伪装官方核心。

```bash
python3 -I -S -B projector.py \
  --checkout "$HOME/bind-public" \
  --directory "$HOME/bind-learning-v158" \
  --map "$PWD/overlay-map.json" \
  --map-sha256 beadd6afc0d498e9a22af3eedb4462b0fa4f82c165ad3b41960c11d74a55ebfa \
  --cc /usr/bin/gcc --cxx /usr/bin/g++
```

脚本首先构建本地核心，然后给你阅读两条独立练习规则；只有你自己输入 ACCEPT，才会建立新的练习图并执行。应返回 Hello, Bind!。不确认则只保留未接受草案。发生错误时先停止，检查新目录的 logs，不覆盖旧目录。只想提取源码可用 --materialize-only 替代编译器参数，不执行程序，不能当作安装完成。

## 3. 使用自己的程序图

注意 Bash 自带名为 bind 的命令，不是 Bind。后续始终使用真实绝对路径：

```bash
export LEARN="$HOME/bind-learning-v158"
export BIND="$LEARN/source/bind-public-cli-release-v158-next/bind"
export LOC="$LEARN/work/project/locator.json"
export PIN="$LEARN/work/project/pin.json"
export PYTHONDONTWRITEBYTECODE=1
"$BIND" project source-local run --locator "$LOC" --local-pin "$PIN" \
  --args-text "$LEARN/work/args.bind"
```

查看图而不是重读整个程序文本：

```bash
cd "$LEARN/work"
printf '%s\n' '{"relation":"standard-definitions","max_bytes":8192}' > defs.json
"$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" --request-file defs.json
```

得到真实 DefID 后，用 node-list 查询局部节点，必要时再用 node 查询指纹/数据、standard-refs 查询调用关系。只有支持的节点替换才使用 preview、commit；提交成功后另存一个新 Pin。旧 Pin 不代表当前图。当前学习路线只承诺精确同型叶节点替换、已确认的比较操作和有限只读影响分析；其他结构编辑以工具实际拒绝为准。

学习版额外带一份明确公开的 MapPatch 包源码，位于 work/libraries 中。新项目草案可写：

```bind
use("Bind.Data.MapPatch@1::apply", "patch", {"T":{"record":{"quantity":"i64","revision":"i64","status":"text"}}})

def main(base: Param("patch", "base"), changes: Param("patch", "changes")) -> Returns("patch"):
    return patch(base=base, changes=changes)
```

新项目仍需独立规则、真实 attestation 和实际 review，计划命令指定 --library-dir "$LEARN/work/libraries"；实际工具会形成明确的包锁。不要省略库目录冒充正式安装的自动 catalogue。这个确切记录类型的 typed MapPatch 样例在实际本机学习版通过3个独立案例；失败结果没有部分更新。

正式安装版的全部普通 project 工作流、自动 catalogue、复杂结构编辑、因果流程图修复、C ABI native 和正式 LLVM 优化不是本页的承诺。不能用伪造 PACK-MANIFEST 或替换 core 哈希获得这些能力。以后安装正式版本请另行核对真实版本收据，不自动迁移已有学习项目。

## 可选：独立复现图编辑与泛型库练习

上面的首次运行成功后，可从仓库本目录运行随附的 graph_typed_test.py，指定学习目录和全新测试输出目录。它创建新的合成练习、明确独立测试规则并验证真实图提交和库操作，不会修改你的已有工程。

~~~bash
python3 -I -S -B graph_typed_test.py "$HOME/bind-learning-v158" "$HOME/bind-learning-v158-test"
~~~
