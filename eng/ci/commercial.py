"""Frozen E23–E26 controls for the document CI. No production logic, network, or customer input."""
from decimal import Decimal as D
import json

from checks import require

# USD per million native units, before account allowances and invoice rounding.
# Storage is expressed as millionths of GB-month here, so one whole GB-month costs the listed value.
RATES = {k: D(v) for k, v in (
    ("worker_requests", "0.30"), ("cpu_ms", "0.02"), ("queue_units", "0.40"),
    ("r2_a", "4.50"), ("r2_b", "0.36"), ("r2_storage", "0.015"),
    ("do_requests", "0.15"), ("do_gb_seconds", "12.50"), ("do_storage", "0.20"),
    ("d1_storage", "0.75"), ("d1_reads", "0.001"), ("d1_writes", "1.00"),
    ("do_reads", "0.001"), ("do_writes", "1.00"),
)}


def cost(quantities):
    require(quantities.keys() == RATES.keys(), "All cost components must be explicit")
    require(all(n is None or type(n) is int and n >= 0 for n in quantities.values()), "Invalid native unit")
    if None in quantities.values():
        return None
    return sum(RATES[k] * n for k, n in quantities.items()) / 1_000_000


def quote(jobs, *, redeliveries=0, encoded_bytes=64000):
    """One invocation per attempt in this synthetic workload. Bytes include queue metadata. Count retries separately from outputs."""
    require(type(jobs) is int and jobs > 0 and type(redeliveries) is int and redeliveries >= 0, "Attempts")
    require(type(encoded_bytes) is int and 0 < encoded_bytes <= 128000, "Envelope size")
    chunks = (encoded_bytes + 63999) // 64000
    attempts = jobs + redeliveries
    return dict.fromkeys(RATES, 0) | {
        "worker_requests": attempts, "cpu_ms": attempts * 10,
        "queue_units": (2 * jobs + attempts) * chunks,
        "r2_a": jobs, "r2_b": attempts, "do_requests": 2 * attempts,
        "do_reads": 4 * attempts, "do_writes": 2 * jobs,
    }


def check_receipt(facts):
    """Compare the hand-worked CR01 fixture with an observed receipt, in integer microcredits."""
    require(set(facts) == {"winner", "issued", "held", "consumed", "released", "available", "debits"},
            "Incomplete receipt")
    require(facts["winner"] in ("alpha", "beta"), "Unexpected payer")
    for key, n in facts.items():
        if key != "winner":
            require(type(n) is int and 0 <= n < 2**63, "Invalid integer")
    require(facts["issued"] == 100_000_000 and facts["held"] == 0 and facts["debits"] == 1,
            "Wrong reserve scope or duplicate debit")
    require(facts["consumed"] + facts["released"] == 80_000_000 and facts["consumed"] == 60_000_000,
            "Mismatched settlement")
    require(facts["issued"] == facts["available"] + facts["consumed"], "Wallet does not balance")


def check_winners(parts, version):
    expected = [(0, 50, 625, 650), (50, 100, 1875 if version == 1 else 1885, 1900), (100, 101, 101, 0)]
    require(version in (1, 2) and sorted(parts) == expected, "Range gap, overlap, or stale winner")


def check_capacity(events):
    """GV01 uses a unique key per permit generation, and proof of stop for an uncertain attempt."""
    held, started, retired, blocked = set(), set(), set(), set()
    for action, key in events:
        if action == "grant":
            require(key not in held | retired and len(held) < 2, "Concurrent limit exceeded")
            held.add(key)
        elif action == "start":
            require(key in held - started, "Duplicate or unauthorized execution")
            started.add(key)
        elif action == "uncertain":
            require(key in started & held, "Unknown owner")
            blocked.add(key)
        elif action in {"finish", "confirmed_stop"}:
            require(key in held and (key not in blocked or action == "confirmed_stop"), "Unproven stop")
            held.remove(key)
            retired.add(key)
        else:
            raise ValueError("Unexpected capacity event")
    require(not held and {"a1", "a2", "b1"} <= started, "Unreleased or starved")


def scenario():
    api = dict.fromkeys(RATES, 0) | {"worker_requests": 1_000_000, "cpu_ms": 100_000_000,
                                    "d1_reads": 12_000_000, "d1_writes": 1_000_000,
                                    "do_requests": 3_000_000, "do_reads": 12_000_000,
                                    "do_writes": 12_000_000, "do_gb_seconds": 5_000}
    levels = [20_000]
    while levels[-1] > 1:
        levels.append((levels[-1] + 7) // 8)
    # When a level ends with one child, forward it without a job.
    promoted = sum(n % 8 == 1 for n in levels[:-1])
    parts = sum(levels) - promoted
    require(levels == [20_000, 2_500, 313, 40, 5, 1] and promoted == 1 and parts == 22_858, "Bad reduction tree")
    api_cost = cost(api)
    require(api_cost == D("15.8365"), "API reference cost drift")
    fee = D("20") * D(".05") + D(".50")
    return {"api_million_usd": str(api_cost), "per_tenant_million_credits_after_fee_usd": str(D(20) - fee - api_cost),
            "million_rows_nodes": parts, "million_rows_usd": str(cost(quote(parts))),
            "one_map_usd": str(cost(quote(1))), "replayed_1000_usd": str(cost(quote(parts, redeliveries=1000))),
            "incremental_path_usd": str(cost(quote(len(levels))))}


if __name__ == "__main__":
    print(json.dumps(scenario(), indent=2))
