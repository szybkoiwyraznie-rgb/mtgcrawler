#!/usr/bin/env python3
"""Apply Polish translations from the translator package MD files back to an ISO.

Pipeline:
1. Tłumacz przesyła pliki MD z PL: wypełnionymi (sceny.zip rozpakowane)
2. Ten skrypt czyta pliki MD, parsuje PL: linie, zawija je do kubełka
3. Własny writer przepisuje tekst do ISO: wiersze mieszczące się w slocie
   w miejscu, dłuższe przez RELOKACJĘ (upstream retro-trans „opcja 3”:
   dopisanie na koniec rekordu + przepisanie wskaźników BASE+off)
4. verify_pointers.py zweryfikuje strukturę

Per-element limits are measured, not decorative (docs/LIMITY_Z.md):
the dialogue box is 3 lines x 34 columns with placeholders expanded
($F=14, $n/$f=7, $l=6 cols). Rows longer than their original slot are
relocated at write time (upstream option 3), so the display box is the
only hard limit for the translator -- as in SRW Y/OE story text.
This tool therefore, before emitting any JSON row:
  * wraps the PL body into the 3x34 box (word-boundary, expanded cols),
  * encodes Polish letters to the reserved 1-byte dialogue codes
    (tools/pl_font_codes.json; ą -> '\\' etc.) -- raw ą/ę are NOT
    cp932-encodable and the writer would refuse them,
  * re-adds the 「」/（） brackets of the JP body (translator writes plain text),
  * (no slot check any more: over-slot rows are relocated by apply_rows)
and refuses to write if any row fails the box check or relocation
(pass --force to apply the valid rows anyway). Speaker line stays
locked, as upstream.

Matching logic:
  - MD files show the body text under a JP: marker (v12); speaker is a
    short 'mówi:' context line above limit: (older files: kontekst:
    line, or speaker inside the label)
  - stage.bin rows are full: "speaker\n「body」"
  - Match by (speaker, JP body), never by body alone: identical JP can
    be a different utterance for another speaker (Q14).  We then
    construct the full row as "speaker\n{pl_text}" for the relocation
    writer.

Usage:
    python3 tools/apply_pl_translation.py --md-dir <dir> --iso <iso> [--dry-run]

    --md-dir  katalog z plikami MD (sceny.zip rozpakowane)
    --iso     path do oryginalnego ISO SRW Z
    --dry-run sprawdź, ale nie zapisuj
"""
from __future__ import annotations

import argparse
import json
import os
import re
import struct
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


def _body_lines(body: str) -> list[str]:
    return [line.strip() for line in body.split('\n') if line.strip()]


def is_choice_menu_body(body: str) -> bool:
    """True for the game's choice-list rows.

    A choice menu is stored as several body lines, each in its own 「」
    (prompt + options), not as one flowing sentence.  Upstream
    debracket_stage.py calls these rows a list and explicitly leaves them
    alone: re-flowing would fuse/cut the options.  The vendored English
    script also keeps each option on a separate line.
    """
    lines = _body_lines(body)
    return (len(lines) >= 2
            and all(line.startswith(KAGI) and line.endswith('」')
                    for line in lines))


def choice_menu_pl_lines(pl_text: str, expected: int) -> list[str] | None:
    """Extract ``expected`` bracketed options from a one-line PL field.

    The translator writes all three pairs in one physical line (the MD
    format has no multi-line PL field), e.g.
    ``「Wybór」「1. ...」「2. ...」``.  The returned lines are canonical
    ``「...」`` strings, one per game line, so the writer never re-flows
    them into the next option.
    """
    matches = list(re.finditer(r'「([^」\n]*)」', pl_text))
    if len(matches) != expected:
        return None
    leftover = re.sub(r'「[^」\n]*」', '', pl_text)
    if leftover.strip():
        return None
    return ['「' + m.group(1) + '」' for m in matches]


