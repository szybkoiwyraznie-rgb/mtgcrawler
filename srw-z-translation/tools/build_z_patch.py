#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""[Historia: zastąpione przez srwz_build.py, build_patcher_zip.py i build_czytanki.py, zob. docs/PATCHER.md]

SRW Z PL1 patcher — build the full Polish patch of the ISO in one pass.

Self-contained orchestrator (modeled on the SRW OE
``build_translation_patch.py``): it reads the user's original ISO
member by member (never modifying it), applies every translation surface
to an in-memory copy of the changed member, and writes one patched ISO
via :func:`iso_pack.patch_iso`, which appends the changed members to a
copy of the original image and rewrites only their directory records.

Surfaces (docs/TEXT_SURFACES.md) and their writers:

* ``DATA/stage.bin``      — scenario dialogue (scenes). 3x34 box, in-place
  writes with upstream-option-3 relocation for over-slot rows
  (:func:`apply_pl_translation.apply_rows_to_blob`).
* ``DATA/compdata.bn``    — names/titles/bios/UI pool (robots & mechs).
* ``btl/SRVC.BIN``        — battle quotes (SRVC, byte-exact).
* ``MAP/MAPNAME.BIN``     — 195 map names, fixed 256-B stride.
* ``DATA/HSFC.BIN``       — stage synopses (banlz).
* ``SLPS_258.87``         — boot ELF UI strings (in-place SJIS).
* ``DATA/MtVZkn*.bin``    — encyclopedia archives (banlz, XOR 0x5E).
* ``DATA/MtV_ProS.BIN``   — opening narration (banlz rawt).

Rows the writers refuse (translation too long for its slot, JP that no
longer matches, two rows on one target) go to ``build_report.json``;
the build continues and exits 1 only on a structural break.

Usage::

    python3 tools/build_z_patch.py --iso <orig.iso> --plan translations/pl1/patch-plan.json
                                   --out <patched.iso> [--dry-run]

``--dry-run`` computes everything, writes ``build_report.json``, and
skips the ISO write.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / 'tools'))
sys.path.insert(0, str(HERE / 'vendor' / 'retro-trans' / 'tools'))

import iso_pack  # noqa: E402

import apply_pl_translation as stage_apply  # noqa: E402
import compdata_surface  # noqa: E402
import srvc_surface  # noqa: E402
import mapname_surface  # noqa: E402
import hsfc_surface  # noqa: E402
import zkn_surface  # noqa: E402
import elf_surface  # noqa: E402
import kw_surface  # noqa: E402
import pros_surface  # noqa: E402

# ISO member paths (owner tree, upper-case identifiers in the image).
STAGE_MEMBER = 'DATA/STAGE.BIN'
COMPDATA_MEMBER = 'DATA/COMPDATA.BN'
SRVC_MEMBER = 'BTL/SRVC.BIN'
SRVC_SEG_MEMBER = 'BTL/SRVC.SEG'
MAPNAME_MEMBER = 'MAP/MAPNAME.BIN'
HSFC_MEMBER = 'DATA/HSFC.BIN'
ZKN_PT_MEMBER = 'DATA/MTVZKNPT.BIN'
ZKN_KW_MEMBER = 'DATA/MTVZKNKW.BIN'
PROS_MEMBER = 'DATA/MTV_PROS.BIN'
ELF_MEMBER = 'SLPS_258.87'
ZKN_MEMBERS = ('DATA/MTVZKNKW.BIN', 'DATA/MTVZKNPT.BIN', 'DATA/MTVZKNRT.BIN')
PROS_MEMBER = 'DATA/MTV_PROS.BIN'


def log(msg=''):
    print(msg)


