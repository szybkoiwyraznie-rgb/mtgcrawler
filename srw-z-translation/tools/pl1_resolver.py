#!/usr/bin/env python3
"""Strict, address-based source and speaker resolution for SRW Z PL1.

The translator package numbers elements by the ordinal of the source row in
its STAGE record.  That ordinal is useful only after checking the actual row:
this module binds ``element`` to ``(rec, off)`` and verifies the original
speaker and body before any translation is used.

Speaker names are a separate problem.  A STAGE dialogue command may point to a
text row and carry a COMPDATA speaker-record ID immediately before that
pointer, but an aligned scan alone does not prove that layout.  The resolver
therefore accepts only explicitly validated command links.  COMPDATA record
``+96`` is then treated as the ZKN CHAR index, with the visible name checked
against the identity; a scene's participant list is never used to guess an
alias.  In particular, サラ and レイ can identify different people; a proven
speaker-record ID is what selects the owner.

No game binary is written by this module.  It is shared by the plan builder
and the reading-edition builder so both make the same binding decisions.
"""
from __future__ import annotations

from collections import defaultdict
import re
import struct
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
VENDOR = TOOLS.parent / "vendor" / "retro-trans" / "tools"
for _path in (TOOLS, VENDOR):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import apply_pl_translation as apt  # noqa: E402
import banlz  # noqa: E402
import compdata_index as cdi  # noqa: E402


COMPDATA_TABLE_OFFSET = 0x2160
COMPDATA_RECORD_SIZE = 176
COMPDATA_RECORD_COUNT = 933
CHAR_UNKNOWN = 0xFFFF
PLACEHOLDERS = {"", "－－－", "---", "???", "？？？"}
DYNAMIC_SPEAKERS = {"$n"}
UNKNOWN_SPEAKERS = {"？？？"}


class SourceBindingError(ValueError):
    """The package ordinal does not identify the claimed source row."""


class UnvalidatedSpeakerLinks(ValueError):
    """Aligned pointer candidates are not proof of dialogue ownership."""