def build_row_text(speaker: str, jp_body: str, pl_text: str,
                   slot: int) -> tuple[str | None, str]:
    """Validate + encode one PL body. Returns (new_text, error_reason)."""
    text = pl_text.strip()
    # Tokens and 《》 link markers must survive exactly as in JP.
    for tok in ('$F', '$n', '$f', '$l', '$c'):
        if jp_body.count(tok) != text.count(tok):
            return None, (f'token {tok} musi zostać dokładnie '
                          f'{jp_body.count(tok)} raz(y) jak w JP '
                          f'(w PL jest {text.count(tok)})')
    if (jp_body.count('《') != text.count('《')
            or jp_body.count('》') != text.count('》')):
        return None, ('nawiasy 《…》 muszą zostać po polsku w tej samej '
                      'liczbie co w JP — tłumaczysz tylko tekst w środku')
    # Fullwidth ＜…＞ are DRAWN characters, not game markup (docs/LIMITY_Z.md
    # §23): the translator translates what is inside and keeps both brackets,
    # so the pair count must survive.  ASCII <NN> markup is different - it is
    # consumed by the renderer, so it has to stay verbatim too.
    if (jp_body.count('＜') != text.count('＜')
            or jp_body.count('＞') != text.count('＞')):
        return None, ('nawiasy ＜…＞ muszą zostać po polsku w tej samej '
                      'liczbie co w JP — one są rysowane na ekranie, '
                      'tłumaczysz tylko tekst w środku')
    for markup in re.findall(r'<-?\d+>', jp_body):
        if text.count(markup) != jp_body.count(markup):
            return None, (f'znacznik gry {markup} musi zostać dokładnie '
                          f'{jp_body.count(markup)} raz(y) jak w JP')

    # Choice menus are a list of bracketed lines.  The translator keeps
    # all pairs in one physical PL line; split them back into separate
    # game lines instead of running the ordinary greedy re-wrap, which
    # would cut options in half and fuse them with neighbours.
    if is_choice_menu_body(jp_body):
        expected = len(_body_lines(jp_body))
        menu_lines = choice_menu_pl_lines(text, expected)
        if menu_lines is None:
            return None, (f'menu wyboru: zostaw dokładnie {expected} '
                          f'pary 「」 (po jednej na opcję/prompt), w tej '
                          f'samej kolejności co JP; nic poza nimi')
        if len(menu_lines) > BOX_LINES:
            return None, (f'menu wyboru ma {len(menu_lines)} linie, '
                          f'maks. {BOX_LINES}')
        for i, line in enumerate(menu_lines, 1):
            if ecols(line) > BOX_WIDTH:
                return None, (f'menu wyboru: linia {i} ma {ecols(line)} '
                              f'kolumn z nawiasami, maks. {BOX_WIDTH}; '
                              f'skróć tę opcję, nie przenoś jej do innej linii')
        enc_lines = [''.join(PL_RESERVED.get(c, c) for c in line)
                     for line in menu_lines]
        new_text = speaker + "\n" + "\n".join(enc_lines)
        try:
            new_text.encode("cp932")
        except Exception as ex:
            return None, f"niekodowalne cp932 po mapowaniu PL: {ex}"
        return new_text, ""

    open_b, close_b = "", ""
    if jp_body.startswith(KAGI) and jp_body.rstrip().endswith("」"):
        open_b, close_b = KAGI, "」"
    elif jp_body.startswith("（") and jp_body.rstrip().endswith("）"):
        open_b, close_b = "（", "）"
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
        new_text.encode("cp932")
    except Exception as ex:
        return None, f"niekodowalne cp932 po mapowaniu PL: {ex}"
    # No slot check: rows longer than the original slot are relocated
    # at write time by apply_rows (upstream option 3).
    return new_text, ""


def normalize_text(s: str) -> str:
    """Normalize whitespace for matching: collapse all space variants to single space
    and strip leading/trailing whitespace from each line."""
    lines = [SPACE_RUN.sub(' ', line).strip() for line in s.split('\n')]
    return '\n'.join(lines)


