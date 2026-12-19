# SQLite research and implementation planning

The 2026-12-19 deliverable is an implementation specification and reproducible experiments for one SQLite dialect. [Design PR 1](https://github.com/NeuSharp/Design/pull/1) targets `sqlite`. The [Design input set](docs/sqlite/design-inputs.json) binds its exact reviewed candidate. [All product packets](docs/sqlite/README.md) are planned. The `implementation_authorized` field describes this documentation-only batch. A later implementation request can use the plans without mistaking earlier research for a product release.

The [Kx implementation plan](docs/sqlite/product-ci.md) targets the existing NUKE host on `sqlite`. Document CI in Plan and Design remains Python-only.

The [handoff](ledger/evidence/sqlite/handoff.md) is the single continuation record. Keep Design behavior in NeuSharp/Design and execution order, tests and observations here. Do not commit downloaded JARs, experiments, Wasm modules, packages, provider state or build logs to either repository. Review this PR against `sqlite`. Neither protected-branch settings nor the default branch change in this handoff.
