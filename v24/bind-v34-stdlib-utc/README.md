# Bind.Time.UTC@1 — ordinary UTC civil calendar

G10 standard library candidate. Adds one exact local package, no core/runtime,
parser, host profile, foreign binding, or CLI change. The versioned package is
user-editable ordinary Bind graph; the Python builder emits that graph, it
does not execute the calendar. Existing Std/IO package bytes stay unchanged.

## Coverage and API

V30 installed Std@9 contains 69 exports, including text/UTF8/CSV/JSON,
collections, pure random and virtual time. IO@2 has 9 exports (bounded input,
explicit file read/write/close, physical wall/monotonic time and entropy).
DB.Typed@1 has 8 typed memory-DB operations; it is not a universal storage
provider. Existing Math, percent encoding, immutable data and merge libraries
remain separate versions. A wall-clock timestamp or user-supplied log date
previously had no actual ordinary civil calendar API.

* `from_unix_seconds(seconds:i64) -> Result<Date,TimeError>`
* `to_unix_seconds(date:Date) -> Result<i64,TimeError>`
* `parse_utc(text:text) -> Result<Date,TimeError>`
* `format_utc(date:Date) -> Result<text,TimeError>`

Date is a closed record of six i64 fields: year, month, day, hour, minute,
second. All four use the same closed error Sum: Field{field:text,value:i64},
EpochRange(i64), Syntax{offset:i64,expected:text}. Only the relevant cases
are produced by each export. Inspect/exhaustively match the outer Ok/Error
and inner TimeError; no integer sentinel and no silently normalized dates.

Gregorian years 0001..9999, months 1..12, days valid for that month and
year, 00..23 hours, 00..59 minutes/seconds. Unix epoch excludes leap seconds,
and the accepted inclusive range is -62135596800..253402300799. No 0 year,
time zone database, DST, geographic locality, offset syntax, milliseconds,
fractional seconds, leap seconds, or calendar-system conversion. ISO is a
deliberately strict 20-byte UTC subset YYYY-MM-DDTHH:MM:SSZ, not all ISO
8601. Invalid byte length takes precedence; Syntax offset is min(length,20);
otherwise first invalid byte (digit or specified separator). Date errors
report the first field in year/month/day/hour/minute/second order.

Gregorian days before year are computed via year-1 and integer leap counts;
inverse uses 14-step bounded binary search on year then at most 11 month
subtractions. Negative epoch seconds use explicit Euclidean-day correction
after truncating division. Range checks happen before arithmetic. Formatting
and parsing share the very same date validation function via ordinary calls.
Exact formatting is digit-to-ASCII, not locale or platform conversion.

The core library is pure and does not read files, fetch time or grant
external capabilities. Combine it with already-authorized IO@2 wall time
after choosing correct units, or with supplied Unix seconds. No implicit
millisecond rounding is provided.

## Public use

Install `library/Bind.Time.UTC@1.json` unchanged in your trusted local package
directory and pin `Bind.Time.UTC@1` with the existing library_lock.py.
A runnable package consumer is fixtures/from_unix_seconds.json.

    B=/path/to/Bind-V30/bind-public-cli-release-v30-next/bind
    D=/path/to/this/component
    $B run --package "$D/fixtures/from_unix_seconds.json" --package-entry main \
      --library-dir "$D/library" --library-lock "$D/fixtures/library.lock.json" \
      --args '{"seconds":-1}'

Returns Ok({year:1969,month:12,day:31,hour:23,minute:59,second:59}).
The default V30 engine was also actually exercised. The independent VM/IR/
ELF matrix uses exact V30 unified core 626cea87... and corresponding
native kit via explicit --core/--core-sha256 (public profile package
flag remains unsupported so use exact core). No fallback.

## Real file business use

