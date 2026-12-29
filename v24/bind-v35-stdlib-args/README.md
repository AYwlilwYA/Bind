# Bind.Args@1 — typed application command arguments

V35 G10/G12 standard library and development tooling candidate. Existing
Bind public CLI parses its own host options but Std@9's 69 exports lack
ordinary application argument declaration and parsing. No core/CLI/OS
capability changes. New ordinary package reuses Std@9's real checked
decimal integer parser and text search. Package lock pins both coordinates.
The graph is the only executable semantic authority; the generator merely
constructs the graph.

## Simple contract

`parse(specs:list<Spec>, args:list<text>) -> Result<Map<Value>,ArgsError>`

One ordered list of declarations. Each declaration has a stable application
name, named (true = long option, false = positional), and a closed Kind
variant. The declaration's Kind is the only source of admissible values,
default and required behavior.

* Flag(bool default) — named only. Bare --verbose means true; explicit
  --verbose=true/false sets value, exactly lowercase.
* Integer({min:i64,max:i64,default:Option<i64>}) — strict checked decimal,
  optional negative sign, no '+' / spaces / binary prefixes; leading zeroes
  allowed, range and i64 overflow checked before accepting.
* Text(Option<text>) — exact text including empty, Unicode, embedded equals.
* Enum({choices:list<text>,default:Option<text>}) — exact text membership,
  no case folding, no arbitrary conversion.

Option.None requires a value; Option.Some provides a typed default. Flag
always has a default. All positionals consume in declaration order ignoring
interspersed named options; required positionals cannot follow ones with
defaults. Names are unique across both modes and match ASCII
[a-z][a-z0-9-]{0,63}. No name aliases, abbreviation or short bundled flags.
There is exactly one output value per declared key in a successful result,
as a typed Map whose values have explicit Flag/Integer/Text/Enum witnesses.
Callers exhaustively match rather than cast dynamic strings.

Arguments exclude executable name. Support --name value and --name=value.
A standalone -- ends named interpretation for rest of list, including later
-- literals. With --name value, the next token beginning -- is not consumed
as a value (MissingValue); use inline --name=--literal where needed.
Only tokens beginning -- are treated as long options before stop marker.
A single minus, including negative number or -x, is positional or a value:
short options are outside this grammar. Named options may occur anywhere;
duplicates are errors even if same value. No ambient OS argv retrieval or
shell tokenization; receive the already-tokenized list. Source and output
names are logical labels, not path capabilities.

Bounded declarations <=64, tokens <=1024, enum choices 1..64, text
token/value/default/choice <=4096 UTF8 bytes, name <=64 ASCII chars.
Bound violations return typed Limit or InvalidSpec. Runtime fuel/resource
limits remain separate; no guarantee all combinatorial bound maxima fit a
particular small fuel. Validation precedes argument consumption, validates
all declarations, rejects invalid bounds/enum duplicate/invalid defaults,
and missing required parameters are reported in declared order. Actual
token errors are first encountered, zero-based token index (option's
index for its value). Errors:
InvalidSpec(name,reason), UnknownOption(name,index), Duplicate(name,index),
MissingValue(name,index), MissingRequired(name), UnexpectedPositional(value,
index), InvalidValue(name,index,value,reason), Limit(kind,count).
No silent last-wins, no guessed default or fallback. Application may
render localized messages from these structured errors without reparsing.
Unavailable features: repeated multi-value flags, env/config layering,
automatic help generation, subcommands, OS launch adapter, response files.

## Actual report tool

One declaration table specifies:

| Name | Kind | Default |
|---|---|---|
| source (positional) | Text | required |
| format (--format) | Enum json/csv | json |
| limit (--limit) | Integer 1..100000 | 1000 |
| verbose (--verbose) | Flag | false |
| output (positional) | Text | stdout |

ReportTool@1 main parses and returns a typed plan; render consumes the
same result and a supplied numeric input dataset to produce actual content.
Limit changes selected rows, format determines CSV/JSON bytes, verbose
controls diagnostic; error cases return typed ArgsError rather than content.
Output label is metadata only, no implicit file write. This is a real
application function callable by current public CLI or native executable,
not access to OS argv or a shell command parser. The existing named JSON
CLI driver receives the tokenized args list and data.

    B=/path/to/Bind-V30/bind-public-cli-release-v30-next/bind
    D=/path/to/fresh-component
    $B run --package "$D/fixtures/report-tool.json" --package-entry render \
       --library-dir "$D/library" --library-lock "$D/fixtures/library.lock.json" \
       --args '{"args":["input.csv","--format=csv","--limit","2","--verbose","output.csv"],"data":[4,7,9]}'

Actual content: index,value\n0,4\n1,7\n; diagnostic selected rows: 2.
Default history core was tested at the same public entry. The same app
was exercised via independently checked IR and direct AMD64 ELF using
explicit exact V30 unified core. Real args-file entry processes a larger
100-element dataset with a 17-row limit. No file open/write/network/host
grant from application labels.

## Reproduce and integrate

Install only new ordinary package Bind.Args@1 alongside user's preserved
Std@9 and use exact original public library_lock.py to pin. No code change
to compiler or CLI. This frozen component puts packages under
delta/bind-v35-stdlib-args/library. For fresh reproduction copy that
directory to working library/, copy fixtures/ and verification/, and run
`python verification/build.py <working-directory>` if regenerating source.
The checked-in locks pin exact same graph bytes. Run
`python verification/verify.py /path/to/Bind-V30 <working-directory>`;
new evidence directory required. Python independent specification oracle
uses regex/int and explicit token processing; Python csv and json libraries
independently produce expected output, not used in Bind execution.
Negative controls: `python verification/negative.py /path/to/Bind-V30 <working-directory>`.

## Actual final evidence

218 independent oracle comparisons (106 library probe, 71 app plan,
41 actual rendered reports) on ordinary public source VM, actual separate
checked IR admission/execution and real generated AMD64 ELF. All exact typed
results, checked IR hashes and VM/native steps agreed, every native result
had positive region count with zero external effects. Three genuinely
compiled ELF builds; exact compile receipts, checked wires, actual run
receipts and ELF SHA retained rather than duplicate ELF binaries.
Controls include Unicode/empty strings, equal signs, negative integer,
i64 boundaries, enum mismatch/duplicates, malformed/duplicate declarations,
required/default ordering, wrong option types, missing/duplicate/unknown
parameters, sentinel and positionals, 4096-byte boundaries, 64-spec and
1024-arg limits. Also four actual negative controls (source wrong type,
private helper, wrong lock, external wrongly typed arguments) with errors
E_TYPE/E_LINK/E_LIBRARY_LOCK/E_TYPE and false source cases produce no ELF.
Previous exact Std9 JSON program regression: 23 actual case receipts,
unchanged Std9 bytes. Default historical public core actual report success.
No host grants or global code/config edits. New component only.

## Public source-preview note

The current integrated public CLI and original selected source are published, but the historical complete proof directories, private cache keys/DB/approval data, compiled objects and large repeated receipts are not. See [V31 actual test entry points](../v31-tests/README.md). The synthetic pure calendar/application package tests use exact local package locks and real default core; Args reuses the existing published Std@9 from its original directory in a temporary library, not a second changed Std package. The historical File I/O example requires its separately retained exact Std/IO kit. Scope stays explicit.
