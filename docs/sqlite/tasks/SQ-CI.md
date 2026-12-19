# SQ-CI · Build the parallel verification runner and result gate

Design commit `d25ed734fc328f1e8df027eba347c15dc57ca8f6`

Start dependencies `none`

Additional acceptance dependencies `SQ-BUILD`

## Inputs

- [ARCH revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/contracts/architecture.md)
- [SCOPE revision 1](https://github.com/NeuSharp/Design/blob/d25ed734fc328f1e8df027eba347c15dc57ca8f6/docs/sqlite/surface/README.md)

Read the [execution rules](../README.md) and [product CI contract](../product-ci.md). Apply [oracle](../acceptance/oracle.md).

## Exclusive writes in Kx

- `eng/sqlite/verify.py`
- `eng/sqlite/runner/`
- `.github/workflows/ci.yml`
- `.github/ci/sqlite/`
- `tests/Kx.Sqlite.Tests/Ci/`
- `eng/sqlite/suites/ci/`
- `tests/sqlite/surface/bindings/SQ-CI.json`
- `tests/sqlite/corpus/SQ-CI/`

## Implementation sequence

1. Implement the product runner specified in product-ci.md. Parse suites, cases and required profiles, reject unknown values, use isolated temporary paths and emit the declared manifest. Discover per-packet test definitions through the directory convention. Keep the runner and workflow free of query-specific expected data. Add the pending library, tool and analyzer classifications in .github/ci/sqlite/projects.json with SQ-BUILD. Refuse unclassified projects. Do not add unreleased packages to the publication selector.
2. Add independent jobs for reference, managed, native and guest inputs with explicit artifact digests. Preserve the existing Kx final job and dependencies. Allow a consumer to start when its exact inputs are present. Never require Java on a deployed Worker.
3. Test zero discovery, missing artifacts, stale SHAs, duplicate results, failed and cancelled jobs, one successful suite masking one failure, and an unregistered suite. Add a passing clean-control job. Integrate the wrapper's build route with SQ-BUILD.

## Exit

```sh
python3 eng/sqlite/verify.py --suite ci
```

Each injected failure blocks the final verdict. The same local command and Actions path produce equal required case sets.
