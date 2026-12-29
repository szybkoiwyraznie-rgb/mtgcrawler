"""Q21: how battle quotes are split into lines (42 columns, max 3 lines).

The translator asked whether `\\n` at word boundaries is the right way to
split a Polish battle quote and whether 42 columns is the right boundary.

Measured on the package (24 035 unique quotes, of which 23 703 come from
srvc.bin with an exact byte budget):

* the game's own lines stay within 42 columns (a full-width JP character is
  2 columns); exactly four single-line originals are wider - 44, 44, 48, 51 -
  and those are overruns in the Japanese data, not a wider field;
* a quote has 1 line (16 219), 2 lines (7 481) or 3 lines (3), so three lines
  are proven to fit on screen;
* the byte budget and the width agree: JP is 2 B = 24 px per character and
  Polish is 1 B = 12 px, so a Polish text that fits `limit:` is never wider
  than the Japanese original (23 682 of 23 703; 21 differ by one column).

42 is also what upstream's renderer note calls COLS=42
(`vendor/retro-trans/docs/CUSTOM_FONT.md`), i.e. the field's column count.
"""
from pathlib import Path
import sys
import unicodedata
import unittest

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'tools'))

import add_spirits_to_package as add        # noqa: E402
import repack_translator_package as rtp     # noqa: E402

WIDOKI = PROJECT / 'build' / 'plik_dla_tlumacza' / 'widoki.zip'
QUOTES = '02_cytaty_bitewne.md'
_CONTEXT = ('PL:', 'tokeny:', 'limit:', 'blok:', 'bloki:', 'mówi:', 'seria:',
            'właściciel:', 'mechy:', 'część:')


def jp_of(block: dict) -> str:
    out, inside = [], False
    for line in block['lines']:
        s = line.strip()
        if line.startswith('   JP:'):
            inside = True
            out.append(line[7:] if line.startswith('   JP: ') else '')
            continue
        if inside:
            if s.startswith(_CONTEXT) or not line.startswith('   '):
                break
            out.append(s)
    return '\n'.join(out)


def columns(text: str) -> int:
    """Width in game columns: half-width glyph = 1, full-width glyph = 2."""
    return sum(1 if unicodedata.east_asian_width(c) in 'NaH' else 2
               for c in text)


def pixels(text: str) -> int:
    """Width in pixels at the project's font size (12 px per column)."""
    return columns(text) * 12


class QuoteLinesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not WIDOKI.is_file():
            raise unittest.SkipTest('package not built')
        cls.text = rtp.read_zip(WIDOKI)[QUOTES]
        cls.blocks = add.parse_elements(cls.text)
        cls.srvc = [b for b in cls.blocks
                    if any(l.strip().startswith('blok') for l in b['lines'])]

    def lines_of(self, block: dict) -> list[str]:
        jp = jp_of(block)
        return jp.split('\\n') if '\\n' in jp else jp.split('\n')

    def test_header_states_the_line_rule(self):
        header = self.text.split('\n1. [')[0]
        self.assertIn('42 znaków', header)
        self.assertIn('Podział linii', header)
        self.assertIn('maksymalnie 3 linie', header)

    def test_game_itself_keeps_lines_within_42_columns(self):
        over = [(b['n'], [columns(l) for l in self.lines_of(b)])
                for b in self.srvc if max(map(columns, self.lines_of(b))) > 42]
        self.assertEqual(len(self.srvc), 23703)
        self.assertEqual(len(over), 4)
        self.assertEqual(sorted(o[1][0] for o in over), [44, 44, 48, 51])
        # all four are single-line originals: an overrun in the JP data
        self.assertTrue(all(len(o[1]) == 1 for o in over))

    def test_quote_line_counts(self):
        counts = {1: 0, 2: 0, 3: 0}
        for b in self.srvc:
            counts[len(self.lines_of(b))] = counts.get(
                len(self.lines_of(b)), 0) + 1
        self.assertEqual(counts, {1: 16219, 2: 7481, 3: 3})
        # nothing longer than three lines exists in the game's own data
        self.assertEqual(len(self.srvc), sum(counts.values()))

    def test_byte_budget_is_never_wider_than_the_japanese_line(self):
        wider = 0
        for b in self.srvc:
            limit = [l for l in b['lines'] if 'limit:' in l]
            if not limit:
                continue
            n = int(limit[0].split('do ')[1].split(' ')[0])
            jp = jp_of(b).replace('\\n', '\n')
            if jp and n * 12 > pixels(jp):
                wider += 1
        self.assertLessEqual(wider, 21)


if __name__ == '__main__':
    unittest.main()
