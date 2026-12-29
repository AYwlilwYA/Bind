# V86 existing reviewed Java JDK capabilities: ordinary public discovery/prepare (G12)
Copy cli_payload/java_library_cli.py beside current active bind, apply PATCH-bind.diff (two additive registration/dispatch hunks, exact component SHA c918a3230086d96d4254b0adeb2955030124f4378ee33de8c28d46028551d376). Based on physical V63 public bind. Keep all current alternative engines/JS/C/Java export/other routes unchanged. Existing V38 managed JDK reviewed catalog, generator, provider source, static core_main.o, prior buffer provider and exact runtime link kit unchanged; this is user workflow only, no new language or host semantic.

Public metadata:
    bind java-library inspect --class java.io.ByteArrayOutputStream
    bind java-library inspect --class java.util.BitSet
    bind java-library inspect --class java.util.zip.CRC32
Actual local pinned JDK21 javap -s -public and -verbose validate exact jrt class identity. Actual ByteArrayOutputStream write(I)V and write([BII)V retained separate, with exact typed ports/domain/operation, resource lifecycle and individual release profile. Public but not reviewed by this managed preparation (e.g. unreviewed overloads, Math statics) displayed metadata-only, never inferred safe. Existing separate historical static bridge is not disabled; this new prepare deliberately selects only fixed V38 managed catalog.

Explicit local existing JAR metadata:
    bind java-library inspect --class demo.bind.Settlement --jar settlement.jar --jar-sha256 11b6248acd6fb265ce913c65ba9299927f4eac884037f51b3aa6f1218fde1ad4
Actual own V85 JAR six public methods/descriptors read via actual official javap on exactly one uniquely selected bounded classfile, validates internal this_class name. Explicit path and SHA, no class loading/initialization/execution, no metadata permission, no arbitrary JAR binding, no classpath grants. Multi-release ambiguity, duplicate class member, bad/missing/malformed input refused. JAR metadata inspection is NOT external code review or worker permission.

Prepare the actual new reviewed subset:
    bind java-library prepare \
      --method 'java.io.ByteArrayOutputStream#write:(I)V' \
      --method 'java.io.ByteArrayOutputStream#write:([BII)V' \
      --method 'java.io.ByteArrayOutputStream#toByteArray:()[B' \
      --method 'java.io.ByteArrayOutputStream#size:()I' \
      --method 'java.io.ByteArrayOutputStream#reset:()V' \
      --method 'java.util.BitSet#set:(II)V' \
      --method 'java.util.BitSet#flip:(I)V' \
      --method 'java.util.BitSet#get:(I)Z' \
      --method 'java.util.BitSet#cardinality:()I' \
      --method 'java.util.zip.CRC32#update:([BII)V' \
      --method 'java.util.zip.CRC32#getValue:()J' \
      --output selection

This selects data only from independently pinned reviewed V38 catalog e353ea9c...; reviewed construction+release automatically appear in the selected capability map because resource lifetime is explicit. No operation executed and no grants issued. Actual existing generator uses pinned local javap, direct generated Java worker and actual javac/javap proof of exact invokes. Reuses exact original frozen core_main.o 978c71da422734116a0d489eb2e4cf8903eb4717dbc8bfb4c9b6a656fae30d0f and prior provider; compiles only new generic provider data, links same runtime object kit+actual pinned system link inputs and toolchain. No core/worker logic rewrite, no external download. Exact generated resource/import/member/descriptor identity validated. Publish only fresh output directory, explicit local alternate Linux core pin. Ordinary typed package Bind.Jdk.Managed@d8c131782c6a22eeffe57711ae7a6417cab5491b3401c8df99f196475c777bdc (package canonical b2a5c672f85b22967514e7aaafb2b491daec64eb7a02823e318ecc2631fe280b), core 062c23048c1988abcfdc12c333ba8b84477e6af467acabd450885c7dfd9b7032, provider 5f42bcde789369fad40c495ddc4cb83f1e19bc833a0842968dee11a4b0d05e8e, actual worker 29a8b6ed3a15146354642b1d05ee89db3c93eb7f55d8945395a90be9badb81db. Three classes,17 operations (11 selected method overloads and 6 lifecycle operations); DEFAULT GRANTS EMPTY. Reversed selection order deterministic, exact same engine/binding/lock bytes. Original compact selection recognized by semantic equality and original raw policy preserved: real exact historical core 2016d6655ce89e974abef2a6514c516d0c258cc156790ff0edf1123e774890a6 rebuilt byte-for-byte, actual old public app value/steps/checked IR/resource counters exactly equal historical original engine run.

Actual user workflow after making ordinary app.json (provided tests/app.json uses only this fixed exact typed package):
    SHA=062c23048c1988abcfdc12c333ba8b84477e6af467acabd450885c7dfd9b7032
    bind package-lock --package tests/app.json --package-entry main --library-dir selection --core selection/bind-core-managed --core-sha256 "$SHA" --output app.lock.json
    bind check --package tests/app.json --package-entry main --library-dir selection --library-lock app.lock.json --core selection/bind-core-managed --core-sha256 "$SHA"
Actual package-lock auto derives exactly the same package-only lock as selection/library.lock.json. Caller explicitly reviews required operation grants listed in preparation receipt. The sample app deliberately invokes all 17 selected operations, so using the PROVIDED tests/grants.txt after reviewing the list:
    grants=(); while read -r g; do grants+=(--allow-host "$g"); done < tests/grants.txt
    bind run --package tests/app.json --package-entry main --library-dir selection --library-lock app.lock.json --core selection/bind-core-managed --core-sha256 "$SHA" "${grants[@]}" --args '{"source":[1,2,3,255],"offset":1,"count":2,"prefix":65,"begin":0,"end":4,"bit":2}'
Actual result packet[65,2,3], length3, reset_bytes[0], other_bytes[77], present:false, cardinality3, checksum623250909, independent checked IR SHA15a120d34f0585fdf300c388ae094fb5812d56afaa41c9f3457094c4168a59c3, external effect mask64. Two private ByteArrayOutputStream receivers, one BitSet, one CRC32 own actual JVM workers, exact copied byte snapshots, real JDK bit-range/CRC library behavior. Not a Java rewrite or simulated checksum. Actual independent original JVM Oracle, public Bind VM and independently loaded checked IR all 10 cases equal normal/trap values and exact respective Bind steps: 8 normal including max valid4096-byte snapshot, 2 actual Java IndexOutOfBoundsException mapped E_FFI_CALL. Every case actual opened=released=spawned=reaped, live0; successful cases 4 actual JVMs. Resource ownership, type/domain, exceptional cleanup are from preserved actual V38 provider.

25 actual negative cases: no/partial/missing release grant and old alternate engine same operation names wrong package coordinate E_FFI_DENIED with actual worker counters zero; unselected grant denied; byte/list/bit domain and cumulative resource cap refusal with actual opened/released/reaped balance; wrong receiver role E_TYPE, wrong named port E_PORT, retired handle E_FFI_HANDLE cleanup; actual native compile E_TARGET_UNSUPPORTED with no artifact, ordinary pure-standard host init E_SCOPE no workspace, unsupported overloads/method/constructor/local JAR binding/duplicate selection denied without output; wrong JAR SHA, missing class, malformed/duplicate JAR class, existing output refused. Non-admitted domain/limits are explicit adapter policy, not advertised as equivalent Java behavior outside that domain.

Scope: already reviewed local JDK21 object capabilities only, isolated synchronous interpreted execution in existing ordinary typed host ABI v1; no new Bind runtime/standard semantics. Exact ordinary library lock is identity not authority, user passes each explicit --allow-host operation with exact alternate core; preparation does not approve runtime, business, or external effects. Standard pure workspace currently cannot admit this host execution (actual negative); arbitrary JAR/static provider expansion/general Java references/Android/Windows/native host effects unimplemented here. Worker process ABI not JNI. Existing original JDK/OS trusted local compile/runtime boundary; no blanket safety of unknown Java code or path grant. Actual test source, public metadata/prepare receipts, generated typed binding/source, actual worker/provider/core binary, independent Java source/VM/IR matrices, historical and negative proof archived.