The pure Log.UTC@1 package normalizes timestamped event rows without
changing original amounts/order; invalid dates are counted separately.
Log.UTC.File@1 demonstrates a one-column/no-header UTF8 CSV event stream
read through the existing bounded Bind.IO@2 capability and Std@6 CSV
parser; valid rows are normalized and invalid calendar or column count are
counted. Read/CSV errors remain independently typed, no silent empty output.
The sample actual local file includes CRLF/quoted field, valid leap date,
pre-epoch date, non-leap invalid date and bad column width. No real customer
data. Pure bytes entry independently checked/native; file effect entry is
existing checked in-memory interpreted profile, **not** independently
serializable/native. Do not confuse the two.

    $B run --package "$D/fixtures/Log.UTC.File@1.json" --package-entry from_input \
      --library-dir "$D/library" --library-lock "$D/fixtures/file.lock.json" \
      --allow-host stdlib-local --stdlib-input "$D/fixtures/events.csv" \
      --args '{"limit":256,"chunk_size":7}'

No path passed through user code; no implicit external abilities. This
uses existing explicit local host grant and endpoint, not a new host.
No output path, no output write. Lock is package content, not host grant.
Original file SHA independently checked before/after.

## Reproduction

Copy into a new directory (evidence directory must not exist). The builder
reads preserved Std6/IO2 original package files only for their exact return
descriptors and writes ordinary new package graphs. It requires existing
library/ and fixtures/ dirs; `python verification/build.py <directory>`.
Copy the generated Log.UTC@1 fixture into library/ for file adapter, pin
existing exact coordinates with public library_lock.py. All new package
consumers and locks are already shipped. Run
`python verification/verify.py /path/to/Bind-V30 <directory>`.
Python datetime/calendar/csv are independent oracles, not executed by Bind.

## Actual final result and integration

348 independent expectation comparisons: 71 epoch→date, 84 date→epoch,
84 format, 104 parse, 2 normalization and 3 pure CSV inputs. Each ran
actual public package VM plus checked IR transported from the same locked
bundle independently admitted and run plus real AMD64 ELF direct native
shared execution. Six actual ELF builds; every result, steps and wire SHA
agreed, positive native region count, zero external effects. Native binaries
are reproducible from the shipped exact inputs; full compile receipts,
checked wires and ELF SHA are preserved rather than copying redundant ELF
bytes. 8 additional real host tests include two actual bounded local file
reads (7 and 1 byte chunks), overlimit, invalid bounds, default-deny,
endpoint without grant, grant without endpoint and host-native refusal;
actual file SHA unchanged. Old V15 Std6/IO2 actual 32 receipts passed
unchanged. Three additional controls: wrong type E_TYPE, cross-package
private helper E_LINK, invalid package lock E_LIBRARY_LOCK; no ELF from
invalid sources. Default core historical engine actually returned expected
pre-epoch value. Python oracle coverage includes leap-year centuries, full
representable UTC endpoints, i64 extremes, malformed Unicode and syntax,
all 20 character positions and pseudorandom dates.

Install new package `delta/bind-v34-stdlib-utc/library/Bind.Time.UTC@1.json`
in the public release as an ordinary exact lockable library. No public CLI
patch. Other three JSON packages in that library directory are dependency
or example copies: existing Std6/IO2 byte-identical and example Log.UTC.
To reproduce this frozen layout, make a fresh working directory with
`library/` copied from `delta/bind-v34-stdlib-utc/library/`, copy fixtures
and verification into it, then follow commands above. Package resolution
must receive the real directory, not a symbolic link. Evidence is archived
separately; do not execute against frozen originals.

## Public source-preview note

The current integrated public CLI and original selected source are published, but the historical complete proof directories, private cache keys/DB/approval data, compiled objects and large repeated receipts are not. See [V31 actual test entry points](../v31-tests/README.md). The synthetic pure calendar/application package tests use exact local package locks and real default core; Args reuses the existing published Std@9 from its original directory in a temporary library, not a second changed Std package. The historical File I/O example requires its separately retained exact Std/IO kit. Scope stays explicit.
