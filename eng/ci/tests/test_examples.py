"""Exercise mapping provenance and independent negative controls in memory."""
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import framework as fw
import samples


class Examples(unittest.TestCase):
    def test_mappings_need_fixed_sources_target_and_existing_cases(self):
        path = fw.ROOT / "core.md"
        original = path.read_text()
        body, table = original.split(fw.MAPPING)
        self.assertGreaterEqual(fw.references(original, path), 4)
        row = next(line for line in table.splitlines() if line.startswith("| 1 |"))
        source, test = [fw.PINNED.search(field)[0] for field in row.split("|")[2:4]]
        changes = [
            table.replace(source, re.sub(r"/blob/[a-f0-9]{40}/", "/blob/main/", source)),
            table.replace(test, test.split("#L")[0] + ")"),
            table.replace(row, ""),
            table.replace("| 2 |", "| 1 |", 1),
            table.replace(row, "|".join(row.split("|")[:4]) + "| | C01 |"),
            table.replace(row, "|".join(row.split("|")[:5]) + "| C999 |"),
        ]
        for index, changed in enumerate(changes):
            with self.subTest(index=index), self.assertRaises(ValueError):
                fw.references(body + fw.MAPPING + changed, path)

    def test_harness_receipts_and_budget(self):
        doc = (fw.ROOT / "harness.md").read_text()
        samples.harness(doc)
        for before, after in [
            ('.1","payload"', '.2","payload"'),
            ('"subject":"u"', '"subject":"v"'),
            ('"nextNumber":"3"', '"nextNumber":"2"'),
            ('"phase":"Failed"', '"phase":"Paused"'),
            ('"frames":[]', '"frames":[],"debug":0'),
            ('3\tToolPending', '4\tToolPending'),
            ('0,0,45\t0\t0', '0,0,45\t0\t1'),
            ('1,0,75', '1,0,76'),
        ]:
            self.assertIn(before, doc)
            with self.subTest(before=before), self.assertRaises(ValueError):
                samples.harness(doc.replace(before, after, 1))

    def test_numeric_and_telemetry_fixtures(self):
        for name, validate, before, after in [
            ("usage", samples.usage, "9007199254740993", "9007199254740992"),
            ("usage", samples.usage, "9007199254740990", "9007199254740991"),
            ("diagnostics", samples.diagnostics, '"timeUnixNano":"1001000000"', '"timeUnixNano":"1003000000"'),
            ("diagnostics", samples.diagnostics, '"spanId":"0000000000000001"', '"spanId":"0000000000000002"'),
        ]:
            content = (fw.ROOT / (name + ".md")).read_text()
            validate(content)
            prefix, examples = content.split("```jsonl")
            with self.subTest(name=name, before=before), self.assertRaises(ValueError):
                validate(prefix + "```jsonl" + examples.replace(before, after, 1))

    def test_raw_utf8_offsets_are_not_character_indexes(self):
        text = (fw.ROOT / "serialization.md").read_text()
        samples.offsets(text)
        for before, after in [("/Tags/1\t37", "/Tags/1\t35"), ("duplicate\t/Id", "missing\t/Id"),
                              ("missing\t/Tags", "missing\t/-"), (r'"I\u0064"', r'"I\u0065"')]:
            self.assertIn(before, text)
            with self.subTest(before=before), self.assertRaises(ValueError):
                samples.offsets(text.replace(before, after))

    def test_frames_and_dto_must_match(self):
        samples.dto(fw.ROOT)
        read = Path.read_text
        for old, new in [("65481", "65480"), ("59933", "59932"),
                         ("000000003b", "000000003c"), ("0000ee48", "0000ee49"),
                         ("7b22416d", "7b22416e"), ('"Id":"9007199254740993"', '"Id":"9007199254740992"')]:
            def damage(path):
                return read(path).replace(old, new)
            with self.subTest(old=old), patch.object(Path, "read_text", damage), self.assertRaises(ValueError):
                samples.dto(fw.ROOT)
