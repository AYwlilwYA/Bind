# Bind

**An AI-native object-graph programming language for semantic constraints and native compilation.**

Bind represents a program as structured definitions, stable references, typed ports, local operations, and activation relationships. The graph is the program body; text, dependency maps, and future visual views are projections.

## Why Bind?

- **Stable definitions and ports**: callers connect to a definition rather than relying on positional argument order or repeated source snippets.
- **One checked program**: the reference bytecode executor and native compiler consume the same checked intermediate representation.
- **Explicit behavior**: typed values, execution contexts, activation, asynchronous work, transactional shared state, and errors.
- **Business constraints**: a separately supplied validation policy can reject a structurally valid change before publication.
- **Host capabilities**: typed C ABI providers and callbacks are explicitly granted; library compatibility is separate from program semantics.

## Latest development source preview: V26

The [V26 incremental source preview](v24/README.md) extends the independently built V24 core and V25 command with closed Sum/Map JavaScript and scalar C target generation, C declaration inspection, actual goal-diff, derived signature Studio editing, and a separately buildable invariant-join type increment. It is not the full historical V26 runtime kit; exact-pinned optional profiles require separately installed verified artifacts. The original V1.1 quickstart below is unchanged.

## Status: V1.1 (experimental)

The initial native implementation targets Linux x86-64. It is implemented in C++20/C11, with a frozen Python reference implementation for differential testing. The full self-hosted compiler, broader standard library, graphical editor, and platform adapters are being developed separately. This is not yet a production-ready replacement for established languages.

## Quickstart

Requirements: Linux x86-64, a C++20 compiler (GCC), C11 compiler, make, Python 3 for tests, and the SQLite shared library.

```sh
cd native
make -j3 all
./build/bind check examples/add.json
./build/bind run examples/add.json --args '{"a":2,"b":3}'
./build/bind compile examples/add.json ./build/add
./build/add --args '{"a":2,"b":3}'
```

Expected result: 5. The native compiler emits an independent ELF on the supported platform; the graph is not interpreted by that executable. The VM separately translates the graph before executing it.

```sh
make -j3 test
make bootstrap BOOTSTRAP_FLAGS=--try-aot
```

The bootstrap target demonstrates a small self-compiling subset; it is not full self-hosting.

See [native result report](native/RESULT.md), [native tools](native/docs/TOOLS-V11.md), [behavior matrix](native/VR95-MATRIX.csv), and the [reference model](bind-vr-frozen-1241/README.md). The V1.1 freeze had 88 unique passing command-line tests and additional native C++ assertions, with two independent 100,000-task compiled workload checks. The original 95 behaviors map to 90 direct equivalents and five intentional safety-interface differences.

## License

Bind is distributed under the [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE). This is a source-available license with MIT-style permissions for non-excluded parties and explicit exclusions for parties defined in the license. It is not OSI-approved open source. See the [original frozen license text](https://github.com/the-shop/mitnc/blob/v1.1/versions/MITNC-1.0/LICENSE).
