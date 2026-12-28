# Bind hello world (actual Linux x86-64 native preview)

The program body is the JSON graph, not a textual syntax and not a Python
wrapper. Its convenient human projection is:

```text
println("hello bind")
```

`hello-bind.app@1.json` is the actual one-definition app, 279 UTF-8 bytes
including its trailing newline. Its main body is a constant, a stable-ID call
with the named text port, and an End (3 executable expression/control nodes).
`Bind.Console@1.json` is the reusable 469-byte library package. The combined
849-byte bundle links to a 700-byte program graph, with 2 definitions, one
explicit imported capability, and 7 checked IR instructions (3 app, 4 library).
The PNG/SVG diagram distinguishes the user graph from expanding the reusable
library and the externally granted console capability.

## Run

```sh
./hello-bind.elf --allow-host console
```

**Actual stdout (11 bytes, includes newline):**

```text
hello bind
```

Exit status 0. Structured runtime receipt goes to stderr, so the stdout
stream contains *only* program output. The console host adapter uses C11
`write(STDOUT_FILENO,...)` with validated bounded UTF-8 bytes and newline.
The graph supplies neither a file descriptor nor a printf format string.

Without the explicit grant, the artifact refuses the capability (exit 1,
E_FFI_DENIED) and does not print the message; the ordinary JSON error receipt
goes to stdout. The 8 actual runtime cases also verify Unicode/percent
literals, empty text, bound failure without printing, and a closed stdout
pipe returning a structured E_FFI_CALL on stderr.

The actual generated 3 C++ translation units are compiler output and link
to the restricted native runtime. The target does not contain the previous
bytecode interpreter or C++ Bind frontend. This independent preview used
the actual console Bind code generator graph through the verified IR execution
mode, not a handwritten C++ hello program, and the final target is an actual
standalone native ELF. The source front end was executed in Bind and its
output exactly matched an independent translated IR descriptor.

This Linux ELF is not a Windows/Android binary. External I/O is an explicit
effect; output already written to stdout cannot be rolled back.

See `hello-bind.execution.json`, `hello-bind.stdout.txt`, and
`hello-bind.build.json` for verified output and build identity.
