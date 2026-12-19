"""One additive path -> document type -> check registry for SQLite documents."""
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
    "ci-self-test": Check(("python3", "-m", "unittest", "discover", "-s", "eng/ci/tests", "-v")),
    "graph": Check(("python3", "eng/ci/graph.py")),
    "edges": Check(("python3", "eng/ci/edges.py")),
    "vectors": Check(("python3", "eng/ci/vectors.py")),
}
TYPES = {
    "prose": DocumentType(),
    "graph": DocumentType(("graph",)),
    "edges": DocumentType(("edges",), ("graph",)),
    "vectors": DocumentType(("vectors",), ("graph",)),
    "infrastructure": DocumentType(("ci-self-test",), ("vectors", "edges")),
}
REGISTRATIONS = (
    Registration(("LICENSE", ".gitignore", ".gitattributes", "eng/ci/LICENSE", "docs/*.md"), ("prose",)),
    Registration(("eng/ci/README.md", "README.md", "CURRENT-PHASE.md", "docs/sqlite/*.md"), ("graph",)),
    Registration(("eng/ci/*.py", ".github/workflows/*.yml"), ("infrastructure",)),
    Registration(("docs/sqlite/tasks/*.md", "docs/sqlite/implementation-graph.json",
                  "docs/sqlite/design-inputs.json", "ledger/evidence/sqlite/handoff.md"), ("graph",)),
    Registration(("docs/sqlite/acceptance/edge-cases.json", "docs/sqlite/design-inputs.json"), ("edges",)),
    Registration(("docs/sqlite/acceptance/vectors.json",), ("vectors",)),
)
