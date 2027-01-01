# 将母编译器生成的四个目标程序运行成原生 ELF

This is a reproducible, bounded native-target example. It does **not** claim that this historical compiler has an independent machine-code backend or that the entire compiler is self-hosted.

本例接续 [MAINTENANCE.md](MAINTENANCE.md)。母编译器的程序图已真实完成记录字段类型检查修复。这里使用它实际生成的 C++ 描述，交给原公开历史构建器和 GCC 14.2，生成 Linux x86-64 ELF，再运行目标程序。四个目标都已经实际通过；无效目标不进入构建。

## 1. 准备实际接受的母编译器工作区

先按维护文档，从本目录的 `mother.bind-graph.json` 和自己审核的独立规则建立工作区。设置以下绝对路径：

```sh
set -euo pipefail
BIND=/path/to/installed/toolkit/bind-public-cli-release-v169-next/bind
REPO=/path/to/Bind
WORKSPACE=/path/to/your/accepted/mother/workspace
PIN="$WORKSPACE/pin.json"
STUDY="$PWD/mother-native-study"

# 新目录，避免覆盖原工作区或之前的构建。
mkdir "$STUDY"
mkdir "$STUDY/fixtures" "$STUDY/results"
```

`PIN` 必须是你自己的当前接受版本，其源图 canonical SHA-256 为：

```text
af55692ccc4ec292504addcc8e9273066247a7b44a184a70a7b464f5a5847621
```

历史验证工作区称为 r2；从这个已修复的源码新建工作区会得到你自己的新版本号，不要复制历史工作区的 Pin 或审批。

验证环境：

```sh
g++ --version
g++ -dumpmachine
```

实际验证使用 **Debian GCC 14.2.0-19、x86_64-linux-gnu**、Python 3、GNU binutils。其他环境需要独立验证，不假设原生结果已经通过。

## 2. 只获取历史构建器及固定运行时

