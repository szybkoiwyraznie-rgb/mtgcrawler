#!/usr/bin/env python3
"""Complete the spirit section of the translator package from a table dump.

`tools/extract_spirit_table.py` dumps the ELF spirit/ability record table
(VA 0x3FA290: name, one-cell band kanji, description) to
`build/spirit_table.json`.  This script merges that table into the *existing*
package:

  * every row that is not yet in ``06_spirity.md`` is APPENDED as the usual
    two elements - `[Spirit]` (the name, one flat limit) and `[Opis spirita]`
    (the description, JP-byte limit) - so nothing already numbered moves and
    no PL entry the translator has written is lost;
  * rows that are already there are left byte-for-byte alone (names are the
    key: the JP name is what the game draws);
  * the "N spiritów" line in the header is updated, and the file is written
    back into the package zips.

Limits come from the builder itself (`spirit_name_limit_text`, `view_limit`,
`_piece_lines`), so an appended element is indistinguishable from a generated
one - including the 7-char spirit-command / 10-char ability budget.

Usage:
    python3 tools/add_spirits_to_package.py --json build/spirit_table.json
    python3 tools/add_spirits_to_package.py --json build/spirit_table.json --write
    python3 tools/add_spirits_to_package.py --json build/spirit_table.json --dry-run
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))

import build_translator_package as btp  # noqa: E402
import repack_translator_package as rtp  # noqa: E402

TARGET = '06_spirity.md'
SKILLS = '05_umiejetnosci.md'
ELEMENT_RE = re.compile(r'^(\d+)\. \[(.+?)\]$')
COUNT_RE = re.compile(r'^(\d+) spiritów')


def parse_elements(text: str) -> list[dict]:
    """Split an MD file into element blocks (number, label, lines)."""
    blocks, cur = [], None
    for line in text.split('\n'):
        m = ELEMENT_RE.match(line)
        if m:
            if cur:
                blocks.append(cur)
            cur = {'n': int(m.group(1)), 'label': m.group(2), 'lines': [line]}
        elif cur is not None:
            cur['lines'].append(line)
    if cur:
        blocks.append(cur)
    return blocks


def block_jp(block: dict) -> str:
    """The JP text of a block, joined the way the game stores it."""
    out, inside = [], False
    for line in block['lines']:
        if line.startswith('   JP: '):
            inside = True
            out.append(line[7:])
        elif line.startswith('   JP:'):
            inside = True
        elif inside and line.startswith('   ') and not line.startswith('   PL'):
            if ':' in line.split(' ')[0]:
                break
            out.append(line.strip())
        elif inside:
            break
    return '\n'.join(out)


def existing_index(text: str) -> tuple[dict[str, int], int]:
    """Map JP name -> element number for [Spirit]/[Opis spirita] plus max N."""
    names, top = {}, 0
    for block in parse_elements(text):
        top = max(top, block['n'])
        if block['label'] not in ('Spirit', 'Opis spirita'):
            continue
        jp = block_jp(block)
        if not jp:
            continue
        key = jp.split('\n')[0].strip()
        names.setdefault(key, block['n'])
    return names, top


def spirit_elements(rows: list[dict], text: str) -> tuple[list[str], list[str], dict]:
    """Build the elements for rows missing from `text`; return also a report."""
    known, top = existing_index(text)
    seen = {}
    for block in parse_elements(text):
        jp = block_jp(block)
        if jp:
            seen.setdefault((block['label'], jp), block['n'])

    index = top
    added, skipped, placed = [], [], {}
    for row in rows:
        if row['name'] in known:
            skipped.append(row['name'])
            continue
        index += 1
        name_element = index
        added += btp._piece_lines(index, 'Spirit', row['name'],
                                  btp.spirit_name_limit_text(row['name'],
                                                             row.get('kind')),
                                  seen)
        added.append('')
        index += 1
        added += btp._piece_lines(index, 'Opis spirita', row['text'],
                                  btp.view_limit('spirits', row['text']), seen,
                                  context=f"spirit: {row['name']}")
        added.append('')
        placed[row['name']] = (name_element, index)
    report = {'top_before': top,
              'added_elements': sum(1 for x in added if ELEMENT_RE.match(x)),
              'added_rows': (index - top) // 2,
              'skipped_rows': len(skipped),
              'placed': placed}
    return added, skipped, report


def retire_skills_rows(skills_text: str, spirits_text: str) -> tuple[str, list[str]]:
    """Point stray 05 rows at the description that now lives in 06.

    The v19 loader could not pair a description with its command when the
    description was a single line, so those strings were shipped twice: once
    as a stray `[Umiejętność]` row in 05 and once (or, after this tool, now)
    under the spirit's name in 06.  The stray row keeps its number - nothing
    moves - but its empty `PL:` line becomes a pointer to the element that
    counts.  A row the translator already filled in is left alone.
    """
    desc_at = {}
    for block in parse_elements(spirits_text):
        if block['label'] == 'Opis spirita':
            desc_at.setdefault(block_jp(block), block['n'])
    dup = {block['n']: desc_at[block_jp(block)]
           for block in parse_elements(skills_text)
           if block['label'] == 'Umiejętność' and block_jp(block) in desc_at}
    if not dup:
        return skills_text, []

    retired, out, current = [], [], None
    for line in skills_text.split('\n'):
        m = ELEMENT_RE.match(line)
        if m:
            current = int(m.group(1))
        if current in dup and line.strip() == 'PL:':
            out.append(f'   (element zbędny — ten opis jest już w {TARGET} '
                       f'jako element {dup[current]}; nie tłumacz tutaj)')
            retired.append(f'05#{current} -> {TARGET}#{dup[current]}')
            continue
        out.append(line)
    return '\n'.join(out), retired


RETIRE_NOTE = (
    'Elementy z adnotacją „(element zbędny …)” to opisy, które są już '
    'w `06_spirity.md` pod właściwą komendą ducha (ten sam tekst japoński '
    'siedział wcześniej w obu plikach). Nie tłumaczy się ich tutaj — dlatego '
    'nie mają linii `PL:`.')


def add_retire_note(skills_text: str) -> str:
    """Explain the retire marker once, in the header of 05 (idempotent)."""
    if RETIRE_NOTE in skills_text:
        return skills_text
    lines = skills_text.split('\n')
    for i, line in enumerate(lines[:20]):
        if line[:1].isdigit() and 'wpisów' in line:
            lines.insert(i + 1, RETIRE_NOTE)
            return '\n'.join(lines)
    return skills_text


def update_count_line(text: str, delta_rows: int) -> tuple[str, int]:
    """Bump the "N spiritów" header line; returns (text, new_count)."""
    lines = text.split('\n')
    n_spirits = sum(1 for block in parse_elements(text)
                    if block['label'] == 'Spirit')
    new_count = n_spirits + delta_rows
    for i, line in enumerate(lines):
        m = COUNT_RE.match(line)
        if m:
            # replace the NUMBER only; "spiritów." and the rest stay
            lines[i] = str(new_count) + line[m.end(1):]
            return '\n'.join(lines), new_count
    return text, n_spirits


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--json', type=Path, default=Path('build/spirit_table.json'))
    ap.add_argument('--widoki', type=Path,
                    default=Path('build/plik_dla_tlumacza/widoki.zip'))
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    if not args.json.exists():
        print(f'{args.json} not found - run tools/extract_spirit_table.py '
              f'<SLPS_258.87> first', file=sys.stderr)
        return 2
    payload = json.loads(args.json.read_text(encoding='utf-8'))
    rows = payload.get('rows') or []
    if not rows:
        print(f'{args.json}: no rows', file=sys.stderr)
        return 2

    files = rtp.read_zip(args.widoki)
    if TARGET not in files:
        print(f'{args.widoki}: no {TARGET}', file=sys.stderr)
        return 2
    text = files[TARGET]

    added, skipped, report = spirit_elements(rows, text)
    new_text, new_count = update_count_line(
        text, report['added_rows'])
    if added:
        new_text = new_text.rstrip('\n') + '\n\n' + '\n'.join(added).rstrip('\n') + '\n'

    new_skills = files.get(SKILLS, '')
    retired: list[str] = []
    if new_skills:
        new_skills, retired = retire_skills_rows(new_skills, new_text)
        if retired or 'element zbędny' in new_skills:
            new_skills = add_retire_note(new_skills)

    print(f'table rows        : {len(rows)}')
    print(f'already in {TARGET}: {report["skipped_rows"]} '
          f'({", ".join(skipped) if skipped else "—"})')
    if added:
        last = report['top_before'] + report['added_elements']
        print(f'new rows appended : {report["added_rows"]} '
              f'({report["added_elements"]} elements, numbers '
              f'{report["top_before"] + 1}..{last})')
    else:
        print('new rows appended : 0 - package already complete')
    print(f'spirits in header : {new_count}')
    if retired:
        print(f'retired in {SKILLS}: {len(retired)} stray row(s) - '
              f'the same description sits in {TARGET}:')
        for item in retired:
            print(f'  {item}')

    if not args.write or args.dry_run:
        if added:
            print('\n--- first appended elements ---')
            print('\n'.join(added[:12]))
        print('\n(dry run - pass --write to modify the package)')
        return 0

    files[TARGET] = new_text
    if new_skills:
        files[SKILLS] = new_skills
    rtp.write_zip(args.widoki, files)
    print(f'\nwritten: {args.widoki}')
    print('next: python3 tools/repack_translator_package.py --write  '
          '(refresh README, limits, tokeny)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
