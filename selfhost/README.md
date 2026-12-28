# Bind self-hosting preview (2026-12-28)

The original V1.1 native compiler remains in the sibling native directory. This preview contains the tested Bind-authored checker, linker, lowerer and code generators. A program object graph is the source of truth; the linked projection, textual conversion, and native code are derived.

## Verified checkpoints

- Wave 1: 49 definitions, identical two independent native compiler ELFs and generated code. Changing a real compiler rule changed the fixed point and the same held-out output (26 to 12).
- Wave 2: 67 definitions, direct rank-1 generics, multiple exits, resource checks. Both upgraded self-compilations produced identical output; the older emitter was initially distinct. Five independent native targets and 51 execution scenarios passed.
- Wave 3: 79 definitions, closures/heap/dynamic calls/effects. 80 compiler-authored translation units; two independently built ELFs byte-identical.
- Wave 4: **115 definitions in five original packages, 116 translation units**, integrated ordinary Bind linker/checker/lowerer/sync and async codegen. Actual Stage1 and Stage2 rebuilt the original bundle, each 50,420,270 dispatches; generated units and full ELFs byte-identical. The compiler produces actual native targets; no old C++ source lower, linker, or VM dispatch is embedded in the generated compiler. Independent tests cover original closure behavior, new mixed async/atomic/closure workload, true C callback authorization and denial, and stable ports. The bundled standard-library sample produced 23 verified fields.

Original machine-readable result receipts are under stage2-evidence/master*-proof/result.json. Independent fourth-wave summary is stage2-evidence/contract-wave4-summary.json. The original full-wave1 root regression was 88 unique CLI tests and 11 C++ executable tests.

The underlying C/C++ runtime and system compiler are still used. The host ABI is explicitly scoped; later native standard-library and console profile prototypes are separate, not silently enabled by the Wave4 master. OS scheduling/durable recovery and stable-port transaction prototypes have independently tested migration patches under ../experimental/. Java/Android full native integration, complete platform libraries and arbitrary C/Python migration remain unfinished.

## Source bootstrap

Linux x86-64, GCC/G++ C11/C++20, make and Python 3; SQLite runtime library for legacy tests. The ordinary native V1.1 seed is used to bootstrap a compiler once; do not confuse that initial build with the two verified subsequent self-compilations.

From this directory:

```sh
make -j2 all
mkdir -p build/selfhost-bootstrap
python3 - <<'PY'
import json
from pathlib import Path
source=json.loads(Path('compiler/wave4-drafts/master.linked.json').read_text())
Path('build/selfhost-bootstrap/seed-args.json').write_text(json.dumps({'source':source,'profile':'sync'}))
PY
build/bind run compiler/wave4-drafts/master.linked.json --args-file build/selfhost-bootstrap/seed-args.json --budget 1000000000 --max-frames 4096 > build/selfhost-bootstrap/descriptor.json
python3 experiments/build_generated_units.py build/selfhost-bootstrap/descriptor.json build/selfhost-bootstrap/compiler --jobs 2
```

This public recipe is a seed bootstrap using the same linked source and fixed builder. The archived Wave4 evidence instead used the previous genuine Wave3 native compiler as its seed, then two independent self-builds from the original bundle. It is expensive; allow minutes per compiler build.

Use the compiler directly via the transport/build CLI:

```sh
python3 experiments/selfhost_cli.py --compiler build/selfhost-bootstrap/compiler --interface source-profile --profile sync check examples/bootstrap_sample.json
```

For async targets the host must provide compatible build objects and explicit SHA lock and grants. The archived provider-lock.json is evidence of this GCC environment; it is not a license to accept arbitrary local objects or a declaration that another compiler build will have the same hash.

The C11 graph bridge and semantic catalog are separate verified experiments. Source generators in compiler construct program objects only; they do not implement the target language semantics. Mechanical projections are not independently editable source copies.