历史公开 Git 对象 `3422b25868323474e83e22895dacc75061d6859e` 中的 [build_generated_units.py](https://github.com/AYwlilwYA/Bind/blob/3422b25868323474e83e22895dacc75061d6859e/selfhost/experiments/build_generated_units.py) 是原先用于构建母编译器生成的多编译单元 C++ 描述的工具。它不重新编译 Bind 程序图为另一份 C++，也不链接旧前端或 VM 指令解释器。

在完整 Git 历史的仓库里执行以下命令。若 `git cat-file` 报历史对象不存在，先取得原公开提交；不要用其他版本的运行时替代。

```sh
OLD=3422b25868323474e83e22895dacc75061d6859e
git -C "$REPO" cat-file -e "$OLD^{commit}"

git -C "$REPO" archive "$OLD" \
  selfhost/experiments/build_generated_units.py \
  selfhost/include/aot_support.hpp \
  selfhost/include/heap.hpp \
  selfhost/include/ir.hpp \
  selfhost/include/selfhost_codegen_support.hpp \
  selfhost/include/value.hpp \
  selfhost/include/value_ops.hpp \
  selfhost/src/frontend_detail.hpp \
  selfhost/src/heap.cpp \
  selfhost/src/json.cpp \
  selfhost/src/value_ops.cpp | tar -xf - -C "$STUDY"

# 校验全部固定输入，而不是只检查构建器名字。
(
  cd "$STUDY"
  sha256sum -c <<'SHA'
755bff760b6e07ea77019249aea4cb5c0b0c3d27b64f70fa867a6489cb56f89b  selfhost/experiments/build_generated_units.py
81e8c689b506dd59cbf710a7e42e3761c14e822f6bc149a1b2131f701260c67f  selfhost/include/aot_support.hpp
d62b9d638a670cc20b3abcc0ca7466ae3a6025444135b1b3825baab9117cd2bc  selfhost/include/heap.hpp
195951d302d63f4034ef0f1f3e7964e4ed33f3b438e75108153988bae181ebcb  selfhost/include/ir.hpp
cb7ade6188ca2267e2ddde1b5737028ff2b9925a3aa3497305f01939bab2dcb6  selfhost/include/selfhost_codegen_support.hpp
fa204d52da74e006bef28ce405b133008a21da299501b568516f5de2ec304db8  selfhost/include/value.hpp
529221ebb3bc2880a6b1e73d5a6690534c01f5605a33be0ef298ddd736b45266  selfhost/include/value_ops.hpp
12ba7943118786d9219eed116186d7700df83d39ea603ada801ae5dd1db640dc  selfhost/src/frontend_detail.hpp
c0d4cc818446eda05521fdb38d56267c15f31d5a5730f72509a0bebaea6c453b  selfhost/src/heap.cpp
d1a533a8711245a3c0ca613c0cbe92748cb9de511e62076e49541ddf358ba4c0  selfhost/src/json.cpp
63229f95818e641712256c871c88cf5051870d2a3f8a6fc51560f725118e99a8  selfhost/src/value_ops.cpp
SHA
)
```

这 11 个文件是原构建器和它使用的同步运行时依赖闭包。没有异步 provider、宿主权限授予或任意第三方库。

## 3. 从接受的 Bind 程序图取得真实编译结果

历史合法组合程序和三个独立合法目标来自旧公开 Git 对象。下面只准备母编译器的输入数据，不修改母编译器程序图：

```sh
RESEARCH=956fb55d0dd16e81df6ecf5cf0b51186e97ebad6
git -C "$REPO" show "$OLD:bind-vr-frozen-1241/examples/legacy_combined.json" \
  > "$STUDY/fixtures/legacy-combined.json"
for name in add-field preserve-field replace-type; do
  git -C "$REPO" show "$RESEARCH:v24/bind-mother-record-put-research/cases/$name.json" \
    > "$STUDY/fixtures/$name.json"
done
(
  cd "$STUDY/fixtures"
  sha256sum -c <<'SHA'
69b440474fd490693139b414f96bbe6d703b366e47d115a09087f71c7fc8ec94  legacy-combined.json
c4592ece7d4136976c11adf1569bc4b4233e8fd0967dd3e0e083e21762041306  add-field.json
f09cea523359956b2b5ddf0b1e87edab1e856fc55a6a583979fee4a2ec965131  preserve-field.json
f51ba252bf674c4db7e93ecb9770e5060a80b38a41c9521aa61934119f6e7c28  replace-type.json
SHA
)
```

用当前接受的母编译器运行各个输入。Python 只负责把目标程序包装为输入数据，再将实际返回的编译描述提取成新文件；不生成或重写母编译器输出的 C++。

```sh
for name in legacy-combined add-field preserve-field replace-type; do
  python3 - "$STUDY/fixtures/$name.json" <<'PY' > "$STUDY/fixtures/$name.args.json"
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    source = json.load(f)
print(json.dumps({"profile": "sync", "source": source}, ensure_ascii=False))
PY
  (
    cd "$WORKSPACE"
    "$BIND" project run --pin "$PIN" --args-file "$STUDY/fixtures/$name.args.json"
  ) > "$STUDY/results/$name.compiler.json"

  python3 - "$name" "$STUDY/results/$name.compiler.json" <<'PY' > "$STUDY/results/$name.descriptor.json"
import hashlib, json, sys
expected = {
    "legacy-combined": "ac57dffe26381201648d0cb21c28ed76633d14ab523838bce5319326619acba7",
    "add-field": "3c6cb67a754f8834f7bf57abb003b21b78ebb05a42c2e75d8b8da6fd0d3a9aeb",
    "preserve-field": "76ab28ad432227c2c5bf7029afca0f5b21ad85a4d530149ef2ad3b86b3b14a20",
    "replace-type": "ee4005cdad447e23077cadbe132116b0272148de6f189dc6f225af7522717061",
}
with open(sys.argv[2], encoding="utf-8") as f:
    report = json.load(f)
assert report["ok"] and report["core"]["ok"]
assert report["program"]["source_sha256"] == "af55692ccc4ec292504addcc8e9273066247a7b44a184a70a7b464f5a5847621"
descriptor = report["core"]["value"]
assert set(descriptor) == {"ok", "kind", "runtime", "source", "units"}
assert descriptor["ok"] and descriptor["kind"] == "cpp"
assert descriptor["runtime"] == "bind-selfhost-cpp-v1"
canonical = json.dumps(descriptor, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
assert hashlib.sha256(canonical.encode()).hexdigest() == expected[sys.argv[1]]
print(canonical)
PY
done
```

若任一步拒绝或哈希不一致，请停下排查，不要修改生成内容来凑结果。四个完整描述的 canonical SHA 是实际已验证的编译产物身份，与新工作区的 StoreID/Pin 无关。

## 4. 构建 ELF，并实际运行

以下是原历史构建器的真实命令接口。在每个新目录使用单任务构建，不需要发布或下载预编译二进制：

```sh
for name in legacy-combined add-field preserve-field replace-type; do
  target="$STUDY/results/$name"
  mkdir "$target" "$target/run"
  PATH=/usr/bin:/bin python3 -I -S -B \
    "$STUDY/selfhost/experiments/build_generated_units.py" \
    "$STUDY/results/$name.descriptor.json" "$target/program.elf" \
    --runtime-root "$STUDY/selfhost" --timeout 240 --jobs 1 \
    > "$target/build.json"

  readelf -h "$target/program.elf" > "$target/elf-header.txt"
  nm -C "$target/program.elf" > "$target/elf-symbols.txt"
  printf '{}\n' > "$target/run/args.json"
  (
    cd "$target/run"
    PATH='' "$target/program.elf" --args-file "$target/run/args.json"
  ) > "$target/native-result.json"
done

python3 - "$STUDY/results" <<'PY'
import json, pathlib, sys
root = pathlib.Path(sys.argv[1])
expected = {
    "legacy-combined": {"before": 16, "after": 26},
    "add-field": "tea",
    "preserve-field": 7,
    "replace-type": "tea",
}
for name, value in expected.items():
    result = json.loads((root / name / "native-result.json").read_text())
    assert result["ok"] and result["mode"] == "native_aot"
    assert result["value"] == value and type(result["value"]) is type(value)
    print(name, "PASS", result["value"])
PY
```

只使用上面四个已审核的合法描述。原构建器不是执行任意来源 C++ 的安全沙箱；不要把不受信任的描述交给它。预期的 ELF header 为 ELF64、AMD64，符号表具有生成函数（例如 `bind_selfhost_fn_0`），不应出现旧前端 `bind::lower(` 或解释器 `VM::Impl::step(`、`bind::VM::call(`。构建回执同时核对每个实际生成单元的内容哈希。不要假定不同系统或者编译器会得到相同 ELF 文件字节。

## 已实际确认的结果

| 原生程序 | 实际返回 | 生成单元数 | 执行步数 |
|---|---|---:|---:|
| legacy-combined | `{"before":16,"after":26}` | 14 | 139 |
| add-field | `"tea"` | 2 | 10 |
| preserve-field | `7` | 2 | 10 |
| replace-type | `"tea"` | 2 | 10 |

四个全部是实际 Linux AMD64 ELF 执行，返回 `mode:native_aot`；步数为该运行时的执行计数，不是跨语言性能比较。历史输出的独立参考记录位于 [旧公开 Wave4 结果](https://github.com/AYwlilwYA/Bind/blob/3422b25868323474e83e22895dacc75061d6859e/selfhost/stage2-evidence/contract-wave4-summary.json)，三个记录目标的独立语义见 [EXPECTATIONS.json](../bind-mother-record-put-research/cases/EXPECTATIONS.json)。

另外两个非法目标 [missing-field](../bind-mother-record-put-research/cases/missing-field.json)、[wrong-return](../bind-mother-record-put-research/cases/wrong-return.json) 已由实际修复后的母编译器分别拒绝，返回 `E_REF`、`E_TYPE`；不会提供给构建器。原接受图、独立 Gate 与版本历史在这轮构建中保持不变。

**范围：** 真实历史 Bind 母编译器的已接受图 → 它实际生成的 C++ 描述 → GCC14.2 编译和固定同步运行时 → 四个实际原生目标。不是独立直接机器码生成、完整自举、全语言/all-input 证明、性能结论、签名安装包或生产权限。完整母编译器公开本机源码学习路线仍需要独立核验。