class StageRows:
    """Virgin STAGE rows plus optional, explicitly validated command links.

    Raw aligned pointer candidates remain available only through
    ``candidate_links_for`` for diagnostics.  ``row_for_entry`` is deliberately independent of speaker-name matching.
    The package generator enumerates every extracted row, including rows it
    later skips, so ``element - 1`` indexes this ordered list.  The source
    speaker/body check makes that assumption fail closed.
    """

    def __init__(self, stage_path: Path, with_links: bool = False, *,
                 validated_links: dict[int, dict[int, list[tuple[int, int]]]] | None = None):
        self.stage_path = Path(stage_path)
        self.rows = apt.extract_all_rows(self.stage_path)
        self.by_record: dict[int, list[dict]] = defaultdict(list)
        for row in self.rows:
            self.by_record[row["rec"]].append(row)
        for rows in self.by_record.values():
            rows.sort(key=lambda row: row["off"])
        self._items = None
        # ``_links`` is only the raw aligned-scan diagnostic cache.  It must
        # never be consumed as speaker ownership without separate validation.
        self._links: dict[int, dict[int, list[tuple[int, int]]]] = {}
        self._validated_links = validated_links
        self.with_links = with_links or validated_links is not None
        if self.with_links:
            self._load_items()

    def _load_items(self) -> None:
        if self._items is None:
            self._items = list(banlz.decompress_all(self.stage_path.read_bytes()))

    def row_for_entry(self, entry: dict, record: int) -> dict:
        """Return the exact source row for a package element.

        Raises :class:`SourceBindingError` rather than searching for a similar
        Japanese string.  Similar strings are not proof of row identity.
        """
        try:
            element = int(entry["element"])
        except (KeyError, TypeError, ValueError) as exc:
            raise SourceBindingError("invalid source element number") from exc
        rows = self.by_record.get(record, [])
        if element < 1 or element > len(rows):
            raise SourceBindingError(
                f"element {element} is outside record {record} "
                f"({len(rows)} source rows)"
            )
        row = rows[element - 1]
        speaker, body = apt.split_speaker_body(row["text"])
        expected_speaker = entry.get("speaker") or ""
        expected_body = apt.normalize_text(entry.get("jp_body", ""))
        actual_body = apt.normalize_text(body)
        if speaker != expected_speaker or actual_body != expected_body:
            raise SourceBindingError(
                f"record {record} element {element} source mismatch: "
                f"expected speaker={expected_speaker!r}, body={expected_body!r}; "
                f"actual speaker={speaker!r}, body={actual_body!r} "
                f"at rec={row['rec']} off={row['off']}"
            )
        return row

    def _record_links(self, record: int) -> dict[int, list[tuple[int, int]]]:
        """Return raw aligned-pointer candidates for diagnostics only.

        A pointer to an extracted row, or the word immediately before it, is
        not proof that this is a dialogue command or that the word is a speaker
        ID.  Raw records contain false positives and multiple candidate links.
        Use :meth:`candidate_links_for` for inspection, never for ownership.
        """
        if record in self._links:
            return self._links[record]
        self._load_items()
        if record >= len(self._items) or self._items[record][1] is None:
            self._links[record] = {}
            return self._links[record]
        buf = bytes(self._items[record][1])
        targets = {row["off"] for row in self.by_record.get(record, [])}
        found: dict[int, list[tuple[int, int]]] = defaultdict(list)
        # Diagnostic hypothesis only: inspect aligned row pointers and the
        # preceding word.  Neither fact proves a command or a speaker ID.
        for pointer in range(4, len(buf) - 3, 4):
            value = struct.unpack_from("<I", buf, pointer)[0]
            off = value - apt.STAGE_BASE
            if off not in targets:
                continue
            speaker_id = struct.unpack_from("<I", buf, pointer - 4)[0]
            found[off].append((pointer, speaker_id))
        self._links[record] = dict(found)
        return self._links[record]

    @property
    def has_validated_links(self) -> bool:
        """Whether ownership links were supplied explicitly by the caller."""
        return self._validated_links is not None

    def candidate_links_for(self, row: dict) -> list[tuple[int, int]]:
        """Return unvalidated aligned candidates for a diagnostic scan.

        This API is deliberately separate from :meth:`links_for`: no resolver
        or artifact builder may use these candidates as speaker identities.
        """
        if not self.with_links:
            raise RuntimeError("StageRows was created without pointer diagnostics")
        return list(self._record_links(row["rec"]).get(row["off"], []))

    def links_for(self, row: dict) -> list[tuple[int, int]]:
        """Return only explicitly validated ``(pointer, speaker ID)`` links.

        The caller must supply ``validated_links`` keyed by record and row
        offset after proving the command layout.  In particular, simply
        enabling ``with_links`` does not make an aligned scan acceptable.
        """
        if not self.with_links:
            raise RuntimeError("StageRows was created without pointer links")
        if self._validated_links is None:
            raise UnvalidatedSpeakerLinks(
                "aligned pointer candidates are not validated speaker ownership"
            )
        return list(self._validated_links.get(row["rec"], {}).get(row["off"], []))


def _field(record: bytes, start: int, end: int = 0x40) -> str | None:
    """Read one bounded CP932 field without crossing into the next field."""
    stop = record.find(b"\x00", start, end)
    if stop < 0:
        return None
    try:
        return record[start:stop].decode("cp932")
    except UnicodeDecodeError:
        return None


def load_speaker_table(path: Path) -> dict[int, dict]:
    """Load the documented 933 x 176-byte COMPDATA speaker table."""
    record, _, _ = cdi.load_compdata(Path(path))
    required = COMPDATA_TABLE_OFFSET + COMPDATA_RECORD_COUNT * COMPDATA_RECORD_SIZE
    if len(record) < required:
        raise ValueError(f"COMPDATA is too short for the speaker table: {len(record)} < {required}")
    table: dict[int, dict] = {}
    for index in range(COMPDATA_RECORD_COUNT):
        start = COMPDATA_TABLE_OFFSET + index * COMPDATA_RECORD_SIZE
        raw = record[start:start + COMPDATA_RECORD_SIZE]
        record_id = struct.unpack_from("<H", raw, 0)[0]
        if record_id != index:
            raise ValueError(
                f"COMPDATA speaker table ID mismatch at {index}: {record_id}"
            )
        table[index] = {
            "id": index,
            "given": _field(raw, 2),
            "surname": _field(raw, 0x17),
            "alias": _field(raw, 0x2E),
            "char_index": struct.unpack_from("<H", raw, 96)[0],
            "other_index": struct.unpack_from("<H", raw, 98)[0],
        }
    return table


