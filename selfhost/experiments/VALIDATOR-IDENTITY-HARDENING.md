# Independent auditor follow-up: protected identity downgrade

## Reproduced old flaw (real CLI)

Prior pre-freeze V1.1 CLI,
`bind snapshot examples/validator_inventory.json --validator inventory-capacity-v1`,
returned protected store identity `0216391d68ed270194806df9ff1750a3`.
Deleted only the `validator` field, removed original transport hash, used an
independent Python hashlib SHA256 of sorted compact ASCII JSON to recompute
transport hash, then ran `bind snapshot stripped.json` without explicit validator.
It succeeded with the *same* identity and no validator. This was an actual
cross-process negative result, not a speculative design flaw.

Pre-fix raw artifacts retained in local test fixture
`validator-downgrade-repro-jd2m3kri/{protected,stripped,restored}.json`.

## Repair

Protected identity format now includes SHA-256 of versioned host policy ID
plus independent random nonce. Receipt presence must agree with the identity's
protected marker, policy supplied must match both marker and receipt, and
fresh independent validation must generate the exact historical receipt.
Deleting receipt and re-hashing preserves the protected marker: E_VALIDATOR.
Wrong or altered identity can be rejected with explicit host expected store ID
(fourth SDK restore parameter). A relabelled unprotected snapshot may only be
a different, unauthenticated store, never the same pinned identity. Explicit
adoption of legacy data makes a separate protected random identity. Legacy
unprotected 32-hex IDs and nine-field snapshot envelopes remain unchanged.

No cryptographic authentication, hostile native callback sandbox, or durable
monotonic sequence protection is claimed. The independent policy and identity
must be configured by the authority using the SDK/CLI rather than read as
authority from untrusted source data.

## Native regression after repair

Rebuilt from isolated coherent copy `validators-v1.1-hardening-V5hbxbGn` with
the exact same compiler commands as previous independently checked group run.
Actual ELF SHA256:
`e4aeaa61b0216721c09a3004a739f7e5a521ee2880f816eff2204a37e5a9950e`.
All four native validator test groups passed, including:
- Protected ID commits to exact registration ID digest.
- Strip validator field and recompute transport SHA: E_VALIDATOR regardless of
  whether the matching explicit policy was supplied.
- Relabel to an unprotected identity, recompute transport SHA: if no independent
  host expectation, this is a different untrusted store. Both with and without
  explicit policy, host-pinned original expected identity rejects E_VERSION.
- Correct original store ID + explicit policy + receipt restore succeeds and
  produces byte-identical envelope.
- Legacy unprotected envelope same old shape; explicit adoption creates a new
  protected store identity.
- Prior initial/reject/throw/timeout/cancel/CAS/reentry/rollback/inventory checks
  all still pass. CLI independent regression owned by tooling.

Exact retest logs and source/ELF manifests are adjacent.