def split_speaker_body(text: str) -> tuple[str, str]:
    """Split a stage row into (speaker, body)."""
    parts = text.split('\n', 1)
    if len(parts) >= 2:
        return parts[0], parts[1]
    return '', text


def build_speaker_body_index(rows: list[dict]) -> dict[tuple[str, str], list[dict]]:
    """Index stage rows by (speaker, normalized JP body).

    Identical JP text can be different utterances for different speakers
    (「ワン！」 = a dog's bark vs Kappei's "One!").  A body-only index
    made each PL entry apply to every speaker's row, so the last filled
    translation won for all of them.
    """
    index: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        speaker, body = split_speaker_body(row['text'])
        key = (speaker, normalize_text(body))
        index.setdefault(key, []).append(row)
    return index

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
    """Parse translator Markdown without dropping continuation lines.

    The returned files use three spaces for both JP and PL continuation
    lines.  In particular, a line containing only those spaces is a blank
    line inside a long narration, and a PL continuation may start with ``(``.
    Only the two actual package annotations terminate a field; arbitrary
    parenthesized Polish text is content.

    v11 ``kontekst:`` files and old ``[Dialog - X]`` headers remain supported.
    Returns ``{'jp_body': ..., 'pl': ..., 'speaker': ...}`` for each element.
    """
    entries = []
    current = None
    in_jp = False
    in_pl = False
    metadata_prefixes = (
        'limit:', 'tokeny:', 'EN:', 'blok:', 'bloki:', 'seria:',
        'postać:', 'właściciel:', 'mechy:', 'część:', 'umiejętność:',
        'źródło:', 'nazwa spirita:',
    )

    def finish_entry():
        nonlocal current
        if current is not None:
            current['jp_body'] = '\n'.join(current.pop('jp_lines')).strip()
            pl_lines = current.pop('pl_lines')
            current['pl'] = ('\n'.join(pl_lines).strip() or None) if pl_lines else None
            entries.append(current)
            current = None

    for line in text.split('\n'):
        m = re.match(r'^(\d+)\. \[(.+?)\](?:[ \t]+(.*))?$', line)
        if m:
            finish_entry()
            label = m.group(2)
            speaker = label.split(' - ', 1)[1] if ' - ' in label else None
            current = {'jp_lines': [], 'pl_lines': [], 'speaker': speaker}
            in_jp = False
            in_pl = False
            rest = (m.group(3) or '').strip()
            if rest:  # old format: JP text starts on the header line
                current['jp_lines'].append(rest)
                in_jp = True
            continue
        if current is None:
            continue
        stripped = line.strip()
        if stripped.startswith('mówi:'):
            in_jp = False
            in_pl = False
            sp = stripped[5:].strip()
            if sp and current['speaker'] is None:
                current['speaker'] = sp
            continue
        if stripped.startswith('kontekst:'):
            in_jp = False
            in_pl = False
            km = re.search(r'mówi\s+(\S+)', stripped)
            if km and current['speaker'] is None:
                current['speaker'] = km.group(1)
            continue
        if stripped.startswith('JP:'):
            in_jp = True
            in_pl = False
            first = stripped[3:].strip()
            if first:
                current['jp_lines'].append(first)
            continue
        if stripped.startswith('PL:'):
            in_jp = False
            in_pl = True
            pl_text = stripped[3:].strip()
            if pl_text:
                current['pl_lines'].append(pl_text)
            continue
        if (stripped.startswith(metadata_prefixes)
                or stripped.startswith('(powtórzenie elementu ')
                or stripped.startswith('(element zbędny')):
            in_jp = False
            in_pl = False
            continue
        if line.startswith('   '):
            # The indentation is Markdown formatting, not field content.
            # Keep empty continuation lines as well as nonempty ones.
            content = line[3:].strip()
            if in_pl:
                current['pl_lines'].append(content)
                continue
            if in_jp:
                current['jp_lines'].append(content)
                continue
        # An unindented blank line separates entries.  An unindented prose
        # line after a field also ends that field; it is not translated text.
        in_jp = False
        in_pl = False

    finish_entry()
    return entries


