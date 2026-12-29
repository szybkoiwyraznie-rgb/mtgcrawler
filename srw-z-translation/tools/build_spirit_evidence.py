#!/usr/bin/env python3
"""Spirit commands that can be rebuilt from OUR OWN extraction (evidence table).

`tools/extract_spirit_table.py` is the authoritative path: it reads the ELF
record table (0x3FA290) and needs `SLPS_258.87`.  When the game file is not at
hand, this script rebuilds the part of the table that the extraction already
answers, and nothing else:

  1. the NAME comes from the game's own help screen - `05_umiejetnosci.md`,
     element 147: "効果が継続中の精神コマンドは青く表示されます。略称は以下参照。
     熱：熱血[10]不：不屈[10]鉄：鉄壁[10]集：集中[10]必：必中[10]加：加速
     迅：迅速[10]覚：覚醒[10]狙：狙撃[10]直：直撃[10]幸：幸運[10]努：努力
     魂：魂[18]閃：ひらめき[13]手：てかげん[14]乱：かく乱[14]分：分析"
     The spelling is therefore the game's, not ours (かく乱 is hiragana).
  2. the DESCRIPTION is the JP string in the same file, taken verbatim by
     element number, and the effect it states is what pins it to the command
     (double damage -> 熱血, 1/4 damage -> 鉄壁, range +2 -> 狙撃, ...).
  3. the ELF address recorded next to each pair is only a cross-check: the
     v19 package leaked these descriptions into 05 because the old loader
     could not pair them, and each of them sits at the VA upstream's
     `ui_batch2.py` / `elf_ui_en.py` assigns to that command's text.

Rows the extraction cannot answer (必中, 根性, 気合, 信頼, 絆, 祝福, 応援,
補給, 希望, 激励, 再動, 偵察, 威圧 - their descriptions were consumed by the
old pairing and are gone from the package) are deliberately NOT invented here;
they come from the ELF dump.

Usage:
    python3 tools/build_spirit_evidence.py            # write build/spirit_table_evidence.json
    python3 tools/build_spirit_evidence.py --check    # verify only
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))

import add_spirits_to_package as add   # noqa: E402
import repack_translator_package as rtp  # noqa: E402

HELP_ELEMENT = 147
OUT = Path('build/spirit_table_evidence.json')

# (name as the game writes it, 05 element carrying its description, ELF VA)
EVIDENCE = [
    ('熱血', 374, '0x337200'),        # "Next attack deals double damage"
    ('魂', 375, '0x337240'),          # "Next attack deals 2.5x damage"
    ('ひらめき', 362, '0x336EA0'),    # "Fully evade attacks for one battle"
    ('不屈', 363, '0x336EE0'),        # "Take just 10 damage for one battle"
    ('鉄壁', 364, '0x336F20'),        # "Damage taken quartered for one turn"
    ('狙撃', 369, '0x3370A0'),        # "Range +2 except MAP and range-1"
    ('幸運', 366, '0x336FC0'),        # "Funds from the next battle x2"
    ('努力', 367, '0x337000'),        # "EXP from the next battle x2"
    ('かく乱', 381, '0x3374B0'),      # "All enemy hit rates halved"
]

# Commands the extraction cannot source (see the module docstring): listed so
# the report is honest about what a full table dump still has to supply.
UNSOURCED = ['必中', '根性', '気合', '信頼', '絆', '祝福', '応援', '補給',
             '希望', '激励', '再動', '偵察', '威圧']


def build(widoki: Path) -> dict:
    files = rtp.read_zip(widoki)
    text = files['05_umiejetnosci.md']
    blocks = {b['n']: b for b in add.parse_elements(text)}
    if HELP_ELEMENT not in blocks:
        raise SystemExit(f'{widoki}: no element {HELP_ELEMENT} in 05')
    help_text = add.block_jp(blocks[HELP_ELEMENT])
    if '略称' not in help_text:
        raise SystemExit('element 147 is not the spirit-list help screen')

    rows = []
    for name, element, va in EVIDENCE:
        if name not in help_text:
            raise SystemExit(f'{name}: not in the help screen - wrong spelling?')
        block = blocks.get(element)
        if block is None:
            raise SystemExit(f'{name}: no element {element} in 05')
        desc = add.block_jp(block)
        if not desc:
            raise SystemExit(f'{name}: element {element} has no JP text')
        rows.append({
            'index': len(rows),
            'name': name,
            'kanji': '',
            'text': desc,
            'kind': 'spirit',
            'name_source': f'05_umiejetnosci.md#{HELP_ELEMENT} (help screen)',
            'text_source': f'05_umiejetnosci.md#{element}',
            'elf_va': va,
        })
    return {
        'source': str(widoki.name),
        'method': 'help-screen name + verbatim JP description (no invention)',
        'rows': rows,
        'counts': {'rows': len(rows), 'spirit': len(rows), 'ability': 0},
        'unsourced': UNSOURCED,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--widoki', type=Path,
                    default=Path('build/plik_dla_tlumacza/widoki.zip'))
    ap.add_argument('--out', type=Path, default=OUT)
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()

    payload = build(args.widoki)
    for row in payload['rows']:
        print(f"  {row['name']:<6} {row['text_source']:<24} "
              f"{row['text'][:38]}")
    print(f"\n{len(payload['rows'])} spirit commands rebuilt from the "
          f"extraction; {len(payload['unsourced'])} still need the ELF dump: "
          f"{', '.join(payload['unsourced'])}")
    if args.check:
        print('(check only - nothing written)')
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + '\n',
                        encoding='utf-8')
    print(f'written: {args.out}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
