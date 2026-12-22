"""`srwy_140.py` (patch 4K dla gry 1.4.0): dokąd skaczą wstrzyknięte instrukcje.

Wersja 1.0.0 wywalała grę przy starcie: łatka „startup” wołała 0x93E820 zamiast
wspólnej procedury BestFit (0x93F090), choć dwa pozostałe miejsca wołały ją
dobrze. Ówczesna weryfikacja porównywała bajty z payloadem, nie cel skoku.

`GameAssembly.dll` nie może leżeć w repo, więc test buduje syntetyczny PE z
oryginalnymi bajtami wszystkich łatanych miejsc (są w samym patcherze), tablicą
`.pdata` i atrapą funkcji Unity. Nic tu nie dowodzi, że gra się uruchomi —
dowodzi, że każdy wstrzyknięty `call` trafia tam, gdzie ma.
"""

import struct
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import srwy_140 as patcher  # noqa: E402

NAME = b"UnityEngine.Sprite::get_pixelsPerUnit()\0"
STORY_RVA = 0x6595c2
STORY = bytes.fromhex(
    "f30f2c4728" "33db" "48895f30" "3d80070000" "0f8500000000"
    "f30f2c472c" "3d38040000" "0f8500000000"
)
CALLS = {"menu": 0x93d4ce, "startup": 0xcba1f0, "observer": 0x80baa6}
CAVE_CALLS = tuple(site + patcher.PPU_CALL_AT for site in patcher.CAVE_SITES)
SECTIONS = (  # name, rva, size, characteristics
    (".text", 0x1000, 0x400, 0x60000020),
    ("il2cpp", 0x400000, 0x8c0000, 0x60000020),
    ("unity", 0x3130000, 0x10000, 0x60000020),
    (".rdata", 0x3200000, 0x1000, 0x40000040),
    (".pdata", 0x3300000, 0x1000, 0x40000040),
)
STRING_RVA, UNWIND_RVA = 0x3200100, 0x3200800


