#!/usr/bin/env python3
"""SRW Y (PC, gra 1.4.0): otwiera sejwy, wypisuje Library i usuwa z niej wpisy.

Plik `.save` to AES-256-CBC (PKCS7) na Brotli (quality 1, okno 22) na MemoryPack.
Klucz i IV to dwie listy bajtów, które wypełnia konstruktor `SaveLoadManager`.
Library (tabela `DictEntryTable`) siedzi w `SystemData.save`; kopie w slotach
sejwów są puste. Opis: `docs/SEJWY_I_BIBLIOTEKA.md`.

    python tools/save_y.py list SystemData.save
    python tools/save_y.py remove SystemData.save --out nowy/SystemData.save \
        --pilot KANAME --series MCRSDLPW

Wymaga `brotli` i `pycryptodome`. Nigdy nie nadpisuje pliku wejściowego.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

KEY = b"?UR?p+Z.K)M2!})Q6~KU*:wKC!Gs-_\x00!"
IV = b"w!-?\r\ned\n-Txn4m\x00"

# `DictEntryTable` w trybie version tolerant: bajt 121, 121 długości, dane.
# Pola mają numery 10, 20, ... 120; pozostałe długości są zerowe.
MEMBERS = ("ControlFlags", "ControlStatus", "robotDict", "pilotDict", "wordDict",
           "productDict", "messageDict", "playedMessageDict", "BGMDict", "MovieDict",
           "TutorialDict", "Dicts")
COUNT = 121
ORDER = {10 * (i + 1): name for i, name in enumerate(MEMBERS)}
MIRRORED = MEMBERS[2:11]  # Dicts[i] powtarza MIRRORED[i]

OPTIONS = {"pilot": "pilotDict", "robot": "robotDict", "word": "wordDict", "series": "productDict"}

SCENARIO = Path(__file__).resolve().parents[1] / "data" / "s6-full" / "scenario.jsonl"
SKIT_SCRIPT = "cse20_0900_0000000a_dlgev.lua"  # podstawka: tabela N = EMESS_N


class SaveError(ValueError):
    pass


# ------------------------------------------------------------------ kontener
def _aes():
    from Crypto.Cipher import AES
    return AES.new(KEY, AES.MODE_CBC, IV)


def unpack(blob: bytes) -> bytes:
    import brotli
    if not blob or len(blob) % 16:
        raise SaveError("to nie jest plik .save z SRW Y (zła długość)")
    body = _aes().decrypt(blob)
    pad = body[-1]
    if not 1 <= pad <= 16 or not body.endswith(bytes([pad]) * pad):
        raise SaveError("nie da się odszyfrować (inna wersja gry albo uszkodzony plik)")
    return brotli.decompress(body[:-pad])


def pack(plain: bytes) -> bytes:
    import brotli
    body = brotli.compress(plain, quality=1, lgwin=22)
    pad = 16 - len(body) % 16
    return _aes().encrypt(body + bytes([pad]) * pad)


# ---------------------------------------------------------------- MemoryPack
def read_varint(buf: bytes, off: int) -> tuple[int, int]:
    first = struct.unpack_from("<b", buf, off)[0]
    if first >= -120:
        return first, off + 1
    fmt = {-121: "<B", -122: "<b", -123: "<H", -124: "<h",
           -125: "<I", -126: "<i", -127: "<Q", -128: "<q"}[first]
    return struct.unpack_from(fmt, buf, off + 1)[0], off + 1 + struct.calcsize(fmt)


def write_varint(value: int) -> bytes:
    if not 0 <= value <= 0x7FFFFFFF:
        raise SaveError(f"długość poza zakresem: {value}")
    if value <= 127:
        return bytes([value])
    if value <= 0x7FFF:
        return b"\x84" + struct.pack("<h", value)
    return b"\x82" + struct.pack("<i", value)


def read_int(buf: bytes, off: int) -> tuple[int, int]:
    return struct.unpack_from("<i", buf, off)[0], off + 4


def _utf16(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def read_string(buf: bytes, off: int):
    head, off = read_int(buf, off)
    if head == -1:
        return None, off
    if head == 0:
        return "", off
    if head > 0:
        raise SaveError("nieoczekiwany napis UTF-16")
    size = ~head
    chars, off = read_int(buf, off)
    text = buf[off:off + size].decode("utf-8")
    if len(buf[off:off + size]) != size or _utf16(text) != chars:
        raise SaveError("urwany napis")
    return text, off + size


def write_string(text) -> bytes:
    if text is None:
        return struct.pack("<i", -1)
    if text == "":
        return struct.pack("<i", 0)
    raw = text.encode("utf-8")
    return struct.pack("<ii", ~len(raw), _utf16(text)) + raw


def read_list(buf: bytes, off: int, item):
    count, off = read_int(buf, off)
    if count == -1:
        return None, off
    if not 0 <= count <= 20000:
        raise SaveError("niewiarygodna liczba elementów")
    out = []
    for _ in range(count):
        value, off = item(buf, off)
        out.append(value)
    return out, off


def write_list(values, item) -> bytes:
    if values is None:
        return struct.pack("<i", -1)
    return struct.pack("<i", len(values)) + b"".join(item(v) for v in values)


def _codec(name: str):
    if name == "ControlFlags":
        return read_int, lambda v: struct.pack("<i", v)
    if name == "Dicts":
        return (lambda b, o: read_list(b, o, read_string)), (lambda v: write_list(v, write_string))
    return read_string, write_string


def parse_table(buf: bytes, off: int) -> tuple[dict, int]:
    if buf[off] != COUNT:
        raise SaveError("to nie jest DictEntryTable")
    pos = off + 1
    lengths = []
    for _ in range(COUNT):
        value, pos = read_varint(buf, pos)
        lengths.append(value)
    if any(length for order, length in enumerate(lengths) if order not in ORDER):
        raise SaveError("nieznane pole w DictEntryTable")
    table = {}
    for order, name in ORDER.items():
        start = pos
        table[name], pos = read_list(buf, pos, _codec(name)[0])
        if pos - start != lengths[order]:
            raise SaveError(f"zła długość pola {name}")
    return table, pos


def serialize_table(table: dict) -> bytes:
    blobs = {name: write_list(table[name], _codec(name)[1]) for name in MEMBERS}
    head = bytes([COUNT]) + b"".join(
        write_varint(len(blobs[ORDER[i]]) if i in ORDER else 0) for i in range(COUNT))
    return head + b"".join(blobs[name] for name in MEMBERS)


def find_table(plain: bytes) -> tuple[int, int, dict]:
    """Jedyna tabela w `SystemData.save` (po rozpakowaniu) -> (początek, koniec, pola)."""
    hits = []
    off = plain.find(bytes([COUNT]))
    while off != -1:
        try:
            table, end = parse_table(plain, off)
        except (SaveError, ValueError, KeyError, IndexError, struct.error):
            off = plain.find(bytes([COUNT]), off + 1)
            continue
        hits.append((off, end, table))
        off = plain.find(bytes([COUNT]), end)
    if len(hits) != 1:
        raise SaveError(f"oczekiwałem jednej tabeli Library, znalazłem {len(hits)}")
    start, end, table = hits[0]
    if serialize_table(table) != plain[start:end]:
        raise SaveError("nie umiem odtworzyć tabeli bajt w bajt — nie ruszam pliku")
    return start, end, table


def edit(plain: bytes, removals: dict[str, list[str]]) -> bytes:
    """Usuwa identyfikatory z wybranych słowników i z ich kopii w `Dicts`."""
    start, end, table = find_table(plain)
    for name, ids in removals.items():
        if name not in OPTIONS.values():
            raise SaveError(f"tego słownika nie edytuję: {name}")
        missing = [i for i in ids if i not in (table[name] or [])]
        if missing:
            raise SaveError(f"nie ma w {name}: {', '.join(missing)}")
        keep = [i for i in table[name] if i not in ids]
        index = MIRRORED.index(name)
        if table["Dicts"] and len(table["Dicts"]) > index:
            if table["Dicts"][index] != table[name]:
                raise SaveError(f"kopia {name} w Dicts różni się od oryginału")
            table["Dicts"][index] = list(keep)
        table[name] = keep
    return plain[:start] + serialize_table(table) + plain[end:]


def skit_speakers(skit_ids: list[str], scenario: Path = SCENARIO) -> dict[str, list[str]]:
    """Kto mówi w obejrzanych skitach (tylko podstawka, EMESS_0..122)."""
    wanted = {}
    for skit in skit_ids:
        number = skit.rsplit("_", 1)[-1]
        if number.isdigit() and int(number) <= 122:
            wanted[int(number)] = skit
    found: dict[str, list[str]] = {}
    if not wanted or not scenario.is_file():
        return found
    with scenario.open(encoding="utf-8") as handle:
        for line in handle:
            if SKIT_SCRIPT not in line:
                continue
            row = json.loads(line)
            skit = wanted.get(row.get("table"))
            if row.get("file") == SKIT_SCRIPT and skit and row.get("pid"):
                if row["pid"] not in found.setdefault(skit, []):
                    found[skit].append(row["pid"])
    return found


# ------------------------------------------------------------------- wiersz poleceń
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    listing = sub.add_parser("list", help="pokaż Library")
    listing.add_argument("save", type=Path)
    removing = sub.add_parser("remove", help="usuń wpisy i zapisz nowy plik")
    removing.add_argument("save", type=Path)
    removing.add_argument("--out", type=Path, required=True)
    for option in OPTIONS:
        removing.add_argument(f"--{option}", action="append", default=[], metavar="ID")
    args = parser.parse_args(argv)

    try:
        plain = unpack(args.save.read_bytes())
        if args.command == "list":
            table = find_table(plain)[2]
            for label, name in OPTIONS.items():
                print(f"{label} ({len(table[name] or [])}): {' '.join(table[name] or [])}")
            played = table["playedMessageDict"] or []
            print(f"obejrzane skity ({len(played)}): {' '.join(played)}")
            for skit, speakers in skit_speakers(played).items():
                print(f"  {skit}: {' '.join(speakers)}")
            return 0
        if args.out.resolve() == args.save.resolve():
            raise SaveError("--out nie może wskazywać pliku wejściowego")
        removals = {name: getattr(args, label) for label, name in OPTIONS.items() if getattr(args, label)}
        if not removals:
            raise SaveError("nie podano, co usunąć")
        changed = edit(plain, removals)
        blob = pack(changed)
        if unpack(blob) != changed:
            raise SaveError("kontrola zapisu nie przeszła")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(blob)
        print(f"zapisano {args.out} ({len(blob)} B); usunięto "
              f"{sum(len(v) for v in removals.values())} wpisów")
        return 0
    except (SaveError, OSError) as error:
        print(f"BŁĄD: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
