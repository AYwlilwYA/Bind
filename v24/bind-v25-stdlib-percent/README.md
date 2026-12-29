# Bind.Percent@1 — strict percent encoding of a single component

Ordinary versioned Bind library, not an interpreter feature. No new primitive,
host effect, grant, fallback or core patch. Existing Bind.Std@9 is copied
unchanged as a dependency and the exact lock pins both coordinates.

* percent.encode_bytes(bytes: list<i64>, limit: i64) -> Result<text, Error>
* percent.encode_text(value: text, limit: i64) -> Result<text, Error>
* percent.decode_bytes(value: text, limit: i64) -> Result<list<i64>, Error>
* percent.decode_text(value: text, limit: i64) -> Result<text, PercentOrUtf8Error>

A percent-encoded component is an ASCII sequence of unreserved characters
(A-Z, a-z, 0-9, hyphen, dot, underscore, tilde) and complete %HH octets.
Encoding emits uppercase hex and preserves all input bytes; decoding accepts
uppercase or lowercase hex and literal unreserved characters only. A literal
plus is rejected rather than interpreted as space (not form encoding). Raw
reserved characters and non-ASCII input are rejected rather than silently
normalized. It is not a whole URL parser. Do not decode URL separators before
parsing component boundaries.

The explicit bound is 0..4096 input **bytes**, not output characters. Encoding
may produce up to three times the input length; decoding cannot produce more
bytes than input length. Error offsets are zero-based bytes in the encoded
input for malformed percent sequences or original bytes for encode_bytes.
Text decode composes the existing Std9 strict UTF8 validator: malformed
escapes and invalid UTF8 are separate typed errors; the latter's offset is
in decoded bytes according to Std9's existing policy. Runtime budget/traps
are not converted into ordinary data errors. Bytes are not interpreted as
text until the explicit typed UTF8 operation. No URL fetching or networking.

Implementation: an ordinary loop branches on one octet, copies unreserved
values or emits percent and two hexadecimal digits. The inverse scans one
byte or a three-byte escape, checks length before indexing, validates each
hex digit, and appends a decoded octet. Private helpers are reused, and the
text wrapper uses an explicit match over both independently typed Results.
This is explicit bounded pure processing, not a streaming API or a
security-proof of downstream URL handling. Lists are ordinary lists, so
large-input performance has not been established.

## Actual evidence
55 precomputed independent expectations (Python urllib.parse
quote/unquote_to_bytes for valid cases, explicit grammar negatives, Python
strict UTF8 independently rejects the invalid encodings). Each passed real
public package CLI, independently admitted checked IR run, and actual AMD64
native shared activation, same result and instruction count, exact IR digest.
Exhaustive octet coverage in a single input 0..255, empty input, non-ASCII,
combining marks, emoji, NUL, encoded separators, lowercase hex, malformed
escapes, invalid UTF8, input bounds and wrong byte values. E_TYPE and E_BUDGET
negative controls are actual runtime errors. Four actual ELF compilations,
55 native executions. First decode_text prototype reused a match name in a
nested branch; checker refused E_REF. Fixed by fresh explicit bindings before
the successful experiment. No browser/device, full URI grammar, form
encoding, streaming or universal Unicode normalization tested.

## Reproduce
Run from a fresh copy of this directory with Bind V24 installed.
```
python reproduce.py /path/to/Bind-V24
python native_check.py /path/to/Bind-V24
```
Reproduction expects a new evidence directory; move the shipped evidence
aside in the fresh copy, never overwrite the archived evidence. Source
generation is reproducible via `python build.py new-generated`, copy the
exact Std9 dependency, and pin with the unchanged public library_lock.py.
