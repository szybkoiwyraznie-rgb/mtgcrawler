#!/usr/bin/env python3
"""[Historia: zastąpione przez srwz_build.py, build_patcher_zip.py i build_czytanki.py, zob. docs/PATCHER.md]

Build and audit SRW Z PL1 reading editions from the translator return.

Only filled PL fields are rendered.  No English or Japanese fallback and no
new literary translation are introduced.  Source rows are bound by their
actual ``(rec, off)`` address.  Speakers are resolved only through explicitly
validated STAGE command links and the strict COMPDATA -> ZKN chain in
:mod:`pl1_resolver`; an aligned-pointer scan alone yields an unresolved label.

The output is a local, partial reading edition, not a game patch and not a
runtime validation.  This command deliberately does not create a ZIP.  Any
provisional reading artifacts are handoff/diagnostic output, not accepted or
runtime-validated translations.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT / "tools"))
import apply_pl_translation as apt  # noqa: E402
from build_pl1_plan import (  # noqa: E402
    entry_segments, parse_and_inherit, scene_records,
)
from pl1_resolver import (  # noqa: E402
    SourceBindingError, SpeakerResolver, StageRows,
)

GROUP_TITLES = {
    "00-system.md": "System gry",
    "01-samouczek.md": "Samouczek",
    "02-prolog-setsuko.md": "Prolog — trasa Setsuko",
    "03-prolog-rand.md": "Prolog — trasa Rand",
    "04-wspolna-odc-10-15.md": "Wspólna fabuła — odcinki 10–15",
    "05-pacyfik-odc-16-19.md": "Pacyfik — odcinki 16–19",
    "06-gallia-odc-16-19.md": "Gallia — odcinki 16–19",
    "07-wspolna-odc-20-25.md": "Wspólna fabuła — odcinki 20–25",
    "08-sciezka-a-odc-26-32.md": "Ścieżka A — odcinki 26–32",
    "09-sciezka-a-odc-33-40.md": "Ścieżka A — odcinki 33–40",
}
UNKNOWN = "???"
SOURCE_RETURN_SHA256 = "615adfabcefcdb7d521a6a671b964d1dcac4663f5d1b3f819439fe88b1e9df0a"


def read_series(path: Path) -> dict[str, str]:
    """Read existing PL series names; never invent a missing translation."""
    result: dict[str, str] = {}
    if not path.is_file():
        return result
    text = path.read_text(encoding="utf-8-sig")
    for heading, segment in entry_segments(text):
        if heading.group(2) != "Seria":
            continue
        entries = apt.parse_md_pl(segment)
        if len(entries) == 1:
            jp = (entries[0].get("jp_body") or "").strip()
            pl = (entries[0].get("pl") or "").strip()
            if jp and pl:
                result[jp] = pl
    return result


def _load_validated_links(path: Path) -> dict[int, dict[int, list[tuple[int, int]]]]:
    """Load a validated STAGE command-stream link file.

    File format: JSON object keyed by ``"rec:off"``; each value is a list of
    candidate links ``[pointer, type, a, b, speaker_id]``.  Returns the
    ``StageRows.validated_links`` shape ``{rec: {off: [(pointer, speaker_id)]}}``.
    """
    raw = json.loads(path.read_text(encoding="utf-8"))
    links: dict[int, dict[int, list[tuple[int, int]]]] = {}
    for key, entries in raw.items():
        rec_str, off_str = key.split(':', 1)
        rec, off = int(rec_str), int(off_str)
        for entry in entries:
            pointer, speaker_id = entry[0], entry[-1]
            links.setdefault(rec, {}).setdefault(off, []).append(
                (pointer, speaker_id))
    return links


def clean_text(text: str) -> str:
    """Collapse screen wraps without deleting game markup or body tokens."""
    # In particular, 《…》 link markers and ASCII <NN> icons are body tokens:
    # keep their bytes and their order exactly.
    text = re.sub(r"[ \t]*\n[ \t]*", " ", text)
    return re.sub(r"[ \t]+", " ", text).strip()


def dialogue_lines(entry: dict) -> list[str]:
    text = (entry.get("pl") or "").strip()
    if apt.is_choice_menu_body(entry.get("jp_body", "")):
        expected = len(apt._body_lines(entry.get("jp_body", "")))
        lines = apt.choice_menu_pl_lines(text, expected)
        if lines is not None:
            return [clean_text(line.strip("「」")) for line in lines]
    if len(text) >= 2 and text[0] == "「" and text[-1] == "」":
        text = text[1:-1]
    elif len(text) >= 2 and text[0] == "（" and text[-1] == "）":
        text = text[1:-1]
    return [clean_text(text)] if clean_text(text) else []


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _result_row(item: dict) -> dict:
    """The stable, plan-comparable identity of one rendered entry."""
    return {
        "file": item["file"], "scene": item["scene"],
        "element": item["entry"]["element"],
        "rec": item["row"]["rec"], "off": item["row"]["off"],
        "pl": item["entry"]["pl"].strip(),
    }


def validate_against_plan(rendered: list[dict], plan: dict) -> None:
    """Fail if reading and patch plan disagree on any accepted translation."""
    actual = {(r["file"], r["scene"], r["element"]):
              (r["rec"], r["off"], r["pl"]) for r in rendered}
    expected = {(r["file"], r["scene"], r["element"]):
                (r["rec"], r["off"], r["pl"].strip()) for r in plan["rows"]}
    if actual != expected:
        missing = sorted(expected.keys() - actual.keys())
        extra = sorted(actual.keys() - expected.keys())
        changed = sorted(key for key in actual.keys() & expected.keys()
                         if actual[key] != expected[key])
        raise ValueError(
            f"reading/plan mismatch: missing={missing[:3]} extra={extra[:3]} "
            f"changed={changed[:3]}"
        )


def _canonical_cast_entry(resolver: SpeakerResolver, resolution: dict) -> dict | None:
    if resolution["status"] != "resolved":
        return None
    identity = resolution["identity"]
    # Use the canonical short alias for the cast register, even when an individual
    # dialogue row used a full name.  This does not affect the story line itself.
    display, error = resolver.dictionary.translate(identity, "$n")
    if error:
        display = resolution["display"]
    return {
        "key": (identity["owner"], identity.get("alias") or identity["owner"]),
        "display": display,
        "series": identity.get("series", ""),
    }


def build(return_dir: Path, output_dir: Path, *,
          stage_path: Path | None = None, compdata_path: Path | None = None,
          zkn_char_path: Path | None = None, chronology_path: Path | None = None,
          stage: StageRows | None = None, speaker_resolver: SpeakerResolver | None = None,
          plan_path: Path | None = None,
          title_map: dict | None = None, source_return_sha256: str | None = None,
          return_label: str = "PL1",
          links_path: Path | None = None) -> dict:
    """Build a strict local reading edition and its audit receipt.

    Binary inputs are explicit: there is no participant-list or filename
    fallback.  Tests and owner-side builds may inject an already-loaded
    ``stage`` and ``speaker_resolver``.  ``links_path`` points at a
    validated STAGE command-stream link file (``rec:off -> [[ptr, …, id]]``)
    that turns the otherwise-unvalidated pointer scan into speaker ownership.
    """
    return_dir = Path(return_dir)
    output_dir = Path(output_dir)
    if title_map is None:
        title_map = GROUP_TITLES
    if source_return_sha256 is None:
        source_return_sha256 = SOURCE_RETURN_SHA256
    chronology_path = Path(chronology_path) if chronology_path else PROJECT / "docs" / "CHRONOLOGIA_Z.md"
    if stage is None:
        if stage_path is None:
            raise ValueError("strict reading build requires --stage")
        validated_links = None
        if links_path is not None:
            validated_links = _load_validated_links(Path(links_path))
        stage = StageRows(stage_path, with_links=True,
                          validated_links=validated_links)
    if speaker_resolver is None:
        if compdata_path is None or zkn_char_path is None:
            raise ValueError("strict reading build requires --compdata and --zkn-char")
        speaker_resolver = SpeakerResolver.from_paths(
            Path(compdata_path), Path(zkn_char_path),
            return_dir / "widoki" / "00_postacie.md", stage,
        )

    records = scene_records(chronology_path)
    series_names = read_series(return_dir / "widoki" / "03_roboty.md")
    output_dir.mkdir(parents=True, exist_ok=True)
    # Remove only files owned by this generator, never unrelated user files.
    for old in output_dir.glob("srwz_episode_*_PL.md"):
        old.unlink()
    for name in ("srwz_mission_deployments.md", "README.md", "receipt.json", "manifest.json"):
        path = output_dir / name
        if path.exists():
            path.unlink()

    stats = collections.Counter()
    unresolved: collections.Counter = collections.Counter()
    unresolved_reasons: collections.Counter = collections.Counter()
    unresolved_rows: list[dict] = []
    quarantine: list[dict] = []
    skipped_scenes = []
    output_files: list[Path] = []
    deployment_sections: list[str] = []
    rendered: list[dict] = []

    for markdown in sorted((return_dir / "sceny").glob("*.md")):
        parsed_scenes, file_quarantine = parse_and_inherit(markdown, records)
        quarantine.extend(file_quarantine)
        group_scenes: list[str] = []
        for parsed in parsed_scenes:
            heading = parsed["heading"]
            block = parsed["block"]
            scene_number = parsed["scene"]
            metadata = parsed["metadata"]
            route = metadata.get("trasa", "")
            cast: dict[tuple[str, str], dict] = {}
            unresolved_cast: collections.Counter = collections.Counter()
            entries_to_render = []
            scene_missing = 0

            for entry in parsed["entries"]:
                stats["entries"] += 1
                explicit_filled = bool(entry.get("pl")) and not entry["inherited"]
                if explicit_filled:
                    stats["filled"] += 1
                elif entry["inherited"]:
                    stats["inherited"] += 1
                elif entry["has_pl"]:
                    stats["empty"] += 1
                else:
                    stats["missing_pl"] += 1

                try:
                    row = stage.row_for_entry(entry, parsed["record"])
                except SourceBindingError as exc:
                    stats["rejected"] += 1
                    stats["unmatched"] += 1
                    scene_missing += 1
                    quarantine.append({
                        "file": markdown.name, "scene": scene_number,
                        "element": entry["element"], "record": parsed["record"],
                        "reason": str(exc),
                    })
                    continue

                resolution = speaker_resolver.resolve(row, entry.get("label") or "Dialog")
                if resolution["status"] == "resolved":
                    cast_item = _canonical_cast_entry(speaker_resolver, resolution)
                    if cast_item:
                        cast[cast_item["key"]] = cast_item
                elif resolution["status"] == "unresolved":
                    visible = resolution.get("visible") or "(brak mówcy)"
                    unresolved_cast[visible] += 1

                if entry["conflict"]:
                    stats["rejected"] += 1
                    scene_missing += 1
                    continue
                if not entry.get("pl"):
                    scene_missing += 1
                    continue
                row_speaker, row_body = apt.split_speaker_body(row["text"])
                new_text, reason = apt.build_row_text(
                    row_speaker, row_body, entry["pl"], row["slot"]
                )
                if new_text is None:
                    stats["rejected"] += 1
                    scene_missing += 1
                    quarantine.append({
                        "file": markdown.name, "scene": scene_number,
                        "element": entry["element"], "record": parsed["record"],
                        "off": row["off"], "reason": reason,
                    })
                    continue
                stats["planned"] += 1
                lines = dialogue_lines(entry)
                if not lines:
                    stats["empty_rendered"] += 1
                    scene_missing += 1
                    continue
                item = {
                    "file": markdown.name, "scene": scene_number,
                    "entry": entry, "row": row, "resolution": resolution,
                    "lines": lines,
                }
                entries_to_render.append(item)
                rendered.append(item)

            if not entries_to_render:
                skipped_scenes.append({
                    "file": markdown.name, "scene": scene_number,
                    "reason": "no valid filled PL entries",
                })
                continue
            stats["scenes_with_text"] += 1
            scene_lines = [f"## Scena {scene_number}/204 — {route or heading.group(3)}", ""]
            if scene_missing:
                scene_lines += [f"*Pominięto {scene_missing} wpisów bez dostępnego polskiego tłumaczenia w zwrotce.*", ""]

            for item in entries_to_render:
                entry = item["entry"]
                resolution = item["resolution"]
                lines = item["lines"]
                if resolution["status"] == "resolved":
                    speaker = resolution["display"]
                elif resolution["status"] == "narration":
                    speaker = None
                elif resolution.get("visible") == "$n":
                    # A route-dependent token is not a person's name.  Keep it
                    # visible instead of guessing Setsuko or Rand.
                    speaker = "$n"
                else:
                    speaker = UNKNOWN
                if resolution["status"] == "unresolved":
                    visible = resolution.get("visible") or "(brak mówcy)"
                    unresolved[visible] += 1
                    unresolved_reasons[resolution["reason"]] += 1
                    unresolved_rows.append({
                        "file": item["file"], "scene": item["scene"],
                        "element": entry["element"], "rec": item["row"]["rec"],
                        "off": item["row"]["off"], "speaker": visible,
                        "reason": resolution["reason"], "table_ids": resolution.get("table_ids", []),
                    })
                if speaker:
                    scene_lines.append(f"**{speaker}:** {' / '.join(lines)}")
                else:
                    scene_lines.extend(lines)
                scene_lines.append("")
                stats["rendered_lines"] += 1
            group_scenes.extend(scene_lines)
            group_scenes.extend(["---", ""])

            # The separate cast register is derived from resolved dialogue rows,
            # not from the package's participant names or series hints.
            deployment_sections.extend([
                f"## Scena {scene_number} — {route or heading.group(3)}", "",
                "**Rozmieszczenie bojowe:** brak presetów i rekordów Entry w tej zwrotce; nie zgadujemy składu, stron ani fal.", "",
                "**Obsada dialogów (tylko rozstrzygnięte identyfikatory):**", "",
            ])
            if not cast:
                deployment_sections.append("- Brak rozstrzygniętych identyfikatorów w tej scenie.")
            for item in sorted(cast.values(), key=lambda value: value["display"]):
                series = series_names.get(item["series"], "")
                suffix = f" — seria: {series}" if series else ""
                deployment_sections.append(f"- **{item['display']}**{suffix}")
            if unresolved_cast:
                deployment_sections.append(
                    f"- Nierozstrzygnięte etykiety: {sum(unresolved_cast.values())} "
                    "(pozostawione jako ??? lub token $n)."
                )
            deployment_sections.extend(["", "---", ""])

        if group_scenes:
            title = title_map.get(markdown.name, markdown.stem)
            number = markdown.name[:2]
            path = output_dir / f"srwz_episode_{number}_PL.md"
            header = [
                f"# Super Robot Wars Z — {title}", "",
                f"*Polska fabuła do czytania · zwrotka {return_label}*", "",
                "**Uwaga dla czytelnika:** Pominięto wpisy bez dostępnego polskiego tłumaczenia w zwrotce. "
                "Kolejność scen i wypowiedzi pochodzi z pakietu tłumacza; warianty tras nie są łączone w jedną chronologię. "
                "Nierozstrzygnięte etykiety są oznaczone `???`; token `$n` nie jest zgadywany. "
                "Znaczniki zależne od wyboru gracza (`$F`, `$c` itd.) pozostają bez zmian.", "",
                "---", "",
            ]
            path.write_text("\n".join(header + group_scenes).rstrip() + "\n", encoding="utf-8", newline="\n")
            output_files.append(path)

    stats["untranslated"] = stats["empty"] + stats["missing_pl"]

    if plan_path is not None:
        plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
        validate_against_plan([_result_row(item) for item in rendered], plan)
        stats["plan_validated"] = 1

    deployment_header = [
        "# Predefiniowane rozmieszczenia i obsada — SRW Z PL1", "",
        "Ten dokument jest osobnym rejestrem do fabuły, na wzór `mission_deployments` OE. "
        "Zwrotka nie zawiera presetów, rekordów Entry ani danych o falach. Dlatego sekcja "
        "**rozmieszczenia bojowego jest nieodtworzona**. Obsada pochodzi wyłącznie z "
        "rozstrzygniętych identyfikatorów rzeczywistych wierszy dialogowych; nie jest dowodem "
        "rozstawienia jednostek na mapie.", "",
        "---", "",
    ]
    deployment_path = output_dir / "srwz_mission_deployments.md"
    deployment_path.write_text(
        "\n".join(deployment_header + deployment_sections).rstrip() + "\n",
        encoding="utf-8", newline="\n",
    )
    output_files.append(deployment_path)

    readme = output_dir / "README.md"
    readme.write_text(f'''# Czytanki SRW Z — zwrotka {return_label}

Wydanie częściowe z istniejących polskich wpisów zwrotki `Z_PL{return_label}.zip`.
Fabuła jest w plikach `srwz_episode_*_PL.md`;
rozmieszczenie/obsada jest osobno w `srwz_mission_deployments.md`.

- Wypełnione wpisy scen: **{stats['filled']}**; dziedziczone powtórzenia: **{stats['inherited']}**.
- Planowane i wyrenderowane wypowiedzi (prowizorycznie): **{stats['rendered_lines']}**.
- Nieprzetłumaczone wpisy pozostają pominięte: **{stats['untranslated']}**; odrzucone walidacją: **{stats['rejected']}**.
- Sceny bez wypełnionego wpisu PL pominięto: **{len(skipped_scenes)}**.
- Nie dodano angielskiego fallbacku, japońskiego fallbacku ani nowego tłumaczenia literackiego.
- Identyfikatory mówców wymagają rzeczywistych adresów `(rec, off)` oraz jawnie zatwierdzonych
  powiązań komend STAGE i łańcucha COMPDATA → ZKN. Surowe skany wskaźników nie wystarczają.
  Nierozstrzygnięte etykiety pozostają `???`; konfliktowy token `$n` nie jest zgadywany.
- Rozmieszczenie bojowe nie jest odtworzone, ponieważ zwrotka nie zawiera presetów ani rekordów Entry.

Odtworzenie z repozytorium (pliki gry pozostają po stronie właściciela):

```sh
python3 srw-z-translation/tools/build_pl1_reading.py \\
  --return-dir srw-z-translation/translations/pl1/PL \\
  --output-dir srw-z-translation/local/reading/pl1 \\
  --stage /sciezka/do/stage.bin --compdata /sciezka/do/compdata.bn \\
  --zkn-char /sciezka/do/MtVZknPt.bin \\
  --plan srw-z-translation/translations/pl1/patch-plan.json
```

To nie jest patch gry ani test uruchomienia w PCSX2. Artefakt jest prowizoryczny
i nie stanowi akceptacji tłumaczenia.
''', encoding="utf-8", newline="\n")
    output_files.append(readme)

    receipt = {
        "format": 1,
        "project": "SRW Z",
        "return": return_label,
        "source_return_sha256": source_return_sha256,
        "source_stage_sha256": sha256(stage.stage_path),
        "source_compdata_sha256": sha256(compdata_path) if compdata_path else None,
        "source_zkn_char_sha256": sha256(zkn_char_path) if zkn_char_path else None,
        "stats": dict(stats),
        "skipped_scenes": skipped_scenes,
        "unresolved_names": dict(unresolved),
        "unresolved_reasons": dict(unresolved_reasons),
        "unresolved_rows": unresolved_rows,
        "quarantine": quarantine,
        "files": [{"path": p.name, "sha256": sha256(p), "size_bytes": p.stat().st_size} for p in output_files],
        "deployment": "separate; combat presets/Entry data absent from the return; cast from resolved rows only",
        "resolver": "actual (rec, off) source ordinal + validated STAGE speaker ID + COMPDATA +96 CHAR + exact owner/alias dictionary",
        "speaker_link_validation": (
            "validated_links_supplied" if stage.has_validated_links
            else "unvalidated_aligned_candidates_are_not_used"
        ),
        "independent_runtime_validation": False,
        "owner_reported_game_test": False,
        # The owner authorized this non-ISO handoff in the repository.  This
        # field describes handoff inclusion, not acceptance or runtime testing.
        "provisional_artifacts_distributed": True,
        "provisional_artifacts_accepted": False,
    }
    receipt_path = output_dir / "receipt.json"
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    output_files.append(receipt_path)
    manifest = {"files": [{"path": p.name, "sha256": sha256(p), "size_bytes": p.stat().st_size} for p in output_files]}
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    output_files.append(manifest_path)
    return {"stats": dict(stats), "files": output_files, "receipt": receipt,
            "rendered": [_result_row(item) for item in rendered]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--return-dir", type=Path, default=PROJECT / "translations" / "pl1" / "PL")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--return-label", default="PL1")
    parser.add_argument("--source-sha", default=SOURCE_RETURN_SHA256)
    data = PROJECT / "local" / "inputs" / "data"
    parser.add_argument("--stage", type=Path, default=data / "stage.bin")
    parser.add_argument("--compdata", type=Path, default=data / "compdata.bn")
    parser.add_argument("--zkn-char", type=Path, default=data / "MtVZknPt.bin")
    parser.add_argument("--chronology", type=Path, default=PROJECT / "docs" / "CHRONOLOGIA_Z.md")
    parser.add_argument("--links", type=Path,
                        help="validated STAGE command-stream link file (rec:off -> [[ptr,…,id]])")
    parser.add_argument("--plan", type=Path, help="optional patch plan to cross-check every rendered row")
    args = parser.parse_args()
    result = build(
        args.return_dir, args.output_dir, stage_path=args.stage,
        compdata_path=args.compdata, zkn_char_path=args.zkn_char,
        chronology_path=args.chronology, plan_path=args.plan,
        return_label=args.return_label, source_return_sha256=args.source_sha,
        links_path=args.links,
    )
    print(json.dumps(result["stats"], ensure_ascii=False, sort_keys=True))
    print(f"local reading edition: {args.output_dir} (no ZIP created)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
