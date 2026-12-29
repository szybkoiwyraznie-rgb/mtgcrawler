"""Explicit metadata, review sheets and coverage ledgers for SRW Z textures.

No function in this module infers a mech/portrait label or a runtime CLUT from
pixels, filenames, duplicate colours or raw magic. Those associations must be
written by the operator in JSON and remain candidates until runtime evidence
exists. This module deliberately contains no game data.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

_CATEGORY_NAME = re.compile(r"^[A-Za-z0-9_.-]+$")
_PERMUTATIONS = {
    "none", "tested-256", "pcsx2-t32i4", "pcsx2-t16i4", "pcsx2-t16i8",
}


def integer(value: Any) -> int:
    """Read a decimal or ``0x``-prefixed JSON integer."""

    if isinstance(value, bool):
        raise ValueError("boolean is not an integer")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return int(value, 0)
    raise ValueError(f"expected an integer or integer string, got {value!r}")


def picture_key(source: str, view: str, offset: Any, picture: Any = 0) -> tuple[str, str, int, int]:
    return (str(source), str(view), integer(offset), integer(picture))


def _entries(raw: Any, kind: str) -> list[dict]:
    if isinstance(raw, list):
        return raw
    if not isinstance(raw, dict):
        raise ValueError(f"{kind} JSON must be an object or a list")
    names = (kind, "entries")
    if kind == "associations":
        names += ("palette_associations",)
    for name in names:
        if name in raw and isinstance(raw[name], list):
            return raw[name]
    if kind == "categories" and isinstance(raw.get("categories"), dict):
        return _entries(raw["categories"], kind)
    # Compact category map: {"KvMData.bin": {"0x1dbc30": "mech"}}.
    # It is accepted only for categories; palette associations need both
    # endpoints and therefore must use the explicit list schema.
    if kind == "categories" and raw and all(isinstance(v, dict) for v in raw.values()):
        result = []
        for source, values in raw.items():
            for offset, category in values.items():
                result.append({"source": source, "tim2_offset": offset, "category": category})
        return result
    raise ValueError(f"{kind} JSON has no {kind!r}/entries list")


def _category_reference(entry: dict) -> tuple[tuple[str, str, int, int], str]:
    if not isinstance(entry, dict) or not {"source", "tim2_offset", "category"} <= entry.keys():
        raise ValueError("each category entry needs source, tim2_offset and category")
    view = str(entry.get("view", "*"))
    picture = integer(entry.get("picture", -1))
    if not view or picture < -1:
        raise ValueError("category view must be nonempty and picture must be -1 or nonnegative")
    key = picture_key(entry["source"], view, entry["tim2_offset"], picture)
    category = str(entry["category"])
    if not _CATEGORY_NAME.fullmatch(category):
        raise ValueError(f"invalid category name: {category!r}")
    return key, category


def load_category_map(path: str | Path | None) -> dict[tuple[str, str, int, int], str]:
    """Load an operator-curated category map.

    Preferred schema::

      {"categories": [{"source": "a.bin", "view": "raw",
        "tim2_offset": "0x20", "picture": 1, "category": "mech"}]}

    ``view="*"`` and ``picture=-1`` are explicit wildcards. Omitting either
    has the same meaning; an omitted picture is a wildcard, not picture zero.
    """

    if path is None:
        return {}
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    result: dict[tuple[str, str, int, int], str] = {}
    for entry in _entries(raw, "categories"):
        key, category = _category_reference(entry)
        if key in result and result[key] != category:
            raise ValueError(f"conflicting categories for {key}")
        result[key] = category
    return result


def _lookup(mapping: dict, source: str, view: str, offset: int, picture: int):
    # Specific picture/view first, then the two wildcard levels. No pixel or
    # filename heuristic is involved in selecting a metadata entry.
    for key in (
        picture_key(source, view, offset, picture),
        picture_key(source, "*", offset, picture),
        picture_key(source, view, offset, -1),
        picture_key(source, "*", offset, -1),
    ):
        if key in mapping:
            return mapping[key]
    return None


def category_for(mapping: dict[tuple[str, str, int, int], str], source: str,
                 view: str, offset: int, picture: int) -> str:
    """Return an exact/wildcard category or ``unclassified``."""

    value = _lookup(mapping, source, view, offset, picture)
    return "unclassified" if value is None else value


def _reference(raw: Any, label: str, *, image: bool = False) -> dict:
    if not isinstance(raw, dict):
        raise ValueError(f"{label} reference must be an object")
    if not {"source", "tim2_offset"} <= raw.keys():
        raise ValueError(f"{label} reference needs source and tim2_offset")
    # An image entry without a picture denotes the whole TIM2 record. A CLUT
    # endpoint, in contrast, must identify one picture (picture zero by
    # default), so it cannot accidentally select several palettes.
    view = str(raw.get("view", "*" if image else "raw"))
    picture = integer(raw.get("picture", -1 if image else 0))
    if not view or picture < -1 or (not image and (view == "*" or picture == -1)):
        raise ValueError(f"{label} reference must identify one view and picture")
    return {
        "source": str(raw["source"]),
        "view": view,
        "tim2_offset": integer(raw["tim2_offset"]),
        "picture": picture,
    }


def load_palette_associations(path: str | Path | None) -> dict[tuple[str, str, int, int], list[dict]]:
    """Load explicit image→CLUT associations without guessing runtime state.

    Preferred schema::

      {"associations": [{
        "image": {"source": "a.bin", "view": "raw",
                  "tim2_offset": "0x20", "picture": 1},
        "palette": {"source": "b.bin", "view": "raw",
                    "tim2_offset": "0x40", "picture": 0},
        "unit": 0, "entries": 16, "permutation": "none"
      }]}

    Image references may use ``view="*"`` and ``picture=-1`` as wildcards;
    omitting them has that meaning. ``palette`` must identify one exact view
    and picture. ``entries`` is optional; when omitted it is derived from the
    image PSM and remains an explicit candidate choice, never runtime proof.
    """

    if path is None:
        return {}
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    result: dict[tuple[str, str, int, int], list[dict]] = {}
    for entry in _entries(raw, "associations"):
        if not isinstance(entry, dict) or "image" not in entry or not ({"palette", "clut"} & entry.keys()):
            raise ValueError("each palette association needs image and palette (or clut) references")
        image = _reference(entry["image"], "image", image=True)
        palette = _reference(entry.get("palette", entry.get("clut")), "palette")
        unit = integer(entry.get("unit", 0))
        entries = integer(entry["entries"]) if "entries" in entry else None
        permutation = entry.get("permutation", "none")
        if unit < 0 or (entries is not None and entries not in (16, 32, 256)):
            raise ValueError(f"invalid palette unit/entries: {unit}/{entries}")
        if permutation not in _PERMUTATIONS:
            raise ValueError(f"unsupported palette permutation: {permutation}")
        association = {"palette": palette, "unit": unit, "entries": entries,
                       "permutation": permutation}
        key = picture_key(image["source"], image["view"], image["tim2_offset"], image["picture"])
        result.setdefault(key, []).append(association)
    return result


def associations_for(mapping: dict[tuple[str, str, int, int], list[dict]], source: str,
                     view: str, offset: int, picture: int) -> list[dict] | None:
    """Return explicit associations, or ``None`` when none were supplied."""

    return _lookup(mapping, source, view, offset, picture)


def _candidate_records(records: Iterable[dict]) -> Iterable[dict]:
    """Accept flat candidate records or already grouped picture ledgers."""

    for record in records:
        candidates = record.get("candidates")
        if isinstance(candidates, list) and candidates and all(
            isinstance(item, dict) and "original" in item for item in candidates
        ):
            for candidate in candidates:
                yield {**record, **candidate}
        else:
            yield record


def make_contact_sheet(records: Iterable[dict], output_root: str | Path,
                       destination: str | Path, *, limit: int = 24,
                       category: str | None = None) -> dict:
    """Write a labelled PNG contact sheet from decoded original PNGs."""

    from PIL import Image, ImageDraw

    if limit < 1:
        raise ValueError("contact-sheet limit must be positive")
    root = Path(output_root)
    selected = []
    for record in _candidate_records(records):
        if record.get("status") != "decoded" or not record.get("original"):
            continue
        if category is not None and record.get("category", "unclassified") != category:
            continue
        selected.append(record)
        if len(selected) >= limit:
            break
    if not selected:
        raise ValueError("no decoded records match the contact-sheet selection")
    cell_w, cell_h, cols = 300, 330, 4
    rows = (len(selected) + cols - 1) // cols
    canvas = Image.new("RGB", (cell_w * cols, cell_h * rows), (30, 30, 30))
    draw = ImageDraw.Draw(canvas)
    included = []
    for index, record in enumerate(selected):
        path = root / record["original"]
        with Image.open(path) as source:
            image = source.convert("RGBA")
            image.thumbnail((cell_w - 12, cell_h - 58))
            x = (index % cols) * cell_w + 6
            y = (index // cols) * cell_h + 6
            canvas.paste(image, (x, y), image)
        candidate = record.get("candidate_id", "unknown-candidate")
        label = f"{record.get('category', 'unclassified')} | {candidate}"
        draw.text(((index % cols) * cell_w + 6,
                   (index // cols) * cell_h + cell_h - 48), label[:52], fill="white")
        included.append({"candidate_id": candidate,
                         "category": record.get("category", "unclassified"),
                         "original": record["original"]})
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(destination, format="PNG")
    try:
        shown = destination.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        shown = str(destination)
    return {"file": shown, "records": included,
            "note": "source-resolution decoded candidates; not runtime validation"}


def _normalise_picture_ledger(picture_ledger: list[dict]) -> list[dict]:
    """Group flat candidate records when a caller did not supply a ledger."""

    if not picture_ledger:
        return []
    if any("candidate_id" not in entry for entry in picture_ledger):
        result = []
        for entry in picture_ledger:
            item = dict(entry)
            item.setdefault("candidates", [])
            item.setdefault("rejections", [])
            item.setdefault("status", "not_processed")
            result.append(item)
        return result

    groups: dict[tuple, list[dict]] = {}
    order: list[tuple] = []
    for record in picture_ledger:
        key = (record.get("source"), record.get("view"), record.get("tim2_offset"),
               record.get("picture", record.get("pic_index")))
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(record)
    result = []
    for key in order:
        records = groups[key]
        first = records[0]
        decoded = [record for record in records if record.get("status") == "decoded"]
        unresolved = [record for record in records if record.get("status") == "unresolved"]
        item = {field: first.get(field) for field in (
            "source", "view", "container_offset", "tim2_offset", "picture", "psm",
            "dimensions", "mip", "category",
        )}
        item["status"] = "decoded" if decoded else "unresolved" if unresolved else "not_processed"
        item["reason"] = None if decoded else (unresolved[0].get("reason") if unresolved else None)
        item["candidates"] = [
            {"candidate_id": record.get("candidate_id"), "status": record.get("status")}
            for record in records
        ]
        item["rejections"] = [
            rejection for record in records for rejection in record.get("rejections", [])
        ]
        result.append(item)
    return result


def coverage_report(file_reports: list[dict], picture_ledger: list[dict],
                    errors: list[dict], *, discovered: int | None = None,
                    processed: int | None = None, out_of_scope: int | None = None,
                    skipped_limit: int | None = None, truncated: bool = False,
                    scale_failures: int = 0, dry_run: bool = False) -> dict:
    """Build a per-file/per-picture structural coverage and reject ledger.

    ``complete`` always refers to the whole requested semantic/runtime task and
    is therefore false for a structural scan. ``scan_complete`` describes only
    whether every discovered input was traversed without a discovery/read error;
    it does not imply that every texture was decoded or categorized.
    ``processing_complete`` describes only whether all discovered pictures were
    attempted; unresolved pictures can still make that count complete.
    """

    pictures = _normalise_picture_ledger(picture_ledger)
    discovered_count = len(pictures) if discovered is None else int(discovered)
    status_counts = Counter(entry.get("status", "not_processed") for entry in pictures)
    decoded_count = status_counts["decoded"]
    unresolved_count = status_counts["unresolved"]
    not_processed_count = sum(status_counts[name] for name in ("not_processed", "pending"))
    if processed is None:
        processed_count = decoded_count + unresolved_count
    else:
        processed_count = int(processed)
    if out_of_scope is None:
        out_of_scope_count = status_counts["out_of_scope"]
    else:
        out_of_scope_count = int(out_of_scope)
    if skipped_limit is None:
        skipped_limit_count = status_counts["skipped_limit"]
    else:
        skipped_limit_count = int(skipped_limit)

    def new_source(source: str) -> dict:
        return {
            "source": source, "sha256": None, "bytes": None,
            "raw_pictures": 0, "banlz_views": 0, "banlz_pictures": 0,
            "discovered_pictures": 0, "decoded_pictures": 0,
            "unresolved_pictures": 0, "out_of_scope_pictures": 0,
            "skipped_limit_pictures": 0, "not_processed_pictures": 0,
            "decoded_candidates": 0, "rejected_candidates": 0, "errors": [],
        }

    by_source: dict[str, dict] = {}
    for file in file_reports:
        source = file["source"]
        item = by_source.setdefault(source, new_source(source))
        item.update({key: file.get(key, item[key]) for key in
                     ("sha256", "bytes", "raw_pictures", "banlz_views", "banlz_pictures")})
        item["errors"].extend(file.get("errors", []))
    for error in errors:
        source = error.get("source", "<unknown>")
        by_source.setdefault(source, new_source(source))["errors"].append(error)
    for entry in pictures:
        item = by_source.setdefault(entry.get("source", "<unknown>"), new_source(entry.get("source", "<unknown>")))
        item["discovered_pictures"] += 1
        status = entry.get("status")
        if status == "decoded":
            item["decoded_pictures"] += 1
        elif status == "unresolved":
            item["unresolved_pictures"] += 1
        elif status == "out_of_scope":
            item["out_of_scope_pictures"] += 1
        elif status == "skipped_limit":
            item["skipped_limit_pictures"] += 1
        else:
            item["not_processed_pictures"] += 1
        item["decoded_candidates"] += sum(
            candidate.get("status") == "decoded" for candidate in entry.get("candidates", [])
        )
        item["rejected_candidates"] += len(entry.get("rejections", []))

    categories: dict[str, Counter] = {}
    unresolved_reasons: Counter = Counter()
    reject_reasons: Counter = Counter()
    for entry in pictures:
        category = entry.get("category", "unclassified")
        status = entry.get("status", "not_processed")
        categories.setdefault(category, Counter())[status] += 1
        if status == "unresolved" and entry.get("reason"):
            unresolved_reasons[entry["reason"]] += 1
        for rejection in entry.get("rejections", []):
            reject_reasons[rejection.get("reason", "unspecified")] += 1

    decoded_candidates = sum(
        candidate.get("status") == "decoded"
        for entry in pictures for candidate in entry.get("candidates", [])
    )
    rejected_candidates = sum(len(entry.get("rejections", [])) for entry in pictures)
    processing_complete = (
        not truncated and not dry_run and not skipped_limit_count and not not_processed_count
        and processed_count + out_of_scope_count == discovered_count
        and len(pictures) == discovered_count
    )
    return {
        "schema": 1,
        "status": "structural coverage and reject ledger; semantic/runtime completeness not established",
        "complete": False,
        "semantic_complete": False,
        "runtime_validated": False,
        "scan_complete": not errors and not truncated and len(pictures) == discovered_count,
        "processing_complete": processing_complete,
        "discovered_pictures": discovered_count,
        "processed_pictures": processed_count,
        "decoded_pictures": decoded_count,
        "unresolved_pictures": unresolved_count,
        "not_processed_pictures": not_processed_count,
        "out_of_scope_pictures": out_of_scope_count,
        "skipped_limit_pictures": skipped_limit_count,
        "decoded_candidates": decoded_candidates,
        "rejected_candidates": rejected_candidates,
        "rejected_variants": rejected_candidates,
        "scale_failures": scale_failures,
        "files_read": len(file_reports),
        "files_with_errors": sum(bool(item["errors"]) for item in by_source.values()),
        "sources": sorted(by_source.values(), key=lambda item: item["source"]),
        "categories": {key: dict(value) for key, value in sorted(categories.items())},
        "unresolved_reasons": dict(unresolved_reasons.most_common()),
        "reject_reasons": dict(reject_reasons.most_common()),
        "pictures": pictures,
        "errors": errors,
        "notes": [
            "Counts describe structural TIM2 views and candidate variants, not unique runtime textures.",
            "A zero count in one view is not proof of absence in another container or runtime region.",
            "Mech/portrait labels come only from an explicit operator-curated category map.",
            "A decoded picture may still have rejected palette/scale variants; see reject_reasons.",
            "No ISO, runtime GS state or PCSX2 replacement behavior is validated by this ledger.",
        ],
    }