def build_dll(wrapper=patcher.PPU_RVA, bestfit_start=patcher.BESTFIT_ENTRY):
    header = bytearray(0x400)
    header[:2] = b"MZ"
    struct.pack_into("<I", header, 60, 0x80)
    header[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", header, 0x84, 0x8664, len(SECTIONS), 0, 0, 0, 240, 0x2022)
    optional = 0x80 + 24
    struct.pack_into("<H", header, optional, 0x20b)
    struct.pack_into("<I", header, optional + 108, 16)
    body, offsets = bytearray(), {}
    for i, (name, rva, size, flags) in enumerate(SECTIONS):
        offsets[name] = len(header) + len(body)
        vsize = 0x100 if name == ".text" else size
        entry = optional + 240 + 40 * i
        header[entry:entry + 8] = name.encode().ljust(8, b"\0")
        struct.pack_into("<IIII", header, entry + 8, vsize, rva, size, offsets[name])
        struct.pack_into("<I", header, entry + 36, flags)
        body += bytes(size)
    data = header + body

    def put(rva, blob):
        for name, start, size, _ in SECTIONS:
            if start <= rva < start + size:
                off = offsets[name] + rva - start
                data[off:off + len(blob)] = blob
                return
        raise AssertionError(hex(rva))

    for patches in (patcher.RESOLUTION_PATCHES, patcher.SCROLL_PATCHES):
        for _, rva, old, _ in patches:
            put(rva, bytes.fromhex(old))
    put(STORY_RVA, STORY)
    functions = [(bestfit_start, 0x93f1a0)]
    if wrapper:
        put(STRING_RVA, NAME)
        # the wrapper, and an inlined copy inside a large function (must be ignored)
        for start, lea_at, end in ((wrapper, 6, wrapper + 0x40), (0x313c000, 0x200, 0x313c400)):
            put(start + lea_at, b"\x48\x8d\x0d" + struct.pack("<i", STRING_RVA - (start + lea_at + 7)))
            functions.append((start, end))
    put(UNWIND_RVA, b"\x01\x00\x00\x00")
    functions.sort()
    put(0x3300000, b"".join(struct.pack("<III", a, b, UNWIND_RVA) for a, b in functions))
    struct.pack_into("<II", data, optional + 112 + 24, 0x3300000, 12 * len(functions))
    return bytes(data)


def read(dll, rva, size):
    off = patcher.PE(bytearray(dll)).rva2off(rva)
    return dll[off:off + size]


def target(dll, rva):
    code = read(dll, rva, 5)
    assert code[0] == 0xe8, "not a call at %#x" % rva
    return rva + 5 + struct.unpack("<i", code[1:])[0]


ALL = ["resolution", "battle", "story"]


def test_every_injected_call_hits_its_function():
    new, state = patcher.dll_apply(build_dll(), ALL)
    assert {name: target(new, rva) for name, rva in CALLS.items()} == dict.fromkeys(CALLS, patcher.BESTFIT_ENTRY)
    assert [target(new, rva) for rva in CAVE_CALLS] == [patcher.PPU_RVA] * 2
    assert state["resolution"] == state["battle"] == state["story"] == "todo"
    again, state = patcher.dll_apply(new, ALL)
    assert again == new
    assert state["resolution"] == state["battle"] == state["story"] == "done"


def test_payload_calls_all_go_to_bestfit():
    for name, rva, _, new in patcher.RESOLUTION_PATCHES[1:4]:
        code = bytes.fromhex(new)
        at = next(a - rva for a in CALLS.values() if rva <= a < rva + len(code))
        assert rva + at + 5 + struct.unpack_from("<i", code, at + 1)[0] == patcher.BESTFIT_ENTRY, name


def test_repairs_a_game_patched_by_release_1_0_0():
    good, _ = patcher.dll_apply(build_dll(), ALL)
    broken = bytearray(good.replace(patcher.STARTUP_CALL, patcher.STARTUP_CALL_100))
    for rva in CAVE_CALLS:  # 1.0.0's battle caves: get_pixelsPerUnit off by 0x870 as well
        struct.pack_into("<i", broken, patcher.PE(good).rva2off(rva) + 1, 0x3137880 - (rva + 5))
    broken = bytes(broken)
    assert target(broken, CALLS["startup"]) == 0x93e820  # the crash
    assert [target(broken, rva) for rva in CAVE_CALLS] == [0x3137880] * 2
    repaired, state = patcher.dll_apply(broken, ALL)
    assert repaired == good and state["resolution"] == "todo"


def test_battle_follows_the_function_in_this_dll():
    moved = 0x3139000
    new, state = patcher.dll_apply(build_dll(wrapper=moved), ALL)
    assert [target(new, rva) for rva in CAVE_CALLS] == [moved] * 2
    assert state["pixelsPerUnit"] == moved


def test_battle_is_skipped_when_the_function_cannot_be_found():
    clean = build_dll(wrapper=None)
    new, state = patcher.dll_apply(clean, ALL)
    assert state["battle"] == "skipped" and state["resolution"] == "todo"
    for _, rva, old, _ in patcher.SCROLL_PATCHES:
        assert read(new, rva, len(old) // 2) == bytes.fromhex(old)


def test_stops_when_bestfit_starts_elsewhere():
    with pytest.raises(patcher.Problem, match="best-fit routine"):
        patcher.dll_apply(build_dll(bestfit_start=0x93f080), ALL)


def test_install_and_revert_on_a_game_folder(tmp_path):
    meta = tmp_path / "SUPER ROBOT WARS Y_Data" / "il2cpp_data" / "Metadata" / "global-metadata.dat"
    meta.parent.mkdir(parents=True)
    original_meta = b"\0" * 64 + patcher.pack_table(patcher.OLD_TABLES[0]) + b"\0" * 64
    meta.write_bytes(original_meta)
    (tmp_path / "SUPER ROBOT WARS Y.exe").write_bytes(b"")
    dll, original_dll = tmp_path / "GameAssembly.dll", build_dll()
    dll.write_bytes(original_dll)
    log = []
    # no language bundles here: the cosmetic "labels" part must not block the rest
    assert patcher.run(tmp_path, list(patcher.PARTS), langs=["en-US"], log=log.append)
    assert dll.read_bytes() != original_dll and meta.read_bytes() != original_meta
    assert any("menu labels stay" in line for line in log)
    assert patcher.run(tmp_path, list(patcher.PARTS), revert=True, log=log.append)
    assert dll.read_bytes() == original_dll and meta.read_bytes() == original_meta


def test_check_says_when_the_menu_text_lies_about_4k(tmp_path, monkeypatch):
    meta = tmp_path / "SUPER ROBOT WARS Y_Data" / "il2cpp_data" / "Metadata" / "global-metadata.dat"
    meta.parent.mkdir(parents=True)
    meta.write_bytes(b"\0" * 64 + patcher.pack_table(patcher.OLD_TABLES[0]) + b"\0" * 64)
    (tmp_path / "SUPER ROBOT WARS Y.exe").write_bytes(b"")
    (tmp_path / "GameAssembly.dll").write_bytes(build_dll())
    bundles = tmp_path / "SUPER ROBOT WARS Y_Data" / "StreamingAssets" / "aa" / "StandaloneWindows64"
    bundles.mkdir(parents=True)
    (bundles / (patcher.LANGS[0][2] + ".bundle")).write_bytes(b"mod file")
    monkeypatch.setattr(patcher, "bundle_apply", lambda data, stem: (None, "done"))  # labels already say 4K
    log = []
    assert patcher.run(tmp_path, list(patcher.PARTS), check=True, langs=["en-US"], log=log.append)
    assert any("right now: 1920x1200, 1920x1080, 1280x800, 1280x720" in line for line in log)
    assert any("WARNING" in line and "really sets 1920x1200" in line for line in log)


def fake_game(folder):
    meta = folder / "SUPER ROBOT WARS Y_Data" / "il2cpp_data" / "Metadata" / "global-metadata.dat"
    meta.parent.mkdir(parents=True)
    meta.write_bytes(b"\0" * 64 + patcher.pack_table(patcher.OLD_TABLES[0]) + b"\0" * 64)
    (folder / patcher.GAME_EXE).write_bytes(b"")
    (folder / "GameAssembly.dll").write_bytes(build_dll())
    return folder


def test_the_game_is_found_from_a_nearby_folder(tmp_path):
    game = fake_game(tmp_path / "steamapps" / "common" / "SRWY")
    (tmp_path / "other").mkdir()
    for picked in (game, tmp_path, game.parent, game / "SUPER ROBOT WARS Y_Data", game / patcher.GAME_EXE):
        assert patcher.locate_game(picked) == game, picked
    assert patcher.locate_game(tmp_path / "other") is None


def test_folder_dialog_insists_on_a_game_folder(tmp_path, monkeypatch):
    game = fake_game(tmp_path / "gry" / "SRWY")
    (tmp_path / "other").mkdir()
    answers = iter([str(tmp_path / "other"), str(game.parent), ""])
    warnings = []
    root = SimpleNamespace(withdraw=lambda: None, attributes=lambda *a: None, update=lambda: None,
                           destroy=lambda: None)
    monkeypatch.setitem(sys.modules, "tkinter", SimpleNamespace(
        Tk=lambda: root,
        filedialog=SimpleNamespace(askdirectory=lambda **kw: next(answers)),
        messagebox=SimpleNamespace(showwarning=lambda *a, **kw: warnings.append(a))))
    assert patcher.ask_game_dir() == game and len(warnings) == 1
    assert patcher.ask_game_dir() is None  # the dialog was cancelled


def test_without_a_window_the_path_is_typed(tmp_path, monkeypatch):
    game = fake_game(tmp_path / "gry ze spacja" / "SRWY")
    monkeypatch.setitem(sys.modules, "tkinter", None)
    answers = iter([str(tmp_path / "nie ma"), '"%s"' % game, ""])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    assert patcher.ask_game_dir() == game
    assert patcher.ask_game_dir() is None


def test_check_asks_for_the_folder_once(tmp_path, monkeypatch, capsys):
    game = fake_game(tmp_path / "gry" / "SRWY")
    monkeypatch.setattr(patcher, "saved_game_file", lambda: tmp_path / "sciezka_gry.txt")
    monkeypatch.setattr(patcher, "find_steam_game", lambda: None)
    monkeypatch.setattr(sys, "argv", ["srwy_140.py", "--check"])
    monkeypatch.setattr(patcher, "ask_game_dir", lambda: None)
    with pytest.raises(SystemExit) as stopped:
        patcher.main()
    assert stopped.value.code == 3  # the .bat files tell this case apart
    monkeypatch.setattr(patcher, "ask_game_dir", lambda: game)
    patcher.main()
    assert "Folder gry: %s" % game in capsys.readouterr().out
    monkeypatch.setattr(patcher, "ask_game_dir", lambda: pytest.fail("asked again"))
    patcher.main()
    assert "Folder gry: %s" % game in capsys.readouterr().out