def load_characters(path: Path) -> list[dict]:
    """Load CHAR records in their actual ZKN index order."""
    entries = cdi.load_zkn(Path(path))
    if any(entry.get("kind") != "CHAR" for entry in entries):
        raise ValueError("MtVZknPt contains a non-CHAR record")
    result = []
    for index, entry in enumerate(entries):
        fields = cdi.zkn_entry_all_fields(entry)
        result.append({
            "index": index,
            "owner": fields.get("CHFN", "").strip(),
            "alias": fields.get("CHNN", "").strip(),
            "series": fields.get("PRDC", "").strip(),
            "fields": fields,
        })
    return result


def _base_name(value: str | None) -> str:
    """Comparison-only form; never used to alter returned translation text."""
    if not value:
        return ""
    # Some Aquarion names carry a fullwidth parenthetical epithet in ZKN but
    # use the short name in STAGE/COMPDATA.  Remove that suffix for comparison
    # only.  Dictionary lookup still uses the original owner and alias keys.
    value = re.sub(r"＜[^＞]*＞", "", value)
    return value.strip()


def _variants(value: str | None) -> set[str]:
    """Exact comparison variants, including components of a full name."""
    if not value or value in PLACEHOLDERS:
        return set()
    result = {value, _base_name(value)}
    for part in value.split("・"):
        result.add(part)
        result.add(_base_name(part))
    return {item for item in result if item and item not in PLACEHOLDERS}


def _owner_forms(table: dict) -> set[str]:
    """Possible full-name spellings represented by COMPDATA name fields."""
    given = (table.get("given") or "").strip()
    surname = (table.get("surname") or "").strip()
    alias = (table.get("alias") or "").strip()
    forms = {given, surname, alias}
    if given and surname and given != surname:
        forms.add(given + "・" + surname)
        forms.add(surname + "・" + given)
    return {form for form in forms if form and form not in PLACEHOLDERS}


def _identity_key(identity: dict) -> tuple[str, str]:
    # Owner is the stable identity.  The base alias prevents an epithet's
    # markup from making two pointers to the same ZKN record look different.
    return identity["owner"], _base_name(identity.get("alias") or identity["owner"])


def _unique_translation(entries: list[dict]) -> tuple[str | None, str | None]:
    values = {entry["pl"].strip() for entry in entries if entry.get("pl", "").strip()}
    if len(values) == 1:
        return next(iter(values)), None
    if not values:
        return None, "translation_missing"
    return None, "conflicting_translation"


