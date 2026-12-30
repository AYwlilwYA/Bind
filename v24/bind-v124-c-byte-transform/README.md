# V124 bounded C byte transform <-> ordinary Bind 0.1

Candidate additive compatibility component; no new language rule, core, target, Store or business approval. Uses actual existing pinned libclang19 AST, C LP64 canonical signatures and exact previously shipped direct standard constructor. Original C caller success domain explicitly locked to source: length 0..1024, valid stable readable input and writable output >= input length, disjoint nonempty spans, no concurrent observation, no arbitrary pointer validity claim. One pure closed function of exact original signature, two private counters, one monotonic scan loop; at most one output store followed by exact writer increment per conditional path, no other write/alias/escape/read of output, no host/effects. Strict original C numeric byte domain and no UB equivalence claims. Semantic input list<u8> -> result list<u8>, stable DefID derived from C USR + explicit namespace, one stable PortID. One input load per iteration widened once to U64 local (total for all u8), then checked narrow only when original byte appended (also total), preserving C byte value and V122 existing native local constraints. Initial actual ordinary byte-typed local was accepted by standard but V122 target explicitly refused; retained separate preliminary proof, no target/core relaxation. Original C length counter represents graph list length; no second authority. Original C code immediately writes caller output (only compare ordinary successful admitted domain); Bind direct ABI different, explicit cap/fuel/status and transactional failure untouched.

Install only original byte_transform.py, translate.py and own examples/docs under kit/bind-v124-c-byte-transform. Current exact kit path and active CLI required, no external SDK/download. Use explicit standard conversion helper (not registered in ordinary CLI yet):

    python3 -I -B /path/to/kit/bind-v124-c-byte-transform/translate.py import --kit /path/to/kit --cli /path/to/kit/bind-public-cli-release-v100-next/bind --source example/filter.c --contract example/contract.json --package Demo.CByteTransform --version 1 --output imported
    python3 -I -B /path/to/kit/bind-v124-c-byte-transform/translate.py export --kit /path/to/kit --cli /path/to/kit/bind-public-cli-release-v100-next/bind --source imported/source.json --base imported/source.json --origin imported/origin.json --expect-origin-sha "$(sha256sum imported/origin.json|cut -d' ' -f1)" --output regenerated

Import emits source.json single authority and pinned representation origin; independent actual standard preflight, not business acceptance. Reverse reads current canonical authority, never previous C source/body/literal replay, validates original registry/ABI and actual independent libclang AST reimport exact current graph. Current threshold edit 32->9 generated actual C and independently authored reference and reimport exact. Only constrained structural form; arbitrary edit shape explicitly refused. Origin map keeps identity and role/provenance hashes, not previous C body/value. Actual original and edited 34 each, 19/34 changed outcomes, original GCC14/UBSan, graph-derived natural C/GCC14/UBSan, independent Python bytes, Bind VM and independently checked IR equality (including steps). Actual original/edited direct V122 ET_REL machine objects (same stable symbol, differing semantic bodies), two real no-libc static ELF external C callers directly invoke machine code and separately compiled original reference C only as test oracle, all actual output bytes/length/tail/fuel and exact/one-less/short-cap/metadata controls pass. No runtime interpreter or generated application C in emitted Bind object. No original accepted project/Store created in this phase. Exact previous V123 ordinary project gate target unchanged and remains an explicit separate approved workflow.

Actual 19 compile-valid source negatives, 7 contract rejects, 4 inverse structure refusals, 2 standalone wrapper pin/output refusals. Prior V105 structured converter exact current source and actual inverse. All formal V100 2978 files byte/mode exact. Scope not arbitrary C, arbitrary raw pointer/alias/in-place writes, kernel boot, or general C return ABI. Published component original code/docs/own examples only; proof binaries and temporary receipts local.

## Bind 0.1 普通命令入口
在本版正式安装目录，将 `bind` 放入 PATH 后，先把 C 文件和这份明确的有限输入/输出合同放入自己的工程目录。下面不会执行 C 源文件，也不会创建已批准工作区；只将受支持的 C AST 转成通过普通 Bind 静态检查的程序图。

```sh
bind c-byte-transform import --source filter.c --contract contract.json --package Demo.CByteTransform --version 1 --output imported
```

回译通过检查的 Bind 图时，保留最初的 `source.json` 和 `origin.json`。由 import 返回的 origin SHA 明确锁定原身份；已有输出目录不会覆盖。

```sh
bind c-byte-transform export --source imported/source.json --base imported/source.json --origin imported/origin.json --expect-origin-sha <原始摘要> --output generated
```

如果修改 Bind 中的程序图，请把 `--source` 改为实际修改后的图导出路径。`--base` 仍然是原始图，不是第二个程序主体。现在只支持文档列出的明确有限 C 字节变换；独立业务合同、普通工程接受和原生运行需要原有检查和授权。