def load_plan(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def extract_stage_rows(stage_blob: bytes) -> list[dict]:
    """All rows of the STAGE.BIN image, indexed by (rec, off)."""
    import tempfile
    with tempfile.NamedTemporaryFile(suffix='.bin', delete=False) as tf:
        tf.write(stage_blob)
        tmp = tf.name
    try:
        return stage_apply.extract_all_rows(Path(tmp))
    finally:
        Path(tmp).unlink(missing_ok=True)


def build_stage_rows(plan_rows, stage_rows_index):
    """Route plan rows to writer rows (speaker locked, PL wrapped/encoded).

    Returns (writer_rows, refused) where refused is a list of
    ``{rec, off, file, element, reason}``.
    """
    writer_rows = []
    refused = []
    for p in plan_rows:
        rec, off = p.get('rec'), p.get('off')
        key = (rec, off)
        cand = stage_rows_index.get(key)
        if not cand:
            refused.append({'rec': rec, 'off': off, 'file': p.get('file'),
                            'element': p.get('element'),
                            'reason': 'brak wiersza STAGE dla (rec, off)'})
            continue
        speaker, jp_body = stage_apply.split_speaker_body(cand['text'])
        pl = p.get('pl', '')
        if not pl:
            continue  # empty = no change (package contract)
        new_text, reason = stage_apply.build_row_text(speaker, jp_body, pl,
                                                      p.get('slot', 0))
        if new_text is None:
            refused.append({'rec': rec, 'off': off, 'file': p.get('file'),
                            'element': p.get('element'), 'reason': reason})
            continue
        writer_rows.append({'rec': rec, 'off': off, 'slot': p.get('slot', 0),
                            'text': new_text})
    return writer_rows, refused


def apply_stage_surface(stage_blob: bytes, writer_rows, force):
    """Patch STAGE.BIN in memory. Returns (new_blob, problems, stats).

    The ISO member is replaced wholesale by iso_pack.patch_iso, so the
    greedy banlz encoder is used and records need not fit their original
    compressed span (fit_span=False).
    """
    return stage_apply.apply_rows_to_blob(stage_blob, writer_rows,
                                          stage_blob, force, fit_span=False)


def _compdata_location_set(comp_blob: bytes) -> set:
    """Normalized JP strings present in the COMPDATA pool (whole + lines).

    Used to route an entry to COMPDATA only when its JP actually lives
    there — UI/ability text is split between the ELF and the COMPDATA
    pool, and the split is per-string, not per-file.
    """
    import banlz
    import compdata_pool as cpool
    rec = compdata_surface.load_record_bytes(comp_blob)
    pool_entries = cpool.pool_mod.entries(rec)
    norm = compdata_surface._norm
    found = set()
    for _off, text, _slot in pool_entries:
        try:
            key = text.decode('cp932')
        except UnicodeDecodeError:
            continue
        found.add(norm(key))
        for line in key.split('\n'):
            found.add(norm(line))
    return found


def _in_elf_field(elf_blob: bytes, jp: str) -> bool:
    """True if ``jp`` is a standalone NUL-terminated field in the ELF."""
    try:
        jb = jp.encode('cp932')
    except UnicodeEncodeError:
        return False
    for off in elf_surface._find_all(elf_blob, jb):
        end = off + len(jb)
        if end < len(elf_blob) and elf_blob[end] == 0:
            return True
    return False


def route_pool_elf(elf_blob: bytes, comp_blob: bytes, entries):
    """Split ``(jp, pl, source)`` entries into ELF and COMPDATA by location.

    An entry whose JP is a standalone ELF field goes to the ELF surface;
    an entry whose JP is in the COMPDATA pool goes to COMPDATA.  An entry
    found in both is written to both.  Returns ``(elf_entries, comp_entries)``
    where ``elf_entries`` are ``{'n','jp','pl'}`` dicts and ``comp_entries``
    are ``(jp, pl, source)`` tuples.
    """
    comp_norm = _compdata_location_set(comp_blob)
    norm = compdata_surface._norm
    elf_entries, comp_entries = [], []
    for n, (jp, pl, src) in enumerate(entries, 1):
        in_elf = _in_elf_field(elf_blob, jp)
        in_comp = norm(jp) in comp_norm
        if in_elf:
            elf_entries.append({'n': n, 'jp': jp, 'pl': pl})
        if in_comp:
            comp_entries.append((jp, pl, src))
    return elf_entries, comp_entries


def run(args):
    plan = load_plan(args.plan)
    plan_rows = plan.get('rows', [])
    log(f'Plan rows: {len(plan_rows)}')

    iso = Path(args.iso)
    patch = {}
    report = {'surfaces': {}, 'refused': [], 'problems': []}

    # --- STAGE.BIN (scenes) -------------------------------------------------
    log('\n[surface] DATA/STAGE.BIN — scenario dialogue')
    stage_blob = iso_pack.read_member(iso, STAGE_MEMBER)
    log(f'  read {len(stage_blob)} B')
    index = {}
    for r in extract_stage_rows(stage_blob):
        index.setdefault((r['rec'], r['off']), r)
    log(f'  stage rows indexed: {len(index)}')
    writer_rows, refused = build_stage_rows(plan_rows, index)
    report['refused'].extend(refused)
    log(f'  writer rows: {len(writer_rows)}, refused: {len(refused)}')
    new_blob, problems, stats = apply_stage_surface(stage_blob, writer_rows,
                                                    args.force)
    report['problems'].extend(f'STAGE: {p}' for p in problems)
    log(f'  apply: {stats}')
    for p in problems[:10]:
        log(f'    PROBLEM {p}')
    if len(problems) > 10:
        log(f'    ... and {len(problems) - 10} more')
    if new_blob is not None:
        patch[STAGE_MEMBER] = new_blob
        log(f'  STAGE.BIN patched: {len(stage_blob)} -> {len(new_blob)} B')
    else:
        log('  STAGE.BIN unchanged')
    report['surfaces']['STAGE.BIN'] = {
        'applied': new_blob is not None, 'rows': len(writer_rows),
        'refused': len(refused), 'stats': stats}

    # --- COMPDATA.BN + ELF routing (names, titles, UI pool) ---------------
    log('\n[surface] DATA/COMPDATA.BN — names, titles, descriptions')
    md_dir = Path(args.md_dir)
    # Read the virgin COMPDATA + ELF blobs once: routing is per-string, so
    # an entry goes to the surface that actually holds its JP.
    try:
        comp_blob = iso_pack.read_member(iso, COMPDATA_MEMBER)
    except ValueError as exc:
        comp_blob = None
        log(f'  COMPDATA.BN not in ISO: {exc}')
        report['surfaces']['COMPDATA.BN'] = {'applied': False,
                                             'error': str(exc)}
    elf_blob = None
    try:
        elf_blob = iso_pack.read_member(iso, ELF_MEMBER)
    except ValueError:
        pass

    # 03_roboty.md: [Seria] lives in the ZKN PRDC chunk, [Robot] in the
    # COMPDATA pool.  Routing [Seria] to COMPDATA is a parser bug — the
    # series name is nowhere in the pool.
    series_entries: list = []
    robot_entries: list = []
    roboty = md_dir / '03_roboty.md'
    if roboty.exists():
        series_entries, robot_entries = zkn_surface.parse_roboty_md(
            roboty.read_text(encoding='utf-8'))
    log(f'  {len(robot_entries)} robot name(s) -> COMPDATA, '
        f'{len(series_entries)} series name(s) -> ZKN PRDC')

    # 04_bronie.md: weapon names — COMPDATA pool.
    bronie_entries = compdata_surface.collect_entries([md_dir / '04_bronie.md'])

    # 05/07/08: UI / ability / item text is split between the ELF and the
    # COMPDATA pool per-string.  Route each entry to where its JP lives.
    route_files = [md_dir / n for n in
                   ('05_umiejetnosci.md', '07_przedmioty.md',
                    '08_interfejs.md')]
    route_entries = compdata_surface.collect_entries(route_files)
    elf_entries: list = []
    elf_comp_entries: list = []
    if comp_blob is not None and elf_blob is not None and route_entries:
        elf_entries, elf_comp_entries = route_pool_elf(
            elf_blob, comp_blob, route_entries)
    log(f'  routed: {len(elf_entries)} entry(s) -> ELF, '
        f'{len(elf_comp_entries)} -> COMPDATA')

    comp_entries = robot_entries + bronie_entries + elf_comp_entries

    # pool quotes from 02_cytaty_bitewne.md (no blok:) — route by location and
    # merge into the SAME COMPDATA pass.  A quote whose JP lives in the ELF
    # goes to the ELF surface; one whose JP lives in the COMPDATA pool goes to
    # COMPDATA.  Sending an ELF quote to COMPDATA is a parser error, and a
    # second COMPDATA pass over an already-patched pool would lose whole-string
    # matches, so every entry is routed and applied in one pass.
    md_02 = md_dir / '02_cytaty_bitewne.md'
    srvc_entries = srvc_surface.parse_quote_entries(md_02) if md_02.exists() else []
    log(f'  {len(srvc_entries)} SRVC quote entries (with blok:)')
    if md_02.exists() and elf_blob is not None and comp_blob is not None:
        pool_quotes = compdata_surface.collect_pool_quotes(md_02)
        if pool_quotes:
            q_elf, q_comp = route_pool_elf(elf_blob, comp_blob, pool_quotes)
            elf_entries.extend(q_elf)
            comp_entries.extend(q_comp)
            log(f'  +{len(q_elf)} pool quote(s) -> ELF, '
                f'+{len(q_comp)} -> COMPDATA (routed)')

    log(f'  {len(comp_entries)} COMPDATA entries (robots + bronie + routed '
        f'+ pool quotes)')
    if comp_blob is not None:
        comp_new, comp_info = compdata_surface.apply_compdata(
            comp_blob, comp_entries, log=log)
        report['refused'].extend(
            {'file': src, 'jp': jp[:80], 'reason': why}
            for jp, src, why in comp_info['skipped'])
        report['surfaces']['COMPDATA.BN'] = {
            'applied': comp_new is not None,
            'written': comp_info.get('applied', 0),
            'skipped': len(comp_info['skipped']),
            'new_size': comp_info.get('new_size')}
        if comp_new is not None:
            patch[COMPDATA_MEMBER] = comp_new
            log(f'  COMPDATA.BN patched: {len(comp_blob)} -> '
                f'{len(comp_new)} B')

    # --- SRVC.BIN + SRVC.SEG (battle quotes) --------------------------------
    log('\n[surface] BTL/SRVC.BIN — battle quotes')
    log(f'  {len(srvc_entries)} SRVC quote entries (with blok:)')
    try:
        srvc_blob = iso_pack.read_member(iso, SRVC_MEMBER)
        seg_blob = iso_pack.read_member(iso, SRVC_SEG_MEMBER)
    except ValueError as exc:
        log(f'  SRVC not in ISO: {exc}')
        report['surfaces']['SRVC.BIN'] = {'applied': False, 'error': str(exc)}
    else:
        srvc_new, seg_new, srvc_info = srvc_surface.apply_srvc(
            srvc_blob, seg_blob, srvc_entries, log=log)
        report['refused'].extend(
            {'file': src, 'jp': jp[:80], 'reason': why}
            for jp, src, why in srvc_info['skipped'])
        report['surfaces']['SRVC.BIN'] = {
            'applied': srvc_new is not None,
            'written': srvc_info.get('applied', 0),
            'skipped': len(srvc_info['skipped']),
            'new_size': srvc_info.get('new_size')}
        if srvc_new is not None:
            patch[SRVC_MEMBER] = srvc_new
            patch[SRVC_SEG_MEMBER] = seg_new
            log(f'  SRVC.BIN patched: {len(srvc_blob)} -> {len(srvc_new)} B')

    # --- MAPNAME.BIN (map names) -------------------------------------------
    log('\n[surface] MAP/MAPNAME.BIN — map names')
    md_11 = md_dir / '11_nazwy_map.md'
    map_entries = ([(e['jp_body'].strip(), e['pl'].strip(), md_11.name)
                    for e in stage_apply.parse_md_pl(
                        md_11.read_text(encoding='utf-8'))
                    if e.get('pl')]
                   if md_11.exists() else [])
    log(f'  {len(map_entries)} filled PL map names')
    try:
        map_blob = iso_pack.read_member(iso, MAPNAME_MEMBER)
    except ValueError as exc:
        log(f'  MAPNAME.BIN not in ISO: {exc}')
        report['surfaces']['MAPNAME.BIN'] = {'applied': False,
                                             'error': str(exc)}
    else:
        map_new, map_info = mapname_surface.apply_mapname(
            map_blob, map_entries, log=log)
        report['refused'].extend(
            {'file': src, 'jp': jp[:80], 'reason': why}
            for jp, src, why in map_info['skipped'])
        report['surfaces']['MAPNAME.BIN'] = {
            'applied': map_new is not None,
            'written': map_info.get('applied', 0),
            'skipped': len(map_info['skipped'])}
        if map_new is not None:
            patch[MAPNAME_MEMBER] = map_new
            log(f'  MAPNAME.BIN patched: {len(map_blob)} -> {len(map_new)} B')

    # --- HSFC.BIN (stage synopses) -----------------------------------------
    log('\n[surface] DATA/HSFC.BIN — stage synopses')
    md_10 = md_dir / '10_synopsy.md'
    hsfc_entries = ([(e['jp_body'].strip(), e['pl'].strip(), md_10.name)
                     for e in stage_apply.parse_md_pl(
                         md_10.read_text(encoding='utf-8'))
                     if e.get('pl')]
                    if md_10.exists() else [])
    log(f'  {len(hsfc_entries)} filled PL synopsis lines')
    try:
        hsfc_blob = iso_pack.read_member(iso, HSFC_MEMBER)
    except ValueError as exc:
        log(f'  HSFC.BIN not in ISO: {exc}')
        report['surfaces']['HSFC.BIN'] = {'applied': False,
                                          'error': str(exc)}
    else:
        hsfc_new, hsfc_info = hsfc_surface.apply_hsfc(
            hsfc_blob, hsfc_entries, log=log)
        report['refused'].extend(
            {'file': src, 'jp': jp[:80], 'reason': why}
            for jp, src, why in hsfc_info['skipped'])
        report['surfaces']['HSFC.BIN'] = {
            'applied': hsfc_new is not None,
            'written': hsfc_info.get('applied', 0),
            'skipped': len(hsfc_info['skipped']),
            'new_size': hsfc_info.get('new_size')}
        if hsfc_new is not None:
            patch[HSFC_MEMBER] = hsfc_new
            log(f'  HSFC.BIN patched: {len(hsfc_blob)} -> {len(hsfc_new)} B')

    # --- ZKN (encyclopedia character names, MtVZknPt.bin) -----------------
    log('\n[surface] DATA/MTVZKNPT.BIN — encyclopedia character names')
    md_00 = md_dir / '00_postacie.md'
    if md_00.exists():
        postac_entries, alias_entries = zkn_surface.parse_postacie_md(
            md_00.read_text(encoding='utf-8'))
        log(f'  {len(postac_entries)} postać, {len(alias_entries)} alias entries')
        try:
            zkn_blob = iso_pack.read_member(iso, ZKN_PT_MEMBER)
        except ValueError as exc:
            log(f'  MTVZKNPT.BIN not in ISO: {exc}')
            report['surfaces']['MTVZKNPT.BIN'] = {'applied': False,
                                                  'error': str(exc)}
        else:
            zkn_new, zkn_info = zkn_surface.apply_zkn(
                zkn_blob, postac_entries, alias_entries,
                series_entries, log=log)
            report['refused'].extend(
                {'file': '00_postacie.md', 'jp': jp[:80], 'tag': tag,
                 'reason': why}
                for jp, tag, why in zkn_info['skipped'])
            report['surfaces']['MTVZKNPT.BIN'] = {
                'applied': zkn_new is not None,
                'chfn': zkn_info.get('chfn', 0),
                'chnn': zkn_info.get('chnn', 0),
                'prdc': zkn_info.get('prdc', 0),
                'skipped': len(zkn_info['skipped']),
                'new_size': zkn_info.get('new_size')}
            if zkn_new is not None:
                patch[ZKN_PT_MEMBER] = zkn_new
                log(f'  MTVZKNPT.BIN patched: {len(zkn_blob)} -> {len(zkn_new)} B')
    else:
        log('  00_postacie.md not found — skipping ZKN surface')
        report['surfaces']['MTVZKNPT.BIN'] = {'applied': False,
                                             'error': 'no 00_postacie.md'}

    # --- ZKN KW (encyclopedia terms & sources, MtVZknKW.bin) -------------
    log('\n[surface] DATA/MTVZKNKW.BIN — encyclopedia terms & sources')
    md_09 = md_dir / '09_encyklopedia.md'
    md_07 = md_dir / '07_przedmioty.md'
    kw_word_entries: list = []
    kw_srce_entries: list = []
    if md_09.exists():
        kw_word_entries, kw_srce_entries = kw_surface.parse_encyklopedia_md(
            md_09.read_text(encoding='utf-8'))
    if md_07.exists():
        # supplement WORD from 07 (entries whose JP is a KW WORD); the
        # KW terms overlap the part-name list in 07_przedmioty.md
        known_words = {jp for jp, _pl, _s in kw_word_entries}
        for e in stage_apply.parse_md_pl(md_07.read_text(encoding='utf-8')):
            if e.get('pl') and e['jp_body'].strip() not in known_words:
                kw_word_entries.append((e['jp_body'].strip(),
                                        e['pl'].strip(), '07_przedmioty.md'))
    log(f'  {len(kw_word_entries)} word, {len(kw_srce_entries)} srce entries')
    try:
        kw_blob = iso_pack.read_member(iso, ZKN_KW_MEMBER)
    except ValueError as exc:
        log(f'  MTVZKNKW.BIN not in ISO: {exc}')
        report['surfaces']['MTVZKNKW.BIN'] = {'applied': False,
                                              'error': str(exc)}
    else:
        kw_new, kw_info = kw_surface.apply_kw(
            kw_blob, kw_word_entries, kw_srce_entries, log=log)
        report['refused'].extend(
            {'file': '07/09', 'jp': jp[:80], 'tag': tag, 'reason': why}
            for jp, tag, why in kw_info['skipped'])
        report['surfaces']['MTVZKNKW.BIN'] = {
            'applied': kw_new is not None,
            'word': kw_info.get('word', 0),
            'srce': kw_info.get('srce', 0),
            'skipped': len(kw_info['skipped']),
            'new_size': kw_info.get('new_size')}
        if kw_new is not None:
            patch[ZKN_KW_MEMBER] = kw_new
            log(f'  MTVZKNKW.BIN patched: {len(kw_blob)} -> {len(kw_new)} B')

    # --- MtV_ProS.BIN (prologue narration) --------------------------------
    log('\n[surface] DATA/MTV_PROS.BIN — prologue narration')
    md_nar = md_dir / '00_narracje_prologu.md'
    pros_entries: list = []
    if md_nar.exists():
        pros_entries = pros_surface.parse_narracje_md(
            md_nar.read_text(encoding='utf-8'))
    log(f'  {len(pros_entries)} narration elements')
    try:
        pros_blob = iso_pack.read_member(iso, PROS_MEMBER)
    except ValueError as exc:
        log(f'  MTV_PROS.BIN not in ISO: {exc}')
        report['surfaces']['MTV_PROS.BIN'] = {'applied': False,
                                              'error': str(exc)}
    else:
        pros_new, pros_info = pros_surface.apply_pros(
            pros_blob, pros_entries, log=log)
        report['surfaces']['MTV_PROS.BIN'] = {
            'applied': pros_new is not None,
            'written': pros_info.get('written', 0),
            'skipped': len(pros_info.get('skipped', [])),
            'records': pros_info.get('records'),
            'new_size': pros_info.get('new_size')}
        if pros_new is not None:
            patch[PROS_MEMBER] = pros_new
            log(f'  MTV_PROS.BIN patched: {len(pros_blob)} -> {len(pros_new)} B')

    # --- SLPS_258.87 (boot ELF UI strings, in-place SJIS) ------------------
    log('\n[surface] SLPS_258.87 — boot ELF UI strings')
    # elf_entries were routed here from 05/07/08 by location (JP is a
    # standalone field in the ELF).  The ELF writer grows into NUL slack
    # and raises a parser error on anything it cannot place.
    if elf_blob is not None and elf_entries:
        elf_new, elf_info = elf_surface.apply_elf(
            elf_blob, elf_entries, log=log)
        report['refused'].extend(
            {'file': 'routed', 'element': n, 'jp': jp,
             'reason': why}
            for n, jp, why in elf_info['skipped'])
        report['surfaces']['SLPS_258.87'] = {
            'applied': elf_new is not None,
            'written': elf_info.get('applied', 0),
            'skipped': len(elf_info['skipped']),
            'new_size': elf_info.get('new_size')}
        if elf_new is not None:
            patch[ELF_MEMBER] = elf_new
            log(f'  SLPS_258.87 patched: {len(elf_blob)} -> {len(elf_new)} B')
    else:
        reason = 'no routed ELF entries' if not elf_entries else 'ELF not in ISO'
        log(f'  {reason} — skipping ELF surface')
        report['surfaces']['SLPS_258.87'] = {'applied': False,
                                             'error': reason}

    if args.dry_run:
        log('\n--dry-run: skipping ISO write.')
    else:
        out = Path(args.out)
        log(f'\nWriting patched ISO -> {out}')
        result = iso_pack.patch_iso(iso, out, patch)
        log(f'  patch_iso: {result}')

    with open(args.report, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    log(f'\nReport written to {args.report}')

    if report['problems'] and not args.force:
        log('\nStructural problems above; re-run with --force to accept them.')
        return 1
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--iso', required=True, help='Original SRW Z ISO')
    ap.add_argument('--plan', required=True,
                    help='patch-plan.json (imported Z_PL1 return)')
    ap.add_argument('--md-dir',
                    default=str(HERE / 'translations' / 'pl1' / 'PL' / 'widoki'),
                    help='Directory with the returned view MD files')
    ap.add_argument('--out', default=None,
                    help='Output ISO (default: <iso stem>_PL.iso)')
    ap.add_argument('--report', default='build_report.json',
                    help='Build report JSON path')
    ap.add_argument('--dry-run', action='store_true',
                    help='Compute only, do not write the ISO')
    ap.add_argument('--force', action='store_true',
                    help='Apply valid rows even when some rows are refused')
    args = ap.parse_args()
    if args.out is None:
        iso = Path(args.iso)
        args.out = str(iso.with_name(f'{iso.stem}_PL{iso.suffix}'))
    sys.exit(run(args))


if __name__ == '__main__':
    main()