class NameDictionary:
    """Filled PL spellings from ``00_postacie.md``, keyed by exact owner."""

    def __init__(self, path: Path):
        # Imported lazily to keep the low-level resolver usable on its own.
        from build_pl1_plan import entry_segments

        self.full: dict[str, list[dict]] = defaultdict(list)
        self.aliases: dict[tuple[str, str], list[dict]] = defaultdict(list)
        self.scene: dict[str, list[dict]] = defaultdict(list)
        text = Path(path).read_text(encoding="utf-8-sig")
        for heading, segment in entry_segments(text):
            parsed = apt.parse_md_pl(segment)
            if len(parsed) != 1:
                continue
            entry = parsed[0]
            jp = (entry.get("jp_body") or "").strip()
            pl = (entry.get("pl") or "").strip()
            if not jp or not pl:
                continue
            label = heading.group(2)
            owner = self._metadata(segment, "postać")
            series = self._metadata(segment, "seria")
            item = {
                "jp": jp, "pl": pl, "owner": owner, "series": series,
                "label": label, "element": int(heading.group(1)),
            }
            if label == "Alias" and owner:
                self.aliases[(jp, owner)].append(item)
            elif label == "Postać":
                self.full[jp].append(item)
                if not owner and not series:
                    self.scene[jp].append(item)

    @staticmethod
    def _metadata(segment: str, name: str) -> str:
        prefix = name + ":"
        for line in segment.splitlines():
            stripped = line.strip()
            if stripped.startswith(prefix):
                return stripped[len(prefix):].strip()
        return ""

    def identity_for_owner(self, owner: str, alias: str, series: str = "") -> dict:
        return {"owner": owner, "alias": alias or owner, "series": series,
                "char_index": None, "source": "dictionary"}

    def translate(self, identity: dict, visible: str) -> tuple[str | None, str | None]:
        """Return the Polish display spelling for one exact identity.

        A normal visible name uses its owner-specific full/alias entry.  For a
        dynamic or unknown visible marker, the identity's canonical alias is
        used.  A short scene-only spelling is accepted only when it agrees
        with the owner's full/alias translation (the Aquarion short-name case).
        """
        owner = identity["owner"]
        alias = identity.get("alias") or owner
        dynamic = visible in DYNAMIC_SPEAKERS or visible in UNKNOWN_SPEAKERS
        if dynamic:
            entries = self.aliases.get((alias, owner), [])
            if not entries:
                entries = self.aliases.get((_base_name(alias), owner), [])
            if not entries and _base_name(alias) == owner:
                entries = self.full.get(owner, [])
        elif visible == owner:
            entries = self.full.get(owner, [])
        else:
            entries = self.aliases.get((visible, owner), [])
            if not entries and visible == _base_name(alias):
                entries = self.aliases.get((alias, owner), [])
                if not entries:
                    entries = self.aliases.get((_base_name(alias), owner), [])

        value, error = _unique_translation(entries)
        if value is not None:
            return value, None

        # ZKN sometimes stores an epithet only in CHNN while the scene uses a
        # short name and the return has a separate scene-only spelling.  Use
        # that spelling only if it agrees with the owner's own translation.
        short = _base_name(alias) if dynamic else visible
        scene_entries = self.scene.get(short, [])
        if scene_entries:
            scene_value, scene_error = _unique_translation(scene_entries)
            if scene_value is not None:
                reference_entries = self.full.get(owner, []) + self.aliases.get((alias, owner), [])
                reference_value, reference_error = _unique_translation(reference_entries)
                if reference_value is None or scene_value == reference_value:
                    return scene_value, None
                return None, "scene_owner_translation_conflict"
            if scene_error:
                return None, scene_error
        return None, error or "alias_missing"

    def table_lookup(self, table: dict, visible: str) -> list[dict]:
        """Resolve a COMPDATA record with no usable CHAR index.

        Exact full-name and owner-specific alias entries are allowed.  A
        scene-only entry is allowed only when the visible/table name is the
        same short name; aliases shared by several ZKN owners are not used as
        a fallback.
        """
        forms = _owner_forms(table)
        candidates: list[dict] = []
        dynamic = visible in DYNAMIC_SPEAKERS or visible in UNKNOWN_SPEAKERS
        for form in forms:
            for item in self.full.get(form, []):
                identity = self.identity_for_owner(item["jp"], item["jp"], item["series"])
                candidates.append(identity)
            alias_name = table.get("alias") or table.get("given") or ""
            for item in self.aliases.get((alias_name, form), []):
                identity = self.identity_for_owner(form, item["jp"], item["series"])
                candidates.append(identity)
        if not dynamic:
            for item in self.scene.get(visible, []):
                if visible in _owner_forms(table):
                    candidates.append(self.identity_for_owner(visible, visible, ""))
        # De-duplicate identities, retaining only one unambiguous owner.
        unique = {_identity_key(identity): identity for identity in candidates}
        if len(unique) == 1:
            return [next(iter(unique.values()))]
        return []


