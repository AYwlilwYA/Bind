# Bind standard library and library compatibility, first stage-2 increment

These are ordinary editable Bind package definitions, not special compiler
branches. Each package is data at an exact coordinate. Calls supply stable
port IDs and refer to exported stable definition IDs. Native linker resolves
one immutable supplied package version and rejects missing/non-exported targets.
No registry fetch, latest-version resolution, implicit grant, account access or
generated machine pointer is involved.

| Package | Exported Bind definitions | Capability |
|---|---:|---|
| Bind.Std@1 | 46 | ordinary Bind algorithms and existing safe primitive calls |
| Bind.Native@1 | 6 | same original trusted BindC native provider |
| Bind.Cpp@1 | 2 | separate trusted actual C++ standard-library adapter |
| Bind.IO@1 | 8 | separate explicitly granted local host endpoints/clock/entropy |

All 62 definitions are source JSON under `stdlib/`. The optional
`compiler/stdlib_graphs.py` constructs the initial graphs mechanically; it performs
no language parsing, type checking, linking, lowering, native code generation or
oracle computation. The emitted JSON is the authoritative editable source.
`stdlib/assemble_bundle.py` only packages explicitly supplied JSON files; linking
and checking are performed by the actual language tool. For example:
```sh
python3 stdlib/assemble_bundle.py --entry-package stdlib-demo --entry-version 1 \
  --entry-def main --output /tmp/bind-stdlib-demo.json \
  stdlib/demo.app@1.json stdlib/Bind.Std@1.json
build/bind run /tmp/bind-stdlib-demo.json --args '{"x":12,"message":"你好🙂"}'
```

Pin stable imports as objects such as
`{"package":"Bind.Std","version":"1","def":"num.gcd"}`.
Never copy or rename an implementation into every caller. A package dependency
is not permission to perform external effects.

## Bind.Std@1

- **numeric:** min/max, checked abs, clamp, gcd, divmod. Arithmetic i64, checked
  overflow; division truncates toward zero. abs(min_i64), invalid clamp bounds,
  negative gcd inputs, divmod zero or min_i64/-1 return independent error values.
- **text:** Unicode codepoint length, start/end slice (half-open), starts_with,
  concatenation, join, integer decimal conversion. Invalid decimal, invalid
  UTF-8 or bounds fail with runtime errors; no locale or Unicode grapheme
  segmentation/normalization claim. Efficient common join uses the approved
  bounded generic primitive, not repeated copies or an implementation-specific
  compiler shortcut.
- **byte lists:** UTF-8 conversion from/to text; range validation of a possibly
  untyped value; slice/reverse list helpers. The public byte representation is
  list<i64>; pure slice/reverse do not themselves prove range validity, so
  validate byte lists at data ingress. UTF-8 decoding is strict. Native IO
  boundaries independently reject all values outside 0..255.
- **collections:** sum, generic append, contains, safe try_get, reverse, record
  key list/has/put/drop/try_get. Missing key/out-of-range safe getters return
  absence. Sorted record keys. Persistent updates, no alias mutation.
- **Option/Result:** `{present:bool,value:any}` and
  `{ok:bool,value:any,error:text}`; constructors, default and status helpers.
  They are ordinary structurally typed tagged records, not sealed nominal ADTs;
  a caller must check the tag. Runtime traps (overflow, allocation, host errors)
  remain distinct from explicit returned errors.
- **JSON:** strict generic JSON encode/decode, bounded transport, no forged
  references/resources. No float/non-finite/duplicate-key extensions.
- **time/random:** scheduler virtual time is clearly distinguished from real
  host clocks (see IO). Portable deterministic Park–Miller next(seed), exact
  positive valid seed 1..2147483646, returning new seed and value; no platform
  entropy, no cryptographic claim.
- **test/log:** value equality result and structured log entry with level,
  message/data. An entry is *data*, not a real emitted log. Host IO may explicitly
  write encoded log records to an authorized output endpoint.
- **resources:** generic typed cell.new/read/write, actual language heap and
  collection; no raw pointers. **Buffers:** immutable byte-list new/append/
  take helpers (take returns chunk+rest or invalid count). These are not file IO.
  Reverse/append loops with persistent values are practical for bounded chunks;
  no claim of optimized arbitrary million-item builders or production persistent
  collections.

## Bind.Native@1 and Bind.Cpp@1

