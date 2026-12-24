"""One additive path -> document type -> check registry for framework and SQLite documents."""
from dataclasses import dataclass


@dataclass(frozen=True)
class DocumentType:
    checks: tuple[str, ...] = ()
    affects: tuple[str, ...] = ()


@dataclass(frozen=True)
class Registration:
    paths: tuple[str, ...]
    types: tuple[str, ...]


@dataclass(frozen=True)
class Check:
    command: tuple[str, ...]
    requirements: tuple[str, ...] = ()


CHECKS = {
    "outbox": Check(("python3", "eng/ci/outbox.py")),
    "framework": Check(("python3", "eng/ci/framework.py")),
    "ci-self-test": Check(("python3", "-m", "unittest", "discover", "-s", "eng/ci/tests", "-v")),
    "graph": Check(("python3", "eng/ci/graph.py")),
    "edges": Check(("python3", "eng/ci/edges.py")),
    "matrix": Check(("python3", "eng/ci/matrix.py")),
    "compositions": Check(("python3", "eng/ci/compositions.py")),
    "vectors": Check(("python3", "eng/ci/vectors.py")),
}
TYPES = {
    "outbox": DocumentType(("outbox",)),
    "framework": DocumentType(("framework",)),
    "prose": DocumentType(),
    "graph": DocumentType(("graph", "matrix")),
    "compositions": DocumentType(("compositions",), ("graph",)),
    "edges": DocumentType(("edges",), ("graph",)),
    "vectors": DocumentType(("vectors",), ("graph",)),
    "infrastructure": DocumentType(("ci-self-test",), ("framework", "outbox", "vectors", "edges", "compositions")),
}
REGISTRATIONS = (
    Registration(("docs/framework/sqlite.md", "docs/framework/reliability.md",
                  "docs/framework/data.md", "docs/framework/repositories.md",
                  "docs/framework/routing.md", "docs/framework/sharding.md",
                  "docs/framework/projection.md", "docs/framework/migrations.md",
                  "docs/framework/gates.tsv", "docs/sqlite/acceptance/vectors.json"), ("outbox",)),
    Registration(("docs/framework/*", "README.md", "CURRENT-PHASE.md",
                   "docs/sqlite/implementation-graph.json"), ("framework",)),
    Registration(("LICENSE", ".gitignore", ".gitattributes", "eng/ci/LICENSE", "docs/*.md"), ("prose",)),
    Registration(("eng/ci/README.md", "README.md", "CURRENT-PHASE.md", "docs/sqlite/*.md"), ("graph",)),
    Registration(("eng/ci/*.py", ".github/workflows/*.yml"), ("infrastructure",)),
    Registration(("docs/sqlite/tasks/*.md", "docs/sqlite/implementation-graph.json",
                  "docs/sqlite/design-inputs.json", "ledger/evidence/sqlite/handoff.md"), ("graph",)),
    Registration(("docs/sqlite/acceptance/edge-cases.json", "docs/sqlite/design-inputs.json"), ("edges",)),
    Registration(("docs/sqlite/acceptance/local-matrix.tsv", "docs/sqlite/research/edge-hosts.json",
                  "docs/sqlite/research/costs.json", "docs/sqlite/research/call-controls.json",
                  "docs/sqlite/research/binding-cases.json"), ("graph",)),
    Registration(("docs/sqlite/research/compositions.json", "docs/sqlite/research/compositions*.md",
                  "docs/sqlite/acceptance/oracle.md"), ("compositions",)),
    Registration(("docs/sqlite/acceptance/vectors.json",), ("vectors",)),
)


def routing_contract():
    """Render the exact route and command contract for isolated CI readers."""
    rows = ["[paths]"]
    for entry in REGISTRATIONS:
        rows.append(", ".join(entry.paths) + " -> " + ", ".join(entry.types))
    rows.append("[types: checks / affected types]")
    for name, item in sorted(TYPES.items()):
        rows.append(name + " -> " + (", ".join(item.checks) or "-") + " / " + (", ".join(item.affects) or "-"))
    rows.append("[commands]")
    rows.extend(name + " = " + " ".join(item.command) for name, item in sorted(CHECKS.items()))
    return "\n".join(rows)