class SpeakerResolver:
    """Resolve STAGE speaker IDs to exact owner-specific PL spellings."""

    def __init__(self, table: dict[int, dict], characters: list[dict],
                 dictionary: NameDictionary, stage: StageRows):
        self.table = table
        self.characters = characters
        self.dictionary = dictionary
        self.stage = stage
        self._by_variant: dict[str, set[int]] = defaultdict(set)
        self._by_full: dict[str, set[int]] = defaultdict(set)
        for character in characters:
            identity = self._character_identity(character)
            for variant in _variants(identity["owner"]) | _variants(identity["alias"]):
                self._by_variant[variant].add(character["index"])
            if identity["owner"]:
                self._by_full[identity["owner"]].add(character["index"])

    @classmethod
    def from_paths(cls, compdata_path: Path, zkn_char_path: Path,
                   names_path: Path, stage: StageRows) -> "SpeakerResolver":
        return cls(load_speaker_table(compdata_path), load_characters(zkn_char_path),
                   NameDictionary(names_path), stage)

    @staticmethod
    def _character_identity(character: dict) -> dict:
        return {
            "owner": character["owner"],
            "alias": character["alias"] or character["owner"],
            "series": character["series"],
            "char_index": character["index"],
            "source": "zkn",
        }

    def _valid_ids(self, row: dict) -> list[int]:
        # StageRows.links_for returns only validated command metadata.  Raw
        # aligned candidates are available through candidate_links_for and
        # must not be used here.
        ids = {speaker_id for _, speaker_id in self.stage.links_for(row)
               if speaker_id in self.table}
        return sorted(ids)

    @staticmethod
    def _table_variants(table: dict) -> set[str]:
        result: set[str] = set()
        for key in ("given", "surname", "alias"):
            result.update(_variants(table.get(key)))
        return result

    def _identity_variants(self, identity: dict) -> set[str]:
        return _variants(identity["owner"]) | _variants(identity.get("alias"))

    def _visible_matches(self, identity: dict, visible: str) -> bool:
        if visible in DYNAMIC_SPEAKERS or visible in UNKNOWN_SPEAKERS or not visible:
            return True
        return visible in self._identity_variants(identity)

    def _table_matches(self, identity: dict, table: dict, visible: str) -> bool:
        variants = self._table_variants(table)
        if not variants:
            # A visible exact name is independent evidence; an unknown/dynamic
            # marker is not enough when COMPDATA has no usable name at all.
            return visible not in DYNAMIC_SPEAKERS and visible not in UNKNOWN_SPEAKERS and bool(visible)
        return bool(variants & self._identity_variants(identity))

    def _candidate_from_character(self, table_id: int, visible: str) -> dict:
        table = self.table[table_id]
        char_index = table["char_index"]
        if char_index >= len(self.characters):
            return self._candidate_from_table(table_id, visible)
        identity = self._character_identity(self.characters[char_index])
        if not self._table_matches(identity, table, visible):
            return {"error": "compdata_char_name_conflict", "table_id": table_id,
                    "char_index": char_index}
        if not self._visible_matches(identity, visible):
            return {"error": "visible_name_char_conflict", "table_id": table_id,
                    "char_index": char_index, "identity": identity}
        value, error = self.dictionary.translate(identity, visible)
        if error:
            return {"error": error, "table_id": table_id, "char_index": char_index,
                    "identity": identity}
        return {"display": value, "identity": identity, "table_id": table_id,
                "char_index": char_index}

    def _candidate_from_table(self, table_id: int, visible: str) -> dict:
        """Fallback for CHAR_UNKNOWN, using only exact name evidence."""
        table = self.table[table_id]
        dynamic = visible in DYNAMIC_SPEAKERS or visible in UNKNOWN_SPEAKERS
        possible: set[int] = set()
        for variant in self._table_variants(table):
            possible.update(self._by_variant.get(variant, set()))
        for form in _owner_forms(table):
            possible.update(self._by_full.get(form, set()))
        if not dynamic:
            possible.intersection_update(self._by_variant.get(visible, set()))
        candidates = []
        for index in sorted(possible):
            identity = self._character_identity(self.characters[index])
            if not self._table_matches(identity, table, visible):
                continue
            if not self._visible_matches(identity, visible):
                continue
            value, error = self.dictionary.translate(identity, visible)
            if error:
                continue
            candidates.append({"display": value, "identity": identity,
                               "table_id": table_id, "char_index": index})
        # Several ZKN records can be forms of one owner (Eureka/Talth).  They
        # collapse only when both identity and displayed spelling agree.
        collapsed = {}
        for candidate in candidates:
            key = _identity_key(candidate["identity"])
            previous = collapsed.get(key)
            if previous is not None and previous["display"] != candidate["display"]:
                return {"error": "conflicting_owner_forms", "table_id": table_id}
            collapsed[key] = candidate
        if len(collapsed) == 1:
            return next(iter(collapsed.values()))
        if len(collapsed) > 1:
            return {"error": "ambiguous_table_owner", "table_id": table_id}

        # No ZKN match: permit a unique scene-only/full dictionary spelling,
        # never a bare shared alias such as マリア.
        dictionary_candidates = self.dictionary.table_lookup(table, visible)
        if len(dictionary_candidates) == 1:
            identity = dictionary_candidates[0]
            value, error = self.dictionary.translate(identity, visible)
            if not error:
                return {"display": value, "identity": identity, "table_id": table_id,
                        "char_index": CHAR_UNKNOWN}
            return {"error": error, "table_id": table_id, "char_index": CHAR_UNKNOWN}
        return {"error": "no_unambiguous_owner", "table_id": table_id,
                "char_index": CHAR_UNKNOWN}

    def resolve(self, row: dict, label: str = "Dialog") -> dict:
        """Resolve one actual ``(rec, off)`` row.

        The result always includes the structural IDs and a machine-readable
        status/reason.  ``display=None`` means the reading edition must not
        invent a speaker label.
        """
        visible, body = apt.split_speaker_body(row["text"])
        try:
            ids = self._valid_ids(row)
        except UnvalidatedSpeakerLinks:
            # Fail closed: an aligned pointer scan is not ownership evidence.
            # Do not even apply the narration exception without a validated
            # command stream, since that exception depends on the same layout.
            return {"status": "unresolved", "display": None, "visible": visible,
                    "body": body, "table_ids": [],
                    "reason": "unvalidated_speaker_links"}
        if not ids:
            # One source-package edge case is a victory-condition row whose
            # first line is prose and whose second line starts with （…）.
            # It has no speaker command; render it as narration, not as a
            # person's name.  Do not apply this exception to dialogue.
            if label == "Narracja" and body.startswith("（"):
                return {"status": "narration", "display": None, "visible": visible,
                        "body": body, "table_ids": [], "reason": "no_speaker_command"}
            return {"status": "unresolved", "display": None, "visible": visible,
                    "body": body, "table_ids": [], "reason": "no_valid_speaker_id"}

        candidates = [self._candidate_from_character(table_id, visible)
                      for table_id in ids]
        errors = [candidate for candidate in candidates if "error" in candidate]
        if errors:
            return {"status": "unresolved", "display": None, "visible": visible,
                    "body": body, "table_ids": ids,
                    "reason": errors[0]["error"], "candidates": candidates}
        keys = {_identity_key(candidate["identity"]) for candidate in candidates}
        displays = {candidate["display"] for candidate in candidates}
        if len(keys) != 1 or len(displays) != 1:
            return {"status": "unresolved", "display": None, "visible": visible,
                    "body": body, "table_ids": ids,
                    "reason": "conflicting_speaker_ids", "candidates": candidates}
        candidate = candidates[0]
        return {
            "status": "resolved", "display": candidate["display"],
            "visible": visible, "body": body, "table_ids": ids,
            "char_indices": sorted({candidate["char_index"] for candidate in candidates}),
            "identity": candidate["identity"], "reason": "",
        }


def resolve_reading_entries(return_dir: Path, stage: StageRows,
                            resolver: SpeakerResolver) -> tuple[list[dict], list[dict]]:
    """Bind and resolve scene entries for the reading builder.

    This small adapter keeps source binding and name resolution in one place;
    the reading builder remains responsible only for Markdown presentation.
    """
    from build_pl1_plan import parse_and_inherit, scene_records

    records = scene_records(Path(__file__).resolve().parent.parent / "docs" / "CHRONOLOGIA_Z.md")
    bound: list[dict] = []
    problems: list[dict] = []
    for markdown in sorted((Path(return_dir) / "sceny").glob("*.md")):
        scenes, quarantine = parse_and_inherit(markdown, records)
        problems.extend(quarantine)
        for scene in scenes:
            for entry in scene["entries"]:
                try:
                    row = stage.row_for_entry(entry, scene["record"])
                except SourceBindingError as exc:
                    problems.append({"file": markdown.name, "scene": scene["scene"],
                                     "element": entry["element"], "reason": str(exc)})
                    continue
                resolution = resolver.resolve(row, entry.get("label") or "Dialog")
                bound.append({"file": markdown.name, "scene": scene["scene"],
                              "entry": entry, "row": row, "resolution": resolution})
    return bound, problems