# --- relocation writer (upstream retro-trans apply_fixes.py, "option 3") ---
STAGE_BASE = 0x7566F0  # RAM base of a decompressed stage record (upstream)


def _compress_record(args):
    idx, plain = args
    return idx, banlz.compress_record_optimal(plain)


def apply_rows_to_blob(raw, rows, virgin_blob, force, fit_span=True):
    """Apply translated rows to a STAGE.BIN image held in memory.

    Pure counterpart of :func:`apply_rows`: takes the raw bytes of the
    STAGE.BIN ISO extent and the virgin (untranslated) STAGE.BIN bytes,
    applies the same in-place/relocation writer, and returns
    ``(new_raw_or_None, problems, stats)``.  ``new_raw`` is None when
    nothing was written (nothing to edit, or problems without force).
    This is what the self-contained patcher (``build_z_patch.py``) uses,
    so the whole patch can be computed in memory before the ISO copy is
    written via :func:`iso_pack.patch_iso`.

    ``fit_span=False`` (the patcher's mode): the ISO member is replaced
    wholesale by :func:`iso_pack.patch_iso`, so recompressed records do
    NOT need to fit their original compressed span -- they are packed
    sequentially and the member just gets a new length.  This lets the
    patcher use the fast greedy banlz encoder (measured ~100x faster
    than the DP-optimal one) instead of refusing overflowing records.
    The decoded record set must still be identical (asserted below).
    """
    import multiprocessing

    raw = bytearray(raw)
    items = banlz.decompress_all(bytes(raw))
    virgin = banlz.decompress_all(virgin_blob)
    before = {o: bytes(d) for o, d in items if d is not None}

    by_rec = {}
    for r in rows:
        by_rec.setdefault(r['rec'], []).append(r)

    problems, edited = [], {}
    stats = {'inplace': 0, 'relocated': 0, 'unchanged': 0}
    for rec, rec_rows in sorted(by_rec.items()):
        if rec >= len(items) or items[rec][1] is None or virgin[rec][1] is None:
            problems.append(f'rec{rec}: record missing')
            continue
        jb = bytes(virgin[rec][1])
        eb = bytearray(items[rec][1])
        ptr = {}
        for i in range(0, len(jb) - 4, 4):
            v = struct.unpack_from('<I', jb, i)[0] - STAGE_BASE
            if 0 <= v < len(jb):
                ptr.setdefault(v, []).append(i)
        rec_changed = False
        for r in rec_rows:
            off = r['off']
            for p2 in ptr.get(off, []):
                if p2 + 4 <= len(eb):
                    v = struct.unpack_from('<I', bytes(eb), p2)[0] - STAGE_BASE
                    if 0 <= v < len(eb):
                        off = v
                        break
            if off >= len(eb):
                problems.append(f"rec{rec} off{r['off']}: offset past end")
                continue
            e = eb.find(b'\x00', off)
            if e < 0:
                e = len(eb)
            k = e
            while k < len(eb) and eb[k] == 0:
                k += 1
            try:
                nb = r['text'].encode('cp932')
            except Exception as ex:
                problems.append(f"rec{rec} off{r['off']}: not cp932-encodable: {ex}")
                continue
            if nb == bytes(eb[off:e]):
                stats['unchanged'] += 1
                continue
            if len(nb) < k - off:
                eb[off:k] = nb + b'\x00' * (k - off - len(nb))
                stats['inplace'] += 1
                rec_changed = True
                continue
            # relocate: append at record end, repoint, zero old slot
            new_off = len(eb)
            eb += nb + b'\x00'
            op = struct.pack('<I', STAGE_BASE + off)
            npp = struct.pack('<I', STAGE_BASE + new_off)
            cnt, j = 0, 0
            while True:
                j = eb.find(op, j)
                if j < 0:
                    break
                if j % 4 == 0:
                    eb[j:j + 4] = npp
                    cnt += 1
                    j += 4
                else:
                    j += 1
            if cnt < 1:
                del eb[new_off:]
                problems.append(f"rec{rec} off{r['off']}: no pointer to repoint "
                                f"(row cannot be relocated; shorten it)")
                continue
            for x in range(off, k):
                eb[x] = 0
            stats['relocated'] += 1
            rec_changed = True
        if rec_changed:
            edited[rec] = bytes(eb)

    if not edited:
        return None, problems, stats
    if problems and not force:
        return None, problems, stats

    if fit_span:
        pool = multiprocessing.Pool(max(1, (os.cpu_count() or 4) - 2))
        packed = dict(pool.map(_compress_record, list(edited.items())))
        pool.close()
        pool.join()
        overflow = []
        for rec in edited:
            hdr = items[rec][0]
            blob = packed[rec]
            nxt = min([h for h, _ in items if h > hdr] or [len(raw)])
            if len(blob) > nxt - hdr:
                overflow.append(f'rec{rec}: recompressed {len(blob)} B > compressed '
                                f'slot {nxt - hdr} B (record grew past its span; '
                                f'shorten its rows)')
        if overflow:
            problems += overflow
            if not force:
                return None, problems, stats
            drop = {int(p.split(':')[0][3:]) for p in overflow}
            edited = {r: b for r, b in edited.items() if r not in drop}
            if not edited:
                return None, problems, stats
        for rec in edited:
            hdr = items[rec][0]
            blob = packed[rec]
            nxt = min([h for h, _ in items if h > hdr] or [len(raw)])
            raw[hdr:hdr + len(blob)] = blob
            for i in range(hdr + len(blob), nxt):
                raw[i] = 0
    else:
        # Patch-whole-member mode: greedy encode, records packed
        # sequentially (the ISO member's directory record gets a new
        # length from iso_pack.patch_iso).
        out = bytearray()
        for i, (hdr, data) in enumerate(items):
            if i in edited:
                out += banlz.compress_record(edited[i])
            else:
                out += bytes(raw[hdr:items[i + 1][0]] if i + 1 < len(items)
                             else raw[hdr:])
        raw = out

    check = {o: bytes(d) for o, d in banlz.decompress_all(bytes(raw))
             if d is not None}
    if fit_span:
        assert set(check) == set(before), 'record set changed'
        changed = sorted(o for o in before if check[o] != before[o])
        assert set(changed) <= {items[r][0] for r in edited}, \
            'unexpected records changed'
    else:
        # Sequential packing shifts offsets; compare record CONTENT by
        # position and require the same record count as the original.
        orig_recs = [d for _, d in items if d is not None]
        new_recs = list(check.values())
        assert len(orig_recs) == len(new_recs), 'record count changed'
        changed = [i for i, (a, b) in enumerate(zip(orig_recs, new_recs))
                   if a != b]
        assert set(changed) <= set(edited), 'unexpected records changed'
    return bytes(raw), problems, stats


