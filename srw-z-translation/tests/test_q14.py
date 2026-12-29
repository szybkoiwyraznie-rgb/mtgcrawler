"""Regression test for translator Q14 (same JP text, different speakers)."""
from pathlib import Path
import sys
import unittest

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'tools'))

import build_translator_package as btp  # noqa: E402
import apply_pl_translation as apt  # noqa: E402


def scene(key, rows):
    return {
        'key': key,
        'lines': len(rows),
        'rows': [{'text': text, 'slot': 40} for text in rows],
        'chart': None,
        'participants': [],
    }


class SceneRepeatSpeakerTests(unittest.TestCase):
    def test_same_jp_different_speakers_get_independent_pl(self):
        seen = {}
        dog = btp.render_scene_block(
            8, 204, scene('stg_004.bin', ['千代錦\n「ワン！」']), seen, {})
        kappei = btp.render_scene_block(
            12, 204, scene('stg_007b.bin', ['勝平\n「ワン！」']), seen, {})
        self.assertIn('   PL:', '\n'.join(dog))
        self.assertIn('   PL:', '\n'.join(kappei))
        self.assertNotIn('powtórzenie elementu', '\n'.join(kappei))

    def test_same_speaker_same_jp_still_inherits(self):
        seen = {}
        first = btp.render_scene_block(
            8, 204, scene('stg_004.bin', ['千代錦\n「ワン！」']), seen, {})
        repeated = btp.render_scene_block(
            9, 204, scene('stg_005.bin', ['千代錦\n「ワン！」']), seen, {})
        self.assertIn('   PL:', '\n'.join(first))
        self.assertIn('powtórzenie elementu 1', '\n'.join(repeated))
        self.assertNotIn('   PL:', '\n'.join(repeated))

    def test_same_speaker_new_text_gets_own_pl(self):
        seen = {}
        out = btp.render_scene_block(
            12, 204,
            scene('stg_007b.bin', [
                '勝平\n「ワン！」',
                '勝平\n「ワン！」',
                '勝平\n「ツー！」',
            ]),
            seen, {})
        text = '\n'.join(out)
        self.assertEqual(text.count('   PL:'), 2)
        self.assertIn('powtórzenie elementu 1', text)
        self.assertIn('JP: 「ツー！」\n   PL:', text)


if __name__ == '__main__':
    unittest.main()


class ImporterSpeakerMatchingTests(unittest.TestCase):
    ROWS = [
        {'rec': 4, 'off': 10, 'slot': 30, 'text': '千代錦\n「ワン！」'},
        {'rec': 7, 'off': 20, 'slot': 30, 'text': '勝平\n「ワン！」'},
    ]

    def test_index_separates_identical_jp_by_speaker(self):
        index = apt.build_speaker_body_index(self.ROWS)
        self.assertEqual(
            [r['rec'] for r in index[('千代錦', '「ワン！」')]], [4])
        self.assertEqual(
            [r['rec'] for r in index[('勝平', '「ワン！」')]], [7])

    def test_each_speaker_receives_only_its_own_translation(self):
        index = apt.build_speaker_body_index(self.ROWS)
        entries = [
            {'speaker': '千代錦', 'jp_body': '「ワン！」', 'pl': 'Hau!'},
            {'speaker': '勝平', 'jp_body': '「ワン！」', 'pl': 'Raz!'},
        ]
        written = {}
        for entry in entries:
            key = (entry['speaker'], apt.normalize_text(entry['jp_body']))
            for row in index.get(key, []):
                orig_speaker, orig_body = apt.split_speaker_body(row['text'])
                new, err = apt.build_row_text(
                    orig_speaker, orig_body, entry['pl'], row['slot'])
                self.assertEqual(err, '')
                written[row['rec']] = new
        self.assertEqual(written[4], '千代錦\n「Hau!」')
        self.assertEqual(written[7], '勝平\n「Raz!」')

    def test_same_speaker_repeats_still_share_one_translation(self):
        rows = self.ROWS + [
            {'rec': 8, 'off': 30, 'slot': 30, 'text': '勝平\n「ワン！」'},
        ]
        index = apt.build_speaker_body_index(rows)
        self.assertEqual(
            [r['rec'] for r in index[('勝平', '「ワン！」')]], [7, 8])
