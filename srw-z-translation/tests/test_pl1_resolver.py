"""Negative tests for PL1 source binding and speaker ownership.

These tests deliberately do not treat an aligned pointer as proof of a
speaker command.  They use synthetic rows and the returned name dictionary;
no game binary is modified and no reading artifact is generated.
"""
from __future__ import annotations

from pathlib import Path
import sys
import unittest


PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "tools"))
import pl1_resolver as pr  # noqa: E402


def synthetic_stage(*, validated_links=None):
    """Build the small StageRows state needed by the link API tests."""
    row = {"rec": 1, "off": 0x40, "slot": 80, "text": "サラ\n「テスト」"}
    stage = pr.StageRows.__new__(pr.StageRows)
    stage.stage_path = Path("unused-stage.bin")
    stage.rows = [row]
    stage.by_record = {1: [row]}
    stage._items = [(None, b"")]
    stage._links = {}
    stage._validated_links = validated_links
    stage.with_links = True
    return stage, row


class Pl1SpeakerOwnershipTests(unittest.TestCase):
    def test_raw_aligned_cache_is_not_ownership(self):
        stage, row = synthetic_stage()
        # Even a populated diagnostic cache cannot authorize resolution.
        stage._links = {1: {row["off"]: [(0x20, 7)]}}
        with self.assertRaises(pr.UnvalidatedSpeakerLinks):
            stage.links_for(row)

    def test_validated_links_are_explicit_and_row_scoped(self):
        validated = {1: {0x40: [(0x20, 7)]}}
        stage, row = synthetic_stage(validated_links=validated)
        stage._links = {1: {row["off"]: [(0x24, 99)]}}
        self.assertEqual(stage.links_for(row), [(0x20, 7)])
        other = dict(row, off=0x44)
        self.assertEqual(stage.links_for(other), [])

    def test_resolver_fails_closed_without_validated_links(self):
        stage, row = synthetic_stage()
        resolver = pr.SpeakerResolver.__new__(pr.SpeakerResolver)
        resolver.stage = stage
        resolver.table = {7: {}}
        result = resolver.resolve(row)
        self.assertEqual(result["status"], "unresolved")
        self.assertEqual(result["reason"], "unvalidated_speaker_links")
        self.assertIsNone(result["display"])
        self.assertEqual(result["table_ids"], [])

    def test_narration_exception_does_not_bypass_link_validation(self):
        stage, row = synthetic_stage()
        row["text"] = "勝利条件\n（目標を達成せよ）"
        resolver = pr.SpeakerResolver.__new__(pr.SpeakerResolver)
        resolver.stage = stage
        resolver.table = {}
        result = resolver.resolve(row, label="Narracja")
        self.assertEqual(result["status"], "unresolved")
        self.assertEqual(result["reason"], "unvalidated_speaker_links")

    def test_shared_aliases_use_the_exact_postać_owner(self):
        dictionary = pr.NameDictionary(
            PROJECT / "translations" / "pl1" / "PL" / "widoki" / "00_postacie.md"
        )
        cases = [
            ("サラ", "サラ・コダマ", "Sara"),
            ("サラ", "サラ・ザビアロフ", "Sarah"),
            ("レイ", "レイ・ザ・バレル", "Rey"),
            ("レイ", "レイ・ビームス", "Ray"),
        ]
        for visible, owner, expected in cases:
            with self.subTest(visible=visible, owner=owner):
                identity = dictionary.identity_for_owner(owner, visible)
                self.assertEqual(dictionary.translate(identity, visible), (expected, None))
        # A bare shared alias is not an owner and must not acquire one.
        self.assertEqual(dictionary.aliases.get(("サラ", "サラ"), []), [])
        self.assertEqual(dictionary.aliases.get(("レイ", "レイ"), []), [])


if __name__ == "__main__":
    unittest.main()