def apply_rows(iso_path, rows, stage_bin_path, write, force):
    """Write translated rows into the ISO stage extent.

    Rows that fit their slot are rewritten in place. Rows that outgrow
    the slot are RELOCATED (upstream option 3): the new text is appended
    at the end of the decompressed record, every 4-aligned pointer
    (STAGE_BASE + old_offset) is rewritten to the new offset, and the old
    slot is zeroed. Rows are located by re-resolving pointers from the
    virgin record, so re-running on a patched ISO finds relocated rows.
    Records are recompressed optimally and must fit their original
    compressed span; overflows are reported as problems.

    Returns (problems, stats); problems is a list of strings. When
    problems exist and force is False, nothing is written.
    """
    from rewrap_dialogue import LBA, SECTOR, SIZE

    f = open(iso_path, 'r+b' if write else 'rb')
    f.seek(LBA * SECTOR)
    raw = bytearray(f.read(SIZE))
    virgin_blob = Path(stage_bin_path).read_bytes()
    new_raw, problems, stats = apply_rows_to_blob(raw, rows, virgin_blob, force)
    if new_raw is None:
        f.close()
        return problems, stats
    f.seek(LBA * SECTOR)
    f.write(new_raw)
    f.close()
    return problems, stats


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
                        help='Only generate JSON, do not write to the ISO')
    parser.add_argument('--force', action='store_true',
                        help='Apply valid rows even if some PL rows fail box checks or relocation')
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

    # Build index: (speaker, normalized JP body) -> list of rows.
    # Speaker is part of the key: identical JP spoken by different people
    # is a different utterance and must receive its own PL translation.
    body_index = build_speaker_body_index(rows)

    print(f'  {len(body_index)} unique (speaker, JP body) pairs indexed')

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
    rejected = []  # (jp snippet, pl snippet, reason) -- box failures
    for entry in all_entries:
        jp_body = entry.get('jp_body', '')
        pl_text = entry.get('pl', '')
        speaker = entry.get('speaker', '')
        if not jp_body or not pl_text:
            continue

        candidates = body_index.get((speaker or '', normalize_text(jp_body)))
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
            # Wrap to 3x34, encode PL letters, charge brackets. Over-slot
            # rows are fine: the writer relocates them at apply time.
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

    print(f'\nMatched (box OK): {matched}')
    print(f'Rejected by box check: {len(rejected)}')
    for jp_s, pl_s, reason in rejected[:15]:
        print(f'  REJECT jp={jp_s!r} pl={pl_s!r}: {reason}')
    if len(rejected) > 15:
        print(f'  ... and {len(rejected) - 15} more')
    print(f'Unmatched: {unmatched}')

    if unmatched_samples:
        print(f'\nSample unmatched JP bodies:')
        for s in unmatched_samples:
            print(f'  {s!r}')

    # Write JSON (report artifact; the writer below consumes rows directly)
    json_path = Path(args.json_out)
    output = {'rows': output_rows}
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f'\nJSON written to {json_path} ({json_path.stat().st_size} bytes)')

    if rejected and not args.force and not args.no_apply:
        print(f'\nSTOP: {len(rejected)} PL rows fail the 3x34 box check (see above).')
        print('JSON contains only the valid rows. Fix the rejected PL texts '
              '(shorten) or re-run with --force to apply the rest anyway.')
        sys.exit(1)

    if args.no_apply:
        print('JSON generation complete (--no-apply). To write into the ISO '
              'rerun without --no-apply; the same tool applies the rows, '
              'relocating over-slot texts at record ends.')
        return

    write = not args.dry_run
    problems, stats = apply_rows(args.iso, output_rows, stage_path, write,
                                 args.force)
    print(f"\nApply: {stats['inplace']} in-place, {stats['relocated']} relocated, "
          f"{stats['unchanged']} unchanged; {len(problems)} problem(s)")
    for p in problems[:15]:
        print(f'  PROBLEM {p}')
    if len(problems) > 15:
        print(f'  ... and {len(problems) - 15} more')
    if problems and not args.force:
        print('\nNothing written (problems above). Fix them or re-run with --force.')
        sys.exit(1)
    if not write:
        print('\n(dry run - rerun without --dry-run to write)')
        return
    print('\nVerifying pointers...')
    result2 = subprocess.run([sys.executable, str(VENDOR / 'verify_pointers.py'),
                              args.iso, '--min', '85'],
                             capture_output=True, text=True)
    print(result2.stdout)
    if result2.stderr:
        print(result2.stderr)
    if result2.returncode != 0:
        print(f'\nverify_pointers.py returned exit code {result2.returncode}')

    print('\nDone!')


if __name__ == '__main__':
    main()
