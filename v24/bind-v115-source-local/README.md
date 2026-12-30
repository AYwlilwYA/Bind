# Source-local ordinary development candidate

This is one new explicitly local build/development route, the same bind-0.1 graph, package lock, original checked source/IR and original Project Gate/CAS. Not an official install, a trusted claim that GCC12 equals GCC14, a new language profile, or accepted workspace migration. Old official engine/adapter files remain unchanged.

Build the exact reviewed public V55/V37 source chain from the checkout's v24 directory:

    bind project source-local build --source-root /path/to/Bind/v24 --cc /usr/bin/gcc --cxx /usr/bin/g++ --directory /new/local-core

An already compiled binary may be supplied via --expect-existing-core PATH. A successful source rebuild must exactly reproduce supplied bytes; a nonmatching existing artifact cannot be attested from a version string or self-declared hash. Builder never executes the existing supplied binary without comparing it to its own build. The actual selected local compiler/toolchain is trusted by the local developer, not a hostile executable sandbox. Descriptor records exact source, compiler and observed subcomponent hashes, actual build and independent arithmetic/source/IR and wrong-target rejection. System headers not fully locked; probes do not prove all inputs. Different compiler output gets a distinct engine identity.

Review independently authored project policy (bind project source-local rules --policy POLICY (delegates original policy_read without installation claim)) and explicit local build descriptor SHA, then use:

    bind project source-local start --attestation /new/local-core/attestation.json --attestation-sha256 REVIEWED_LOCAL_BUILD_SHA --package app.json --entry main --library-dir library --library-lock library.lock.json --policy independent-policy.json --approved-spec-sha256 REVIEWED_RULE_SHA --directory /new/project
    bind project source-local run --locator /new/project/locator.json --local-pin /new/project/pin.json --args-file args.json

Use explicit local locator and Pin for read/check/query/preview/commit. Only ordinary role-free pure locked package and scalar leaf edit in this candidate; native compilation, host/provider, dynamic callables, advanced signatures, library replacement, old official workspace opening and old approval transfer not admitted. Original scope checks, exact lock provenance, stable identity, full independent Gate and CAS remain. A locally trusted descriptor is not a signature or proof against a malicious local creator/modified toolchain; do not trust third-party descriptor files. Do not edit any old workspace config to point to a new core.

Actual independent clean reviewed public source build with GCC14.2 succeeded without the official installed executable or manifest. New raw core is distinct; three source/independent IR arithmetic probes and wrong target refusal passed. A real new locked Binary@1 + Varint@1 synthetic project passed original Gate3 at r1 and same-Store leaf CAS Gate3 at r2, with stable 10 app NodeIDs and exact original locks; old Pin and old official locator, wrong descriptor/lock/expected/host were rejected. Recovery read and occupied output refusal were tested; no late injected collision, native or GCC12.2 result claimed. Current source-local start requires explicit local attestation and current package JSON/lock and independent policy; default text bootstrap described separately is installed workflow, not yet a source-local text start. CLI integration patches separately based on V115 corrected lock-completion/actual source-guide candidate. Historical source closure verified by exact prior reviewed Git index plus independent source projection.


Recovery: prospective exact full Pin + Gate identity is staged exclusively before original initial acceptance or CAS commit, then normal locator/Pin outputs are published only through original exclusive file publication after actual current/historical confirmation. If output publication fails, do not retry. Use the reported recovery locator:
 
    bind project source-local read --locator /new/project/initial-recovery.json

For an accepted edit, the reported commit-recovery path includes the actual candidate Pin and exact predecessor. Recovery is read-only and cannot submit edits; confirms actual immutable revision and current head separately, or reports unconfirmed when the exact authority cannot be verified. Input/locator/policy/Pin/request bytes and DB identity are guarded before/after actual read and inside original policy verification/CAS. Build publication uses exclusive directory rename, no partial attestation is intentionally published. A local build descriptor requires explicit trust in the developer who actually ran the verified source builder; this is not a cryptographic supply-chain attestation.
