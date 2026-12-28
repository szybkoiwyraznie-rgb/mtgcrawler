#!/usr/bin/env python3
"""Apply Polish translations from the translator package MD files back to an ISO.

Pipeline:
1. Tłumacz przesyła pliki MD z PL: wypełnionymi (sceny.zip rozpakowane)
2. Ten skrypt czyta pliki MD, parsuje PL: linie, i tworzy JSON
   w formacie zrozumiałym przez apply_script.py (vendor)
3. apply_script.py przepisuje tekst do ISO w miejscu
4. verify_pointers.py zweryfikuje strukturę

Per-element limits are measured, not decorative (docs/LIMITY_Z.md):
the dialogue box is 3 lines x 34 columns with placeholders expanded
($F=14, $n/$f=7, $l=6 cols), and the encoded row must fit the original
slot (vendored apply_script.py does in-place discipline, no relocation).
This tool therefore, before emitting any JSON row:
  * wraps the PL body into the 3x34 box (word-boundary, expanded cols),
  * encodes Polish letters to the reserved 1-byte dialogue codes
    (tools/pl_font_codes.json; ą -> '\\' etc.) -- raw ą/ę are NOT
    cp932-encodable and apply_script would refuse them,
  * re-adds the 「」/（） brackets of the JP body (translator writes plain text),
  * checks encoded byte length against the row slot,
and refuses to call apply_script.py if any row fails (pass --force to
apply the valid rows anyway). Speaker line stays locked, as upstream.

Matching logic:
  - MD files show the body text (「...」) with speaker in the label
  - stage.bin rows are full: "speaker\n「body」"
  - We match by the JP body text, then construct the full row
    as "speaker\n{pl_text}" for apply_script.py

Usage:
    python3 tools/apply_pl_translation.py --md-dir <dir> --iso <iso> [--dry-run]

    --md-dir  katalog z plikami MD (sceny.zip rozpakowane)
    --iso     path do oryginalnego ISO SRW Z
    --dry-run sprawdź, ale nie zapisuj
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(HERE / 'vendor' / 'retro-trans' / 'tools'))

import banlz  # noqa: E402

KAGI = u'「'
JP = re.compile(u'[぀-ゟ゠-ヿ一-鿿]')

SPACE_RUN = re.compile(r'[ \t\u00a0\u2000-\u200a\u202f\u205f\u3000]+')

# --- measured box/slot discipline (docs/LIMITY_Z.md §1) ---
BOX_WIDTH, BOX_LINES = 34, 3
EXPAND = {"$F": "x" * 14, "$n": "x" * 7, "$f": "x" * 7, "$l": "x" * 6}
# Polish letters -> reserved 1-byte dialogue codes (pl_font_codes.json order).
PL_RESERVED = dict(zip('ĄĆĘŁŃÓŚŹŻąćęłńóśźż',
                       ['@', '#', '&', '*', '+', '<', '=', '>', '[',
                        '\\', ']', '^', '_', '`', '{', '|', '}', '~']))


def ecols(s: str) -> int:
    """Display columns exactly as vendored apply_script.py counts them."""
    for k, v in EXPAND.items():
        s = s.replace(k, v)
    return sum(2 if ord(c) > 0x2000 else 1 for c in s)


def wrap_body(pl_text: str, open_b: str, close_b: str) -> list[str] | None:
    """Greedy word wrap into the 3x34 box; brackets charged to first/last line.

    Returns the wrapped lines (without brackets) or None if the text cannot
    fit the box (single word wider than a line, or needs a 4th line).
    """
    words = pl_text.split()
    if not words:
        return None
    if any(ecols(w) > BOX_WIDTH - 2 for w in words):
        return None
    lines, cur = [], ""
    for w in words:
        budget = BOX_WIDTH - (2 if not lines else 0)  # opening bracket on line 1
        trial = w if not cur else cur + " " + w
        if ecols(trial) <= budget or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    # closing bracket shares the last line: it must fit in BOX_WIDTH-2
    if ecols(lines[-1]) > BOX_WIDTH - (2 if close_b else 0):
        if len(lines) >= BOX_LINES:
            return None
        # move last word down one line
        last_words = lines.pop().split(" ")
        if len(last_words) < 2:
            return None
        lines.append(" ".join(last_words[:-1]))
        lines.append(last_words[-1])
    if len(lines) > BOX_LINES:
        return None
    return lines


def build_row_text(speaker: str, jp_body: str, pl_text: str,
                   slot: int) -> tuple[str | None, str]:
    """Validate + encode one PL body. Returns (new_text, error_reason)."""
    open_b, close_b = "", ""
    if jp_body.startswith(KAGI) and jp_body.rstrip().endswith("」"):
        open_b, close_b = KAGI, "」"
    elif jp_body.startswith("（") and jp_body.rstrip().endswith("）"):
        open_b, close_b = "（", "）"
    text = pl_text.strip()
    if open_b and text.startswith(open_b):
        text = text[len(open_b):]
    if close_b and text.endswith(close_b):
        text = text[:-len(close_b)]
    lines = wrap_body(text, open_b, close_b)
    if lines is None:
        cols = ecols(text.replace("\n", " "))
        return None, (f"nie mieści się w kubełku 3x34 (potrzeba "
                      f"{cols} kolumn tekstu przed zawinięciem); skróć")
    enc_lines = [''.join(PL_RESERVED.get(c, c) for c in line) for line in lines]
    if enc_lines and open_b:
        enc_lines[0] = open_b + enc_lines[0]
    if enc_lines and close_b:
        enc_lines[-1] = enc_lines[-1] + close_b
    new_text = speaker + "\n" + "\n".join(enc_lines)
    try:
        nbytes = len(new_text.encode("cp932"))
    except Exception as ex:
        return None, f"niekodowalne cp932 po mapowaniu PL: {ex}"
    if nbytes > slot:
        return None, (f"nie mieści się w slocie: potrzeba {nbytes} B, "
                      f"slot ma {slot} B; skróć albo poczekaj na relokację")
    return new_text, ""


def normalize_text(s: str) -> str:
    """Normalize whitespace for matching: collapse all space variants to single space
    and strip leading/trailing whitespace from each line."""
    lines = [SPACE_RUN.sub(' ', line).strip() for line in s.split('\n')]
    return '\n'.join(lines)

D = HERE / 'local' / 'inputs' / 'data'
VENDOR = HERE / 'vendor' / 'retro-trans' / 'tools'


def extract_all_rows(path: Path) -> list[dict]:
    """Extract all text rows from stage.bin, preserving rec/off."""
    with open(path, 'rb') as f:
        raw = f.read()
    items = list(banlz.decompress_all(raw))
    rows = []
    for idx, (hdr, data) in enumerate(items):
        if data is None:
            continue
        buf = bytes(data)
        i = 0
        while i < len(buf):
            j = buf.find(b'\x00', i)
            if j == -1:
                j = len(buf)
            seg = buf[i:j]
            if len(seg) > 1:
                try:
                    s = seg.decode('cp932')
                    if s.encode('cp932') == seg and JP.search(s):
                        if any(ord(c) < 0x20 and c != '\n' for c in s):
                            i = j + 1
                            continue
                        k = j
                        while k < len(buf) and buf[k] == 0:
                            k += 1
                        rows.append({
                            'rec': idx,
                            'off': i,
                            'slot': k - i,
                            'text': s,
                        })
                except Exception:
                    pass
            i = j + 1
    return rows


def parse_md_pl(text: str) -> list[dict]:
    """Parse an MD file and extract PL translations with their JP source.

    Returns list of {'jp_body': ..., 'pl': ..., 'speaker': ...}
    """
    entries = []
    lines = text.split('\n')
    current = None
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r'^(\d+)\. \[(.+?)\] ', line)
        if m:
            if current:
                entries.append(current)
            label = m.group(2)
            # Extract speaker from label: "Dialog - デンゼル" or "Narracja - デンゼル"
            speaker = None
            if ' - ' in label:
                speaker = label.split(' - ', 1)[1]
            jp_first = line[m.end():]  # text after "N. [Label] "
            current = {'jp_lines': [jp_first] if jp_first else [],
                       'pl': None, 'speaker': speaker}
        if current is not None:
            stripped = line.strip()
            if stripped.startswith('PL:'):
                pl_text = stripped[3:].strip()
                if pl_text:
                    current['pl'] = pl_text
            elif line.startswith('   ') and not line.startswith('   PL'):
                cont = line[3:].strip()
                if cont and not cont.startswith('limit:') \
                   and not cont.startswith('tokeny:') \
                   and not cont.startswith('EN:') \
                   and not cont.startswith('(') \
                   and not cont.startswith('_'):
                    current['jp_lines'].append(cont)
        i += 1
    if current:
        entries.append(current)

    # Normalize
    for e in entries:
        e['jp_body'] = '\n'.join(e['jp_lines'])
    return entries


def main():
    parser = argparse.ArgumentParser(
        description='Apply Polish translations from MD files to SRW Z ISO')
    parser.add_argument('--md-dir', default=str(HERE / 'build' / 'plik_dla_tlumacza'),
                        help='Directory with .md files from sceny.zip (default: build/plik_dla_tlumacza)')
    parser.add_argument('--iso', required=True,
                        help='Path to original SRW Z ISO')
    parser.add_argument('--dry-run', action='store_true',
                        help='Check only, do not write')
    parser.add_argument('--stage-bin', default=str(D / 'stage.bin'),
                        help='Path to stage.bin (for extracting rec/off)')
    parser.add_argument('--json-out', default='translation.json',
                        help='Output JSON file')
    parser.add_argument('--no-apply', action='store_true',
                        help='Only generate JSON, do not run apply_script.py')
    parser.add_argument('--force', action='store_true',
                        help='Apply valid rows even if some PL rows fail box/slot checks')
    args = parser.parse_args()

    md_dir = Path(args.md_dir)
    if not md_dir.is_dir():
        print(f'Error: {md_dir} is not a directory')
        sys.exit(1)

    stage_path = Path(args.stage_bin)
    if not stage_path.is_file():
        print(f'Error: {stage_path} not found')
        sys.exit(1)

    print(f'Extracting rows from {stage_path}...')
    rows = extract_all_rows(stage_path)
    print(f'  {len(rows)} rows extracted')

    # Build index: normalized JP body text -> list of rows
    # The JP body in stage.bin includes 「」, same as in MD
    # But MD has whitespace normalized, so we normalize both sides
    body_index: dict[str, list[dict]] = {}
    for row in rows:
        full = row['text']
        # Split: first line is speaker, rest is body
        parts = full.split('\n', 1)
        if len(parts) >= 2:
            body = parts[1]
        else:
            body = full
        norm = normalize_text(body)
        if norm not in body_index:
            body_index[norm] = []
        body_index[norm].append(row)

    print(f'  {len(body_index)} unique JP bodies indexed')

    # Find MD files
    md_files = sorted(md_dir.glob('*.md'))
    if not md_files:
        print(f'Error: no .md files in {md_dir}')
        sys.exit(1)

    print(f'\nParsing {len(md_files)} MD files...')
    all_entries = []
    for md_file in md_files:
        if md_file.name == 'spis-scen.md':
            continue
        text = md_file.read_text(encoding='utf-8')
        entries = parse_md_pl(text)
        filled = [e for e in entries if e.get('pl')]
        if filled:
            print(f'  {md_file.name}: {len(filled)} filled PL entries')
        all_entries.extend(filled)

    print(f'\nTotal PL entries: {len(all_entries)}')

    # Match each PL entry to stage.bin rows
    matched = 0
    unmatched = 0
    unmatched_samples = []
    output_rows = []
    rejected = []  # (jp snippet, pl snippet, reason) -- box/slot failures
    for entry in all_entries:
        jp_body = entry.get('jp_body', '')
        pl_text = entry.get('pl', '')
        speaker = entry.get('speaker', '')
        if not jp_body or not pl_text:
            continue

        candidates = body_index.get(normalize_text(jp_body))
        if not candidates:
            unmatched += 1
            if len(unmatched_samples) < 10:
                unmatched_samples.append(jp_body[:80])
            continue

        for row in candidates:
            full = row['text']
            parts = full.split('\n', 1)
            orig_speaker = parts[0] if parts else ''
            orig_body = parts[1] if len(parts) > 1 else jp_body
            # Wrap to 3x34, encode PL letters, charge brackets + speaker to slot.
            new_text, reason = build_row_text(orig_speaker, orig_body,
                                              pl_text, row['slot'])
            if new_text is None:
                rejected.append((jp_body[:60], pl_text[:60], reason))
                continue
            output_rows.append({
                'rec': row['rec'],
                'off': row['off'],
                'slot': row['slot'],
                'text': new_text,
            })
            matched += 1

    print(f'\nMatched (box+slot OK): {matched}')
    print(f'Rejected by box/slot checks: {len(rejected)}')
    for jp_s, pl_s, reason in rejected[:15]:
        print(f'  REJECT jp={jp_s!r} pl={pl_s!r}: {reason}')
    if len(rejected) > 15:
        print(f'  ... and {len(rejected) - 15} more')
    print(f'Unmatched: {unmatched}')

    if unmatched_samples:
        print(f'\nSample unmatched JP bodies:')
        for s in unmatched_samples:
            print(f'  {s!r}')

    # Write JSON
    json_path = Path(args.json_out)
    output = {'rows': output_rows}
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f'\nJSON written to {json_path} ({json_path.stat().st_size} bytes)')

    if rejected and not args.force and not args.no_apply:
        print(f'\nSTOP: {len(rejected)} PL rows fail box/slot checks (see above).')
        print('JSON contains only the valid rows. Fix the rejected PL texts '
              '(shorten) or re-run with --force to apply the rest anyway.')
        sys.exit(1)

    if args.no_apply:
        print('JSON generation complete. Run apply_script.py manually:')
        print(f'  python {VENDOR}/apply_script.py {args.iso} {json_path} --write')
        print(f'  python {VENDOR}/verify_pointers.py {args.iso} --min 85')
        return

    cmd = [sys.executable, str(VENDOR / 'apply_script.py'),
           args.iso, str(json_path), '--write']
    if args.dry_run:
        cmd = cmd[:-1]

    print(f'\nRunning: {" ".join(cmd)}')
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(result.stdout)
    if result.stderr:
        print(result.stderr)

    if result.returncode != 0:
        print(f'\napply_script.py failed with exit code {result.returncode}')
        print('JSON was generated but ISO was not modified.')
        return

    if not args.dry_run:
        print('\nVerifying pointers...')
        cmd2 = [sys.executable, str(VENDOR / 'verify_pointers.py'),
                args.iso, '--min', '85']
        print(f'  Running: {" ".join(cmd2)}')
        result2 = subprocess.run(cmd2, capture_output=True, text=True)
        print(result2.stdout)
        if result2.stderr:
            print(result2.stderr)
        if result2.returncode != 0:
            print(f'\nverify_pointers.py returned exit code {result2.returncode}')

    print('\nDone!')


if __name__ == '__main__':
    main()
