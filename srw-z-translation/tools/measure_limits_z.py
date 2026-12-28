#!/usr/bin/env python3
"""Measure true text limits for SRW Z surfaces (2026-12-28).

Replaces the invented category constants that build_translator_package.py
used to ship (270 for scenes/battle quotes, 78/200/40/... for views).
Every number in docs/LIMITY_Z.md comes from this script run against the
owner's extracted files in local/inputs/data/ (Drive SRWZ tree; IDs and
SHA-256 in docs/LIMITY_Z.md). Output JSON goes to local/ (ignored);
the committed artifact is the script + the summary doc.

What is measured must match the apply pipeline it budgets for:
  STAGE/HSFC rows -> vendored apply_script.py in-place discipline:
    encoded row must fit the original slot (string bytes + NUL run),
    body <= 3 lines, <= 34 display columns/line, placeholders expanded
    ($F=14, $n/$f=7, $l=6 cols). Polish dialogue encoding is 1 byte per
    ASCII/Polish char (reserved-byte private codes, see
    tools/pl_font_codes.json and docs/FONT_RESEARCH.md), so the byte
    budget is computed in PL-text characters with the locked speaker
    line and the 「」/（） brackets charged against the slot.
  SRVC -> upstream invariant (vendor srvc_apply.py): replacement must be
    EXACTLY the JP byte length; measured here as JP cp932 byte length
    per quote string, total and unique.
  COMPDATA pool -> vendor pool.py: entries, packed size on the 8-byte
    grid, free bytes after repack, pointer count, stray-on-stride count.
  MAPNAME -> fixed 256-byte stride entries, JP byte lengths.
  ZKN -> vendored zkn.py chunk parse, DSCR lengths per kind.

Usage: python3 tools/measure_limits_z.py [--json-out PATH]
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "vendor" / "retro-trans" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import banlz  # noqa: E402
import pool as pool_mod  # noqa: E402
import srvc  # noqa: E402
import zkn as zkn_mod  # noqa: E402

D = HERE / "local" / "inputs" / "data"

JP = re.compile(r"[぀-ゟ゠-ヿ一-鿿]")
KAGI, PAREN = "「", "（"
EXPAND = {"$F": "x" * 14, "$n": "x" * 7, "$f": "x" * 7, "$l": "x" * 6}
TOKEN_RE = re.compile(r"\$[A-Za-z][A-Za-z0-9]*|％|＃|\{[^}]*\}|《[^》]*》")
WIDTH, MAXLINES = 34, 3


def ecols(s: str) -> int:
    """Column width exactly as vendored apply_script.py counts it."""
    for k, v in EXPAND.items():
        s = s.replace(k, v)
    return sum(2 if ord(c) > 0x2000 else 1 for c in s)


def pct(sorted_vals, p):
    if not sorted_vals:
        return None
    i = min(len(sorted_vals) - 1, int(p * len(sorted_vals)))
    return sorted_vals[i]


def dist(vals):
    v = sorted(vals)
    return {
        "n": len(v),
        "min": v[0] if v else None,
        "p25": pct(v, 0.25),
        "median": pct(v, 0.5),
        "p75": pct(v, 0.75),
        "p95": pct(v, 0.95),
        "max": v[-1] if v else None,
    }


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract_rows(path: Path):
    """NUL-terminated cp932 strings with JP, with slot sizes (builder logic)."""
    raw = path.read_bytes()
    rows = []
    for idx, (hdr, data) in enumerate(banlz.decompress_all(raw)):
        if data is None:
            continue
        buf = bytes(data)
        i = 0
        while i < len(buf):
            j = buf.find(b"\x00", i)
            if j == -1:
                j = len(buf)
            seg = buf[i:j]
            if len(seg) > 1:
                try:
                    s = seg.decode("cp932")
                    if s.encode("cp932") == seg and JP.search(s):
                        if not any(ord(c) < 0x20 and c != "\n" for c in s):
                            k = j
                            while k < len(buf) and buf[k] == 0:
                                k += 1
                            rows.append({"rec": idx, "off": i, "slot": k - i,
                                         "text": s, "nbytes": len(seg)})
                except Exception:
                    pass
            i = j + 1
    return rows


def measure_banlz_text(path: Path, label: str):
    rows = extract_rows(path)
    dialogue = []
    over_box = 0
    for r in rows:
        parts = r["text"].split("\n")
        if len(parts) < 2:
            continue
        speaker, body_lines = parts[0], parts[1:]
        body = "\n".join(body_lines)
        if not (body_lines[0].startswith(KAGI) or body_lines[0].startswith(PAREN)):
            continue
        bracket_cols = 4  # 「」 or （） : 2 cols each, counted in line cols below
        cols = [ecols(l) for l in body_lines]
        if len(body_lines) > MAXLINES or max(cols, default=0) > WIDTH:
            over_box += 1
        tokens = TOKEN_RE.findall(body)
        token_chars = sum(len(t) for t in tokens)
        token_extra_cols = sum(ecols(t) - len(t) for t in tokens)
        speaker_bytes = len(speaker.encode("cp932"))
        bracket_bytes = 4  # two fullwidth cp932 chars
        const_bytes = speaker_bytes + 1 + bracket_bytes
        byte_budget = r["slot"] - const_bytes  # PL-text chars that fit the slot
        col_budget = MAXLINES * WIDTH - bracket_cols - token_extra_cols
        limit = min(byte_budget, col_budget)
        dialogue.append({
            "slot": r["slot"], "jp_body_chars": len(body),
            "jp_body_bytes": len(body.encode("cp932")),
            "body_lines": len(body_lines), "max_line_cols": max(cols, default=0),
            "byte_budget_pl_chars": byte_budget,
            "col_budget_pl_chars": col_budget,
            "limit_pl_chars": limit,
            "binds": "bytes" if byte_budget <= col_budget else "cols",
            "token_chars": token_chars,
        })
    return {
        "file": label, "sha256": sha256(path), "bytes": path.stat().st_size,
        "rows_total": len(rows), "dialogue_rows": len(dialogue),
        "jp_rows_over_box": over_box,
        "slot_bytes": dist([d["slot"] for d in dialogue]),
        "limit_pl_chars": dist([d["limit_pl_chars"] for d in dialogue]),
        "byte_budget_pl_chars": dist([d["byte_budget_pl_chars"] for d in dialogue]),
        "col_budget_pl_chars": dist([d["col_budget_pl_chars"] for d in dialogue]),
        "jp_body_chars": dist([d["jp_body_chars"] for d in dialogue]),
        "binds": dict(collections.Counter(d["binds"] for d in dialogue)),
        "limit_lt_jp_chars": sum(1 for d in dialogue
                                 if d["limit_pl_chars"] < d["jp_body_chars"]),
    }


def measure_srvc():
    bin_path, seg_path = D / "srvc.bin", D / "srvc.seg"
    data, segdata = bin_path.read_bytes(), seg_path.read_bytes()
    seg = srvc.read_seg(segdata)
    blocks = srvc.parse(data, seg)
    parsed = [b for b in blocks if b.has_text]
    quote_bytes, quote_texts, all_bytes = [], [], []
    for b in parsed:
        for s in b.strings:
            all_bytes.append(len(s))
            try:
                t = s.decode("cp932")
            except Exception:
                continue
            if KAGI in t:
                quote_bytes.append(len(s))
                quote_texts.append(t)
    return {
        "file": "srvc.bin", "sha256": sha256(bin_path), "bytes": len(data),
        "seg_sha256": sha256(seg_path), "seg_entries": len(seg),
        "seg_eof_sentinel": seg[-1] if seg else None,
        "seg_sentinel_equals_size": bool(seg) and seg[-1] == len(data),
        "blocks_total": len(blocks), "blocks_parsed": len(parsed),
        "blocks_raw": len(blocks) - len(parsed),
        "strings_total": len(all_bytes),
        "quote_strings": len(quote_bytes),
        "quote_unique": len(set(quote_texts)),
        "quote_jp_bytes": dist(quote_bytes),
        "all_string_bytes": dist(all_bytes),
    }


def measure_compdata():
    path = D / "compdata.bn"
    raw = path.read_bytes()
    items = list(banlz.decompress_all(raw))
    rec = bytes(items[0][1])
    ent = pool_mod.entries(rec)
    starts = {a for a, _, _ in ent}
    ptrs = pool_mod.pointers(rec, starts)
    strays = pool_mod.stray_pointers_on_a_stride(rec, starts)
    packed_end = pool_mod.POOL_LO
    for _, text, _ in ent:
        packed_end += ((len(text) + 1 + 7) // 8) * 8
    last_end = max(a + s for a, _, s in ent) if ent else pool_mod.POOL_LO
    return {
        "file": "compdata.bn", "sha256": sha256(path), "bytes": len(path.read_bytes()),
        "record_bytes": len(rec), "pool_entries": len(ent),
        "pool_lo": pool_mod.POOL_LO, "pool_hi": pool_mod.POOL_HI,
        "pool_last_end": last_end, "packed_end_if_repacked": packed_end,
        "free_after_repack": pool_mod.POOL_HI - packed_end,
        "reclaimed_by_repack": packed_end - last_end if False else (last_end - pool_mod.POOL_LO) - (packed_end - pool_mod.POOL_LO),
        "pointers": len(ptrs), "strays_on_stride": len(strays),
        "entry_bytes": dist([len(t) for _, t, _ in ent]),
        "entry_slot_bytes": dist([s for _, _, s in ent]),
    }


def measure_mapname():
    path = D / "mapname.bin"
    raw = path.read_bytes()
    names_bytes, names = [], []
    for i in range(0, len(raw), 256):
        seg = raw[i:i + 256].rstrip(b"\x00")
        names_bytes.append(len(seg))
        try:
            names.append(seg.decode("cp932"))
        except Exception:
            pass
    jp_names = [n for n in names if JP.search(n)]
    return {
        "file": "mapname.bin", "sha256": sha256(path), "bytes": len(raw),
        "stride": 256, "entries": len(raw) // 256,
        "jp_names": len(jp_names),
        "name_bytes": dist(names_bytes),
        "name_chars": dist([len(n) for n in jp_names]),
    }


def measure_zkn(fname):
    path = D / fname
    raw = path.read_bytes()
    items = list(banlz.decompress_all(raw))
    kinds = collections.Counter()
    dscr_bytes, records = [], 0
    for hdr, data in items:
        if data is None:
            continue
        rec = bytes(data)
        if len(rec) < 0x20:
            continue
        size = struct.unpack_from("<I", rec, 0x0C)[0]
        payload = rec[0x20:0x20 + size]
        if len(payload) < 16:
            continue
        try:
            _, kind, _, chunks = zkn_mod.parse(payload)
        except Exception:
            continue
        records += 1
        kinds[kind] += 1
        for tag, _off, blob in chunks:
            if tag == "DSCR":
                dscr_bytes.append(len(blob.rstrip(b"\x00")))
    return {
        "file": fname, "sha256": sha256(path), "bytes": len(raw),
        "records": records, "kinds": dict(kinds),
        "dscr_bytes": dist(dscr_bytes),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json-out", default=str(HERE / "local" / "inputs" / "limits_z.json"))
    args = ap.parse_args()
    out = {"inputs_sha256": {}}
    for p in sorted(D.iterdir()):
        if p.is_file():
            out["inputs_sha256"][p.name] = {"sha256": sha256(p), "bytes": p.stat().st_size}
    out["stage"] = measure_banlz_text(D / "stage.bin", "stage.bin")
    print("STAGE done", out["stage"]["dialogue_rows"])
    out["hsfc"] = measure_banlz_text(D / "HSFC.BIN", "HSFC.BIN")
    print("HSFC done", out["hsfc"]["dialogue_rows"])
    out["srvc"] = measure_srvc()
    print("SRVC done", out["srvc"]["quote_strings"])
    out["compdata"] = measure_compdata()
    print("COMPDATA done", out["compdata"]["pool_entries"])
    out["mapname"] = measure_mapname()
    print("MAPNAME done", out["mapname"]["entries"])
    out["zkn"] = {f: measure_zkn(f) for f in
                  ["MtVZknKW.bin", "MtVZknPt.bin", "MtVZknRt.bin"]}
    print("ZKN done")
    Path(args.json_out).write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
