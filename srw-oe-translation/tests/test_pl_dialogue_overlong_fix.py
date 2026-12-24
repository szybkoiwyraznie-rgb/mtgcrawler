"""Overlong PL dialogue records shortened after the owner's PPSSPP crash (2026-12-22).

The game died with a JIT ``Invalid Memory Access`` when the dialogue page after
Himari's line in ``DL206_50`` (episode 6) was shown; turning on PPSSPP's
``Ignore bad memory accesses`` let it continue but drew that one page garbled.
The Polish record there encodes to 155 B - the longest dialogue record in the
package (JP 125 B, EN 131 B) and the only one with three lines >= 50 cells.
The longest dialogue record the owner had already played through in episodes
0-5 encodes to 148 B.  This pins the shortening of every dialogue record above
that proven ceiling (150-155 B, five texts / eight snapshot entries including
DLC copies) to lines of at most 46 cells, plus the package-wide invariant that
no dialogue record exceeds 148 encoded bytes anymore.
"""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import pl_release_package as R  # noqa: E402
import pl_text  # noqa: E402
import translation_check as C  # noqa: E402

PLAN_NAME = "dialogue-overlong-fix-2026-12-22.json"
PREVIOUS_DATA_SHA = "642ad41e734697ffc0c2c2906684203f70b98206ecfa499506ba9a6718288495"
PROVEN_MAX_BYTES = 148


class DialogueOverlongFixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = json.loads((ROOT / "config/pl" / PLAN_NAME).read_text(encoding="utf-8"))
        cls.snapshot = json.loads((ROOT / "pakiet_PL/snapshot.json").read_text(encoding="utf-8"))
        cls.source = {row["id"]: row for row in R.I.load_rows(ROOT / "pakiet_EN")[0]}
        cls.entries = {
            entry["source_sha256"]: entry
            for entry in map(
                json.loads,
                (ROOT / "pakiet_PL/polish.jsonl").read_text(encoding="utf-8").splitlines(),
            )
        }

    def test_snapshot_ledger_chain(self):
        raw = (ROOT / "pakiet_PL/polish.jsonl").read_bytes()
        self.assertEqual(self.snapshot["data_sha256"], hashlib.sha256(raw).hexdigest())
        entry = next(
            h for h in self.snapshot["owner_story_language_corrections"] if h["plan"] == PLAN_NAME
        )
        self.assertEqual(entry["entries"], 8)
        self.assertEqual(entry["previous_data_sha256"], PREVIOUS_DATA_SHA)
        self.assertEqual(
            entry["sha256"],
            hashlib.sha256((ROOT / "config/pl" / PLAN_NAME).read_bytes()).hexdigest(),
        )
        self.assertFalse(entry["runtime_tested"])

    def test_every_edit_is_bound_landed_and_short(self):
        self.assertEqual(len(self.plan["changes"]), 8)
        before_texts = set()
        for edit in self.plan["changes"]:
            with self.subTest(id=edit["id"]):
                row = self.source[edit["id"]]
                self.assertEqual(R.binding(row), edit["source_sha256"])
                self.assertEqual(self.entries[edit["source_sha256"]]["id"], edit["id"])
                self.assertEqual(self.entries[edit["source_sha256"]]["pl"], edit["after"])
                self.assertNotEqual(edit["before"], edit["after"])
                before_texts.add(edit["before"])
                # The point of the fix: the old records really were overlong,
                # and every replacement line fits the proven 46-cell budget.
                self.assertGreater(len(pl_text.encode(edit["before"])), PROVEN_MAX_BYTES)
                self.assertLessEqual(len(pl_text.encode(edit["after"])), PROVEN_MAX_BYTES)
                for line in edit["after"].split("\n"):
                    self.assertLessEqual(pl_text.display_width(line), 46, line)
                jp = row.get("jp") or ""
                self.assertEqual(edit["after"].count("\n"), jp.count("\n"))
                self.assertEqual(
                    [ord(ch) for ch in edit["after"] if ord(ch) < 32 and ch != "\n"],
                    [ord(ch) for ch in edit["before"] if ord(ch) < 32 and ch != "\n"],
                )
                errors, _warnings = C.check_row({**row, "pl": edit["after"]}, field="pl")
                self.assertEqual(errors, [])
        landed = {entry["pl"] for entry in self.entries.values()}
        self.assertTrue(before_texts.isdisjoint(landed))

    def test_no_dialogue_record_exceeds_the_proven_ceiling(self):
        worst = []
        for row in self.source.values():
            if row.get("kind") != "dialogue":
                continue
            entry = self.entries.get(R.binding(row))
            if not entry:
                continue
            size = len(pl_text.encode(entry["pl"]))
            if size > PROVEN_MAX_BYTES:
                worst.append((size, row["id"]))
        self.assertEqual(worst, [])


if __name__ == "__main__":
    unittest.main()
