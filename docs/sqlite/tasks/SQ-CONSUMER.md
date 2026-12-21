# SQ-CONSUMER · Qualify real consumers, schema drift and NativeAOT

Design commit `39af68a0a210f1db219cc61973c9b991b40e5bfa`

Start dependencies `SQ-SCHEMA, SQ-API`

Additional acceptance dependencies `SQ-GEN, SQ-MAPPING, SQ-TX, SQ-PACKAGE`

## Inputs

- [API revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/api/csharp.md)
- [GEN revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/api/codegen.md)
- [MAP revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/api/mapping.md)
- [LOCAL revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/runtime/local.md)
- [NUKE revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/nuke.md)
- [VERIFY revision 3](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/local-verification.md)
- [QUAL revision 1](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/contracts/qualifications.md)
- [UPGRADE revision 1](https://github.com/NeuSharp/Design/blob/39af68a0a210f1db219cc61973c9b991b40e5bfa/docs/sqlite/runtime/upgrades.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [consumer](../acceptance/consumer.md).

## Exclusive writes in Kx

- `tests/sqlite/consumer/`
- `tests/sqlite/native/`
- `tests/Kx.Sqlite.Tests/Consumer/`
- `tests/sqlite/surface/bindings/SQ-CONSUMER.json`
- `tests/sqlite/corpus/SQ-CONSUMER/`
- `eng/Kx.Build/Sqlite/Suites/consumer/`
- `eng/Kx.Build.Tests/Sqlite/consumer/`

## Local controls

Run the [`U08`](../acceptance/local.md#host-upgrade-evidence) baseline and fault controls. Reserve the replacement column for an actual host trial.

From Plan print the frozen work for this packet. Apply the [local protocol](../acceptance/local.md) and stage `tests/sqlite/corpus/SQ-CONSUMER/local-controls.json` in Kx. This read-only command verifies inputs. The Exit command separately tests the implementation.

```sh
python3 eng/ci/matrix.py --design ../Design --packet SQ-CONSUMER
```

Execute NC controls with the candidate on each assigned target. Compare clean, no-change and drift builds, then force missing registration and rejected calls.

[command controls](../research/command-controls.md) · [native probe](../research/native-probe.md) · [call controls](../research/call-controls.md)

## Implementation sequence

1. Implement the NUKE suite adapter in `eng/Kx.Build/Sqlite/Suites/consumer/`. Use the shared C# runner to verify the producer bundle and stage the Compile, Managed and Native `.csproj.in` templates as projects only outside the checkout. Restore candidates from the isolated feed using the reviewed locks. Validate the complete six-package manifest for this exit. Resolve only the expected core, generator, local and tool assets for the consumer roles. Reject any transitive provider hook or guest asset in a local consumer.
2. Bind positive and negative compile fixtures to surface IDs. Compile the positive witnesses on net10.0 and net11.0 with both C# 14 and 15. Check exact diagnostics on separate negative inputs. Verify nullable projections, aliases, type changes and deterministic schema output. Run the managed consumer and reconcile its observations with the named product tests in `tests/Kx.Sqlite.Tests/Consumer/`. For the [assembly boundary probe](../acceptance/consumer.md#prove-the-assembly-boundary), stage a second copy of the Managed **executable** in a separate root. Switch its entry point and references to the two fake bindings, core and `Kx.Sqlite.Cloudflare`. Use its own reviewed lock. Copy the unchanged query sources and digest-checked SQ-PORTS doubles. Require one transitive Abstractions assembly and no Local, SharpFlare, test assembly or MSTest reference. Execute both factories and compare the captured calls and typed results. Compilation of the Compile library alone cannot satisfy this check.
3. Publish the separate Native AOT consumer in Release on each required host RID and run the executable outside the source tree. Check dynamic-code status, generated DTOs, ordered bindings, duplicate labels, BLOBs, savepoints and rollback. Compare against managed results on the same provider and the independent expected values.
4. In `eng/Kx.Build.Tests/Sqlite/consumer/` exercise the adapter's rejection of stale inputs, missing evidence and incomplete compiler output. Fail missing native assets, new managed AOT warnings, reflection fallback, stale analyzer load or an accidental project reference. Run a bad-package control in a separate cache.
5. Expose the same compile, managed, two-binding probe and linux-x64 native checks to SQ-CI's independent [portable proof](../product-ci.md#portable-proof). Use the private five-pair feed in that mode. Stage the same query sources without platform types. Leave Java witnesses, the other RID and comparisons with integrated results to the integrated lanes. At the join compare observations from the same source revision while retaining distinct package identities. Reject a portable-only manifest for this packet's exit or the Worker join.

## Exit

```sh
dotnet run --project eng/Kx.Build -- VerifySqlite --suite consumer
```

Clean restore, compilation, expected compiler failures and native execution are all independently attested for the exact package hashes.
