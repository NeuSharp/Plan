"""Cross-check fixed document examples. Never evaluate fenced content as code."""
import json
import re
from checks import require, unique_object


def block(text, fmt):
    blocks = re.findall(r"^```" + fmt + r"\n(.*?)\n```$", text, re.M | re.S)
    require(len(blocks) == 1, f"Expected one {fmt} fixture")
    return blocks[0].splitlines()


def records(text, sizes):
    lines = block(text, "jsonl")
    require([len(line.encode()) for line in lines] == sizes, "Changed UTF-8 record size")
    return [json.loads(line, object_pairs_hook=unique_object) for line in lines]


def harness(text):
    start, result, state = records(text, [286, 96, 493])
    run = "0" * 31 + "1"
    operation = f"h.{run}.1"
    budget = dict(decisions=1, calls=0, depth=0, tokens="100", deadlineUnixMs="2000")
    session = dict(agent="a", sessionId="s")
    message = dict(role="User", parts=[dict(kind="Text", value="Q", id=None, name=None)])
    require(start == dict(session=session, runId=run, version=1, expectedRevision="0",
                          input=message, limit=budget), "Unexpected HA-08 start")
    require(result == dict(operationId=operation, payload="", errorCode="harness.denied"),
            "Unbound HA-08 result")
    events = [dict(number="1", phase="Preparing", operationId=operation, code=None),
              dict(number="2", phase="Failed", operationId=None, code="harness.denied")]
    require(state == dict(schema=1, tenant="t", subject="u", session=session, runId=run,
                          definitionVersion=1, revision="0", phase="Failed", remaining=budget,
                          frames=[], pending=None, nextNumber="3", events=events), "Invalid HA-08 state")
    # The successful trace reserves 30+10 per call and settles 20+5 and 25+5.
    first, second = 100 - 25, 100 - 25 - 30
    matrix = block(text, "tsv")
    require(matrix[0].split("\t") == "number phase intent key remaining revision output".split(),
            "Harness trace header")
    expected = [("Preparing", "prepare", 2, 1, 100), ("ModelPending", "model", 1, 1, 60),
                ("ToolPending", "tool", 1, 0, first), ("Preparing", "prepare", 1, 0, first),
                ("ModelPending", "model", 0, 0, first - 40), ("Committing", "commit", 0, 0, second),
                ("Completed", "-", 0, 0, second)]
    require(len(matrix) == len(expected) + 1, "Missing or repeated harness event")
    for n, (phase, intent, decisions, calls, tokens) in enumerate(expected, 1):
        terminal = str(int(n == 7))
        require(matrix[n].split("\t") == [str(n), phase, intent, str(n) if n < 7 else "-",
                                          f"{decisions},{calls},{tokens}", terminal, terminal],
                f"Unexpected key, reservation or early output at harness event {n}")


def usage(text):
    obs, tariff, estimate, invoice = records(text, [99, 98, 150, 116])
    require([r[:2] for r in (obs, tariff, estimate, invoice)] ==
            [[1, kind] for kind in ("observation", "tariff", "estimate", "invoice")], "Usage versions")
    require(obs[2] == tariff[2] == estimate[2] == invoice[2] and
            tariff[4] == estimate[3] == invoice[3] and tariff[5] == estimate[4] == invoice[7], "Meter drift")
    require(obs[5] == "9007199254740993" and tariff[7] == [[None, "1", "1"]], "Usage inputs")
    cost = int(obs[5]) - int(tariff[6])
    require(estimate[5:] == [str(cost), [[tariff[3], obs[5], tariff[6], str(cost)]], False]
            and int(invoice[8]) - cost == -2, "Usage reconciliation")


def diagnostics(text):
    trace, log = records(text, [326, 299])
    span = trace["resourceSpans"][0]["scopeSpans"][0]["spans"][0]
    item = log["resourceLogs"][0]["scopeLogs"][0]["logRecords"][0]
    require(all(span[k] == item[k] for k in ("traceId", "spanId")), "Mismatched telemetry")
    require([int(span["startTimeUnixNano"]), int(item["timeUnixNano"]), int(span["endTimeUnixNano"])]
            == [1000000000, 1001000000, 1002000000], "Telemetry timeline")


def offsets(text):
    fixtures = block(text, "tsv")
    require(fixtures[0].split("\t") == ["code", "path", "offset", "input"], "J08 header")
    # A fixed, independent index of the offending tokens in the raw payloads.
    failures = [("duplicate", "/Id", rb'"I\u0064"'), ("type", "/Tags/1", b"false"),
                ("missing", "/Tags", b"}"), ("duplicate", "-", b'"a"'),
                ("syntax", "-", rb'"\uD800"')]
    require(len(fixtures) == len(failures) + 1, "J08 fixture count")
    for row, (code, pointer, token) in zip(fixtures[1:], failures):
        actual, path, offset, source = row.split("\t")
        start = source.encode().rfind(token)
        require(start >= 0 and (actual, path, offset) == (code, pointer, str(start)), "J08 fault location")
        if code == "duplicate":
            try:
                json.loads(source, object_pairs_hook=unique_object)
            except ValueError as error:
                require("Duplicate JSON key" in str(error), "J08 wrong duplicate fault")
            else:
                raise ValueError("J08 expected duplicate")
        elif code == "missing":
            require("Tags" not in json.loads(source), "J08 missing property")
        elif code == "type":
            require(json.loads(source)["Tags"] == ["你", False], "J08 multibyte position")
        else:
            require(ord(json.loads(source)["more"]) == 0xd800, "J08 unmatched surrogate")


def budgets(text, message, cache):
    def size(*lengths):
        obj = {"Amount": "1", "Id": "1", "Tags": ["x" * n for n in lengths]}
        return len(json.dumps(obj, separators=(",", ":")).encode())

    require(size(0) == 35, "J10 empty string size")
    for lengths, header, limit in [([65481], cache, 65536), ([60000, 59933], message, 120000)]:
        original = size(*lengths)
        require(original + len(header) == limit and str(original) in text
                and all(str(n) in text for n in lengths), "J10 boundary changed")
        lengths[-1] += 1
        require(size(*lengths) + len(header) == limit + 1, "J10 over-limit case")

def dto(root):
    doc = (root / "serialization.md").read_text()
    offsets(doc)
    line, = block(doc, "json")
    raw = line.encode()
    require(len(raw) == 59 and json.loads(raw, object_pairs_hook=unique_object) ==
            {"Amount": "1.23", "Id": "9007199254740993", "Tags": ["x", None]}, "J01 scalar drift")
    rpc = (root / "rpc.md").read_text()
    match = re.search(r"hex59 = \('([0-9a-f]+)'\s+'([0-9a-f]+)'\)", rpc)
    require(match and raw.hex() == "".join(match.groups()), "J01/RPC bytes differ")
    message = b"KXM\x01\x01A\x06change\x00\x01" + bytes(10) + len(raw).to_bytes(4, "big")
    cache = b"KXC1" + (1000).to_bytes(8, "big") + (61000).to_bytes(8, "big")
    budgets(doc, message, cache)
    require(message.hex() in doc and cache.hex() in doc and len(message + raw) == 88
            and len(cache + raw) == 79, "Unexpected F28 frame")


def verify(root, modules):
    for module, validate in (("harness", harness), ("usage", usage), ("diagnostics", diagnostics)):
        if module in modules:
            validate((root / (module + ".md")).read_text())
    if modules.intersection({"serialization", "rpc", "cache", "messaging"}):
        dto(root)
