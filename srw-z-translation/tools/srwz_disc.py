#!/usr/bin/env python3
"""Warstwa dysku SRW Z: jak gra naprawdę znajduje pliki i rekordy.

Zmierzone w kodzie gry (SLPS_258.87) i potwierdzone uruchomieniem:

* Gra NIE korzysta z katalogu ISO9660 dla plików z danymi. Przy starcie czyta
  4 sektory spod LBA 450 (``VMAP.DAT``) i tam szuka nazwy. Wpis ma 48 B:
  nazwa (40 B, ``\\\\`` jako separator), LBA (u32), liczba sektorów (u32).
  Plik przeniesiony bez zmiany VMAP.DAT jest dla gry niewidoczny.
* Archiwa BanLZ nie mają własnego spisu. Pozycje rekordów leżą w osobnych
  tablicach u32 (początki wszystkich rekordów + rozmiar pliku): dla
  ``STAGE.BIN`` w ``HEDBDY/HB.BIN``, dla ``HSFC``/``MtVZkn*``/``MtV_ProS``
  w programie gry. Po zmianie długości rekordu trzeba je przepisać.

Większe pliki trafiają w miejsce wypełniacza ``DMY.BIN`` (program
gry nigdzie go nie otwiera), więc obraz zachowuje rozmiar.
"""
from __future__ import annotations

import hashlib
import os
import struct
from pathlib import Path

SECTOR = 2048
VMAP = 'VMAP.DAT'
VMAP_ENTRY = 48
FILLER = 'DMY/DMY.BIN'
GAME_ID = b'SLPS_258.87'
ELF = 'SLPS_258.87'
ELF_SHA256 = '6c4c81c4e5aa3db1f52d70b8183ce11c01fc6b265ae4d53fa4d6a657c5019b50'


class DiscError(ValueError):
    pass


def _sectors(n: int) -> int:
    return (n + SECTOR - 1) // SECTOR


