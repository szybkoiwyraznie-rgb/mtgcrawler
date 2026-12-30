#!/usr/bin/env python3
"""Bind the byte-preserved SRW Z PL1 return to virgin STAGE.BIN rows.

Each element is bound by its source-row ordinal in the scene record and then
verified against the actual original speaker/body at that ``(rec, off)``.
No text-only or first-unused-row fallback is allowed.  The package's repeat
annotations are not trusted as numeric links: element numbers restart in some
scenes.  Instead, a repeat inherits only when the same file has exactly one
filled PL value for the same (label, speaker, normalized JP) key.  Conflicts
and unresolved repeats are quarantined instead of being guessed.

The output plan contains Polish text and structural row addresses only.  It
does not contain Japanese dialogue or speaker names, so the owner-side kit
does not need to redistribute the original script.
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
sys.path.insert(0, str(PROJECT / "vendor" / "retro-trans" / "tools"))
import apply_pl_translation as apt  # noqa: E402
from pl1_resolver import SourceBindingError, StageRows  # noqa: E402

SCENE_HEADING = re.compile(r"(?m)^## Scena (\d+)/(\d+) — ([^\n]+)$")
ENTRY_HEADING = re.compile(r"(?m)^(\d+)\. \[([^\]]+)\](?:[ \t]+(.*))?$")
PL_MARKER = re.compile(r"(?m)^\s*PL:")
REPEAT_MARKER = re.compile(r"\(powtórzenie elementu\s+\d+\s+")


def scene_records(chronology: Path) -> dict[str, int]:
    """Read the verified scene-file -> STAGE record table."""
    result: dict[str, int] = {"rec0": 0}
    for line in chronology.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 4 and re.fullmatch(r"rec\d+", cells[2]) and cells[3].endswith(".bin"):
            name = cells[3]
            previous = result.get(name)
            record = int(cells[2][3:])
            if previous is not None and previous != record:
                raise ValueError(f"conflicting record mapping for {name}")
            result[name] = record
    return result


def scene_blocks(text: str):
    headings = list(SCENE_HEADING.finditer(text))
    for index, heading in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        yield heading, text[heading.start():end]


def entry_segments(block: str):
    headings = list(ENTRY_HEADING.finditer(block))
    for index, heading in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(block)
        yield heading, block[heading.start():end]


def scene_metadata(block: str) -> dict[str, str]:
    metadata: dict[str, str] = {}
    for line in block.splitlines():
        match = re.match(r"- ([^:]+):\s*(.*)$", line)
        if match:
            metadata[match.group(1)] = match.group(2).strip()
    return metadata


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("cp932")).hexdigest()


def entry_key(entry: dict) -> tuple[str, str, str]:
    return (
        entry.get("label") or "",
        entry.get("speaker") or "",
        apt.normalize_text(entry.get("jp_body", "")),
    )


def parse_and_inherit(markdown: Path, records: dict[str, int]) -> tuple[list[dict], list[dict]]:
    """Parse one scene Markdown file and resolve only safe repeat inheritance.

    Returns scene dictionaries and quarantine records.  A scene's element
    number is not a file-wide key (the package restarts numbering), so the
    inheritance key is the actual source identity, not the printed number.
    """
    text = markdown.read_text(encoding="utf-8-sig")
    parsed_scenes: list[dict] = []
    quarantine: list[dict] = []
    for heading, block in scene_blocks(text):
        source_name = heading.group(3)
        record = records.get(source_name)
        scene_number = int(heading.group(1))
        if record is None:
            quarantine.append({
                "file": markdown.name, "scene": scene_number,
                "reason": f"scene file {source_name} is absent from the verified chronology",
            })
            continue
        entries = []
        for entry_heading, segment in entry_segments(block):
            entries_parsed = apt.parse_md_pl(segment)
            if len(entries_parsed) != 1:
                raise ValueError(
                    f"{markdown.name} scene {scene_number} element "
                    f"{entry_heading.group(1)}: expected one entry, got {len(entries_parsed)}"
                )
            entry = entries_parsed[0]
            entry.update({
                "label": entry_heading.group(2),
                "element": int(entry_heading.group(1)),
                "segment": segment,
                "has_pl": PL_MARKER.search(segment) is not None,
                "repeat": REPEAT_MARKER.search(segment) is not None,
                "scene": scene_number,
                "record": record,
                "source_file": source_name,
                "inherited": False,
                "conflict": False,
            })
            entries.append(entry)
        parsed_scenes.append({
            "heading": heading, "block": block, "record": record,
            "scene": scene_number, "source_name": source_name,
            "metadata": scene_metadata(block), "entries": entries,
        })

    # Collect explicit translations across the whole file, because repeat
    # annotations can refer to an earlier scene whose numbering was reused.
    values: dict[tuple[str, str, str], set[str]] = collections.defaultdict(set)
    origins: dict[tuple[str, str, str], list[dict]] = collections.defaultdict(list)
    for scene in parsed_scenes:
        for entry in scene["entries"]:
            if entry.get("pl"):
                key = entry_key(entry)
                values[key].add(entry["pl"].strip())
                origins[key].append(entry)
    conflict_keys = {key for key, items in values.items() if len(items) > 1}

    for scene in parsed_scenes:
        for entry in scene["entries"]:
            key = entry_key(entry)
            if key in conflict_keys:
                entry["conflict"] = True
                quarantine.append({
                    "file": markdown.name, "scene": scene["scene"],
                    "element": entry["element"], "record": scene["record"],
                    "reason": "same source key has conflicting filled PL values; no automatic choice",
                    "jp": entry.get("jp_body", ""), "pl": entry.get("pl") or "",
                })
                continue
            if not entry.get("pl") and entry["repeat"]:
                if len(values.get(key, set())) == 1:
                    entry["pl"] = next(iter(values[key]))
                    entry["inherited"] = True
                    entry["inheritance_origins"] = [
                        {"scene": origin["scene"], "element": origin["element"]}
                        for origin in origins[key]
                    ]
                else:
                    quarantine.append({
                        "file": markdown.name, "scene": scene["scene"],
                        "element": entry["element"], "record": scene["record"],
                        "reason": "repeat has no unique filled PL source in this file",
                        "jp": entry.get("jp_body", ""), "pl": "",
                    })
    return parsed_scenes, quarantine


def build(stage: Path, return_dir: Path, chronology: Path) -> tuple[dict, dict]:
    # The ordinal is only a candidate address.  row_for_entry verifies the
    # original speaker and normalized body before it is accepted.
    source = StageRows(stage)
    records = scene_records(chronology)
    used: set[tuple[int, int]] = set()
    plan_rows: list[dict] = []
    quarantine: list[dict] = []
    scenes: list[dict] = []
    totals = collections.Counter()

    for markdown in sorted(return_dir.glob("*.md")):
        parsed_scenes, file_quarantine = parse_and_inherit(markdown, records)
        quarantine.extend(file_quarantine)
        for parsed in parsed_scenes:
            scene_number = parsed["scene"]
            record = parsed["record"]
            metadata = parsed["metadata"]
            scene = {
                "scene": scene_number,
                "record": record,
                "source_file": parsed["source_name"],
                "route": metadata.get("trasa", ""),
                "entries": 0, "filled": 0, "inherited": 0, "empty": 0,
                "missing_pl": 0, "planned": 0, "rejected": 0,
            }
            for entry in parsed["entries"]:
                element = entry["element"]
                scene["entries"] += 1
                totals["entries"] += 1
                explicit_filled = bool(entry.get("pl")) and not entry["inherited"]
                if explicit_filled:
                    scene["filled"] += 1
                    totals["filled"] += 1
                elif entry["inherited"]:
                    scene["inherited"] += 1
                    totals["inherited"] += 1
                elif entry["has_pl"]:
                    scene["empty"] += 1
                    totals["empty"] += 1
                else:
                    scene["missing_pl"] += 1
                    totals["missing_pl"] += 1

                try:
                    row = source.row_for_entry(entry, record)
                except SourceBindingError as exc:
                    quarantine.append({
                        "file": markdown.name, "scene": scene_number,
                        "element": element, "record": record,
                        "reason": str(exc),
                        "jp": entry.get("jp_body", ""), "pl": entry.get("pl") or "",
                    })
                    scene["rejected"] += 1
                    totals["unmatched"] += 1
                    continue
                # Every entry, including an empty one, consumes its exact
                # source occurrence.  A duplicate address is never rebound by
                # another Japanese string.
                address = (row["rec"], row["off"])
                if address in used:
                    quarantine.append({
                        "file": markdown.name, "scene": scene_number,
                        "element": element, "record": record, "off": row["off"],
                        "reason": "duplicate source-row address",
                        "jp": entry.get("jp_body", ""), "pl": entry.get("pl") or "",
                    })
                    scene["rejected"] += 1
                    totals["unmatched"] += 1
                    continue
                used.add(address)
                if entry["conflict"]:
                    scene["rejected"] += 1
                    totals["rejected"] += 1
                    continue
                if not entry.get("pl"):
                    # Empty PL fields and unresolved repeats remain untouched.
                    continue
                row_speaker, row_body = apt.split_speaker_body(row["text"])
                new_text, reason = apt.build_row_text(
                    row_speaker, row_body, entry["pl"], row["slot"]
                )
                if new_text is None:
                    scene["rejected"] += 1
                    totals["rejected"] += 1
                    quarantine.append({
                        "file": markdown.name, "scene": scene_number,
                        "element": element, "record": record, "off": row["off"],
                        "reason": reason, "jp": entry.get("jp_body", ""),
                        "pl": entry["pl"],
                    })
                    continue
                plan_row = {
                    "rec": row["rec"], "off": row["off"], "slot": row["slot"],
                    "pl": entry["pl"].strip(),
                    "source_sha256": sha256_text(row["text"]),
                    "file": markdown.name, "scene": scene_number, "element": element,
                }
                if entry["inherited"]:
                    plan_row["inherited"] = True
                    plan_row["inheritance_origins"] = entry["inheritance_origins"]
                plan_rows.append(plan_row)
                scene["planned"] += 1
                totals["planned"] += 1
            scenes.append(scene)

    targets: dict[tuple[int, int], list[dict]] = collections.defaultdict(list)
    for row in plan_rows:
        targets[(row["rec"], row["off"])].append(row)
    conflicts = [key for key, rows in targets.items() if len({row["pl"] for row in rows}) > 1]
    if conflicts:
        raise ValueError(f"conflicting translations for target rows: {conflicts[:5]}")
    if len(targets) != len(plan_rows):
        raise ValueError("a target row was bound more than once")

    stage_bytes = stage.read_bytes()
    plan = {
        "format": 1,
        "project": "SRW Z",
        "return": "PL1",
        "source": {
            "stage_path": "DATA/STAGE.BIN",
            "stage_size_bytes": len(stage_bytes),
            "stage_sha256": hashlib.sha256(stage_bytes).hexdigest(),
            "layout": {
                "stage_lba": 1651029, "stage_size_bytes": 3910128,
                "elf_lba": 455, "elf_size_bytes": 3471624, "sector_bytes": 2048,
            },
        },
        "stats": dict(totals),
        "scenes": scenes,
        "rows": plan_rows,
        "quarantine": [
            {key: value for key, value in item.items()
             if key not in ("jp", "pl", "inheritance_origins")}
            for item in quarantine
        ],
    }
    report = {
        "format": 1,
        "project": "SRW Z",
        "return": "PL1",
        "source_stage_sha256": plan["source"]["stage_sha256"],
        "stats": dict(totals),
        "scenes": scenes,
        "quarantine": quarantine,
        "notes": [
            "The return is partial; empty PL fields remain unchanged.",
            "Repeat inheritance requires one unique filled PL value for the same source key in the file.",
            "Each element uses its source-row ordinal and is verified against the actual speaker/body at rec/off.",
            "No text-only or first-unused-row fallback is used; duplicate addresses are quarantined.",
            "No runtime validation is claimed.",
        ],
    }
    return plan, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--return-dir", type=Path, default=PROJECT / "translations" / "pl1" / "PL" / "sceny")
    parser.add_argument("--chronology", type=Path, default=PROJECT / "docs" / "CHRONOLOGIA_Z.md")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    plan, report = build(args.stage, args.return_dir, args.chronology)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(plan["stats"], ensure_ascii=False, sort_keys=True))
    print(f"plan rows: {len(plan['rows'])}; quarantine: {len(plan['quarantine'])}")
    print(f"wrote {args.output} and {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