Bind.Native uses the previously validated original `bind_builtin_c_v1` provider:
checked i64 add, actual C layout pair adjust, bounded bytes reverse and real C
counter allocation/update/close. A graph needs explicit trusted
`HostRegistry::with_builtin_c()` (CLI `--allow-host builtin-c`). Provider source
is not rewritten into Bind or translated on each call.

Bind.Cpp provides real std::to_chars i64 decimal formatting and std::string
byte concatenation (NUL/255 preserved). Fixed trusted C ABI adapter functions
`bind_cpp_format_adapter` and `bind_cpp_join_adapter` are extern C and noexcept.
Exceptions including allocation/length failure are caught and translated to the
existing BC status protocol; no C++ exceptions or objects cross the ABI.
The trusted host registers `bind_std_cpp_v1` for the exact approved operations
(CLI: `--allow-host stdlib-cpp`).
A combined result larger than 65536 bytes is rejected; raw function addresses,
C++ overload search, implicit casts and arbitrary C++ object lifetime are not
permitted. This is a real small compatibility aperture, not general support for
the C++ ecosystem.

`Bind.Native@1.rules.json` and `Bind.Cpp@1.rules.json` are library-provided
source call translation declarations. Existing limited source translator maps
only explicitly declared C or C++ pure i64 literal/variable arguments to exact
stable exported port IDs. It does not infer evaluation order, overloads,
arbitrary statements/templates/macros, or pointer layout. The resulting ordinary
Bind call resolves the same compiled native capability as hand-authored Bind.
The existing buffered C++ chain profile is not std::ostream/no filesystem log.
Linking an available native provider is independent of source-call syntax.

## Bind.IO@1: actual external effects

Linux trusted `bind_std_host_v1` (real C11 code) implements:
- Host-acquired input/output streams, bounded read (1..65536 bytes; empty result
  EOF), write bytes (0..65536), exact opaque resource type
  `Bind.StdHost.Stream`, explicit close or eventual collector cleanup.
- Real monotonic and realtime clock milliseconds using clock_gettime; wall
  clock may jump. Neither is virtual scheduler time.
- Real OS entropy using getrandom, 0..65536 bytes; no deterministic fake.

The embedding host calls `bind_std_host_configure(preopened_input_fd,
preopened_output_fd)` (-1 disables an endpoint), then grants exact known
operations of the static manifest through HostRegistry. Actual CLI usage:

```sh
build/bind run app-bundle.json --allow-host stdlib-local --stdlib-input local-input.bin --stdlib-output NEW-output.bin
```

The input must be an existing regular nonsymlink file; output is created
exclusively (0600, no overwrite). Either endpoint may be omitted (disabled);
no output path is selected by the graph. Configure validates
regular-file descriptors and access mode and duplicates with CLOEXEC; graph
cannot choose paths/open arbitrary files, receive raw descriptors or forge
resource handles. One trusted process session: configuration once; shutdown
disables acquisition and further host IO. Endpoint offsets follow shared OS
open-file descriptions. No arbitrary device, socket, directory, network or
path resolution. Multiple registries must not be used as distinct tenants with
different endpoint configurations in one process. Context cancellation cannot
undo already-written external bytes; writes can partially happen before failure.
All imports are foreign effects, so atomic replay-safe regions prohibit them.
No durability/fsync, concurrent shared file positioning, arbitrary seek/read-dir,
or production asynchronous file access is claimed.

## Compatibility boundaries and next increments

The stable package+version+operation+port/type manifest is the common boundary
for language-specific providers. BindC and the two checked BindCpp operations
are actual native adapters. A future Java adapter should use a trusted JVM/JNI
bridge with explicit class/method descriptor, controlled class loader/module
version, reference lifetime and exception-to-status translation; no arbitrary
method reflection or implicit JVM access. Android would use host-provided JNI
and platform permission-scoped resources/Looper event bridge. They are **not
implemented or tested here**; this Linux environment has a Java executable but
no javac in PATH or javac/JNI header under /usr/lib/jvm in the checked local installation; no Android SDK in the checked /opt paths. No claims of Java libraries,
Android platform compatibility, floating point, threads/network/TLS/HTTP,
arbitrary filesystem APIs, compression/crypto packages, package registry,
locale, timezones or full C/C++ compilation. Standard library scope expands
separately from the compiler self-hosting gate.