class Disc:
    """Odczyt oryginalnego obrazu (tylko do odczytu)."""

    def __init__(self, path):
        self.path = Path(path)
        self.fh = open(self.path, 'rb')
        self.fh.seek(16 * SECTOR)
        pvd = self.fh.read(SECTOR)
        if pvd[:6] != b'\x01CD001':
            raise DiscError('To nie jest obraz ISO9660 (oczekiwany plik .iso z płyty PS2).')
        self.files = {}                       # NAZWA -> [pozycja wpisu katalogu, lba, rozmiar]
        self._walk('', *struct.unpack_from('<I4xI', pvd, 156 + 2))

    def _walk(self, prefix, lba, size):
        self.fh.seek(lba * SECTOR)
        data = self.fh.read(size)
        i = 0
        while i < len(data):
            n = data[i]
            if n == 0:
                i = (i // SECTOR + 1) * SECTOR
                continue
            name = data[i + 33:i + 33 + data[i + 32]]
            if name not in (b'\0', b'\1'):
                l, s = struct.unpack_from('<I4xI', data, i + 2)
                full = prefix + name.decode('latin1').split(';')[0].upper()
                if data[i + 25] & 2:
                    self._walk(full + '/', l, s)
                else:
                    self.files[full] = (lba * SECTOR + i, l, s)
            i += n

    def read(self, name: str) -> bytes:
        try:
            _, lba, size = self.files[name.upper()]
        except KeyError:
            raise DiscError(f'W obrazie nie ma pliku {name}.') from None
        self.fh.seek(lba * SECTOR)
        data = self.fh.read(size)
        if len(data) != size:
            raise DiscError(f'Obraz jest ucięty: brakuje danych {name}.')
        return data

    def check(self) -> bytes:
        """Program gry, po sprawdzeniu że to nietknięte wydanie SLPS-25887."""
        if ELF not in self.files:
            raise DiscError('To nie jest Super Robot Wars Z SLPS-25887 (brak pliku SLPS_258.87).')
        elf = self.read(ELF)
        if hashlib.sha256(elf).hexdigest() != ELF_SHA256:
            raise DiscError('Program gry różni się od oryginału SLPS-25887. '
                            'Wskaż czyste japońskie ISO, nie wcześniej spatchowane.')
        return elf


def vmap_entries(vmap: bytes) -> dict[str, int]:
    """Nazwa pliku -> pozycja wpisu w VMAP.DAT."""
    out = {}
    for o in range(0, len(vmap) - VMAP_ENTRY + 1, VMAP_ENTRY):
        name = vmap[o:o + 40].split(b'\0')[0].decode('latin1')
        if name:
            out[name.replace('\\\\', '\\').strip('\\').replace('\\', '/').split(';')[0].upper()] = o
    return out


def relocate_table(blob: bytes, old: list[int], new: list[int]) -> tuple[bytes, int]:
    """Podmień każdą tablicę u32 równą ``old`` na ``new``. Zwraca (dane, liczba tablic)."""
    a, b = struct.pack('<%dI' % len(old), *old), struct.pack('<%dI' % len(new), *new)
    out, k, n = bytearray(blob), -1, 0
    while (k := blob.find(a, k + 1)) >= 0:
        out[k:k + len(a)] = b
        n += 1
    return bytes(out), n


def write_iso(disc: Disc, out_path, members: dict[str, bytes], log=print) -> dict:
    """Zapisz nowy obraz. Oryginał jest tylko czytany, wynik pojawia się dopiero na końcu."""
    out_path = Path(out_path)
    if out_path.exists() and os.path.samefile(disc.path, out_path):
        raise DiscError('Plik wynikowy nie może być oryginalnym ISO.')
    vmap = bytearray(disc.read(VMAP))
    where = vmap_entries(vmap)
    _, dmy_lba, dmy_size = disc.files[FILLER]
    free, end = dmy_lba, dmy_lba + dmy_size // SECTOR
    plan, dirs = [], {}
    for name, blob in sorted((k.upper(), v) for k, v in members.items()):
        rec, lba, size = disc.files[name]
        if _sectors(len(blob)) > _sectors(size):
            if name not in where:
                raise DiscError(f'{name} urósł, a nie ma go w VMAP.DAT, więc nie da się go przenieść.')
            lba, free = free, free + _sectors(len(blob))
            if free > end:
                raise DiscError('Za mało miejsca na przeniesione pliki.')
        if name in where:
            struct.pack_into('<2I', vmap, where[name] + 40, lba, _sectors(len(blob)))
        dirs[rec] = (lba, len(blob))
        plan.append((lba, blob.ljust(_sectors(len(blob)) * SECTOR, b'\0'), name))
    if free != dmy_lba:                       # wypełniacz zaczyna się dalej
        dirs[disc.files[FILLER][0]] = (free, (end - free) * SECTOR)
        if FILLER in where:
            struct.pack_into('<2I', vmap, where[FILLER] + 40, free, end - free)
    plan.append((disc.files[VMAP][1], bytes(vmap), VMAP))

    tmp = out_path.with_name(out_path.name + '.tmp')
    total, done, step = disc.path.stat().st_size, 0, 0
    try:
        disc.fh.seek(0)
        with open(tmp, 'wb') as o:
            while chunk := disc.fh.read(8 << 20):
                o.write(chunk)
                done += len(chunk)
                if done * 10 // total > step:
                    step = done * 10 // total
                    log(f'  kopiowanie obrazu: {step * 10}%')
        with open(tmp, 'r+b') as o:
            for lba, data, _ in plan:
                o.seek(lba * SECTOR)
                o.write(data)
            for rec, (lba, size) in dirs.items():
                o.seek(rec + 2)
                o.write(struct.pack('<I', lba) + struct.pack('>I', lba)
                        + struct.pack('<I', size) + struct.pack('>I', size))
        os.replace(tmp, out_path)
    finally:
        if tmp.exists():
            tmp.unlink()
    # odczyt zwrotny z gotowego obrazu, taką samą drogą jak gra
    chk = Disc(out_path)
    cv = chk.read(VMAP)
    cw = vmap_entries(cv)
    for name, blob in members.items():
        name = name.upper()
        if chk.read(name) != blob:
            raise DiscError(f'Odczyt zwrotny {name} nie zgadza się z zapisem.')
        if name in cw and name != ELF:
            lba, _ = struct.unpack_from('<2I', cv, cw[name] + 40)
            if lba != chk.files[name][1]:
                raise DiscError(f'VMAP.DAT nie wskazuje na nowy {name}.')
    chk.fh.close()
    return {'przeniesione': {n: l for l, _, n in plan if l >= dmy_lba and n != VMAP},
            'rozmiar': total}
