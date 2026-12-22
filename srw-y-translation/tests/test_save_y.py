"""`tools/save_y.py` na danych syntetycznych (żadnych sejwów w repo)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import save_y  # noqa: E402

PREFIX = b"\x0c" + b"ustawienia" * 7  # w grze: 11 wcześniejszych pól obiektu


def make_table():
    lists = {
        "robotDict": ["GODGD", "WG0_EW_0"],
        "pilotDict": ["ECHIKA", "KANAME", "MIKUMO", "ANINA", "zażółć 𝄞"],
        "wordDict": [f"slowo_{i:02}" for i in range(12)],  # pole >127 bajtów
        "productDict": ["CGRRR", "MCRSDLPW", "GODGN"],
        "messageDict": [f"EMESS_{i:02}" for i in range(105)],  # pole >1000 bajtów
        "playedMessageDict": ["EMESS_84"],
        "BGMDict": [],
        "MovieDict": [],
        "TutorialDict": [],
    }
    table = {"ControlFlags": [0, 0], "ControlStatus": [], **lists}
    table["Dicts"] = [list(lists[name]) for name in save_y.MIRRORED]
    return table


def make_plain():
    return PREFIX + save_y.serialize_table(make_table())


def test_container_round_trip_and_rejects_garbage():
    plain = make_plain()
    blob = save_y.pack(plain)
    assert len(blob) % 16 == 0
    assert save_y.unpack(blob) == plain
    with pytest.raises(save_y.SaveError):
        save_y.unpack(b"nie sejw")
    with pytest.raises(save_y.SaveError):
        save_y.unpack(bytes(32))


def test_varint_widths():
    for value in (0, 1, 127, 128, 255, 256, 32767, 32768, 100000):
        raw = save_y.write_varint(value)
        assert save_y.read_varint(raw, 0) == (value, len(raw))
    assert [len(save_y.write_varint(v)) for v in (127, 128, 32768)] == [1, 3, 5]


def test_find_table_locates_and_round_trips():
    plain = make_plain()
    start, end, table = save_y.find_table(plain)
    assert (start, end) == (len(PREFIX), len(plain))
    assert table == make_table()


def test_edit_removes_from_list_and_mirror_only():
    plain = make_plain()
    changed = save_y.edit(plain, {"pilotDict": ["KANAME", "MIKUMO"], "productDict": ["MCRSDLPW"]})
    assert changed[:len(PREFIX)] == PREFIX
    table = save_y.find_table(changed)[2]
    expected = make_table()
    expected["pilotDict"] = ["ECHIKA", "ANINA", "zażółć 𝄞"]
    expected["productDict"] = ["CGRRR", "GODGN"]
    expected["Dicts"] = [list(expected[name]) for name in save_y.MIRRORED]
    assert table == expected


def test_edit_refuses_unknown_id_dictionary_and_broken_mirror():
    plain = make_plain()
    with pytest.raises(save_y.SaveError, match="nie ma w pilotDict"):
        save_y.edit(plain, {"pilotDict": ["KANAME", "NIKT"]})
    with pytest.raises(save_y.SaveError, match="nie edytuję"):
        save_y.edit(plain, {"messageDict": ["EMESS_00"]})
    table = make_table()
    table["Dicts"][1] = ["ECHIKA"]
    with pytest.raises(save_y.SaveError, match="różni się"):
        save_y.edit(PREFIX + save_y.serialize_table(table), {"pilotDict": ["KANAME"]})


def test_cli_writes_new_file_and_never_the_input(tmp_path, capsys):
    source = tmp_path / "SystemData.save"
    source.write_bytes(save_y.pack(make_plain()))
    before = source.read_bytes()
    assert save_y.main(["remove", str(source), "--out", str(source), "--pilot", "KANAME"]) == 1
    target = tmp_path / "nowy" / "SystemData.save"
    assert save_y.main(["remove", str(source), "--out", str(target),
                        "--pilot", "KANAME", "--series", "MCRSDLPW"]) == 0
    assert source.read_bytes() == before
    capsys.readouterr()
    assert save_y.main(["list", str(target)]) == 0
    shown = capsys.readouterr().out
    assert "pilot (4): ECHIKA MIKUMO ANINA" in shown
    assert "series (2): CGRRR GODGN" in shown


def test_skit_speakers_come_from_the_committed_scenario():
    assert save_y.skit_speakers(["EMESS_84", "EMESS_49"]) == {
        "EMESS_49": ["SABINA", "SYADIK"],
        "EMESS_84": ["KANAME", "MIKUMO", "FREIA"],
    }
    assert save_y.skit_speakers(["EMESS_400"]) == {}
