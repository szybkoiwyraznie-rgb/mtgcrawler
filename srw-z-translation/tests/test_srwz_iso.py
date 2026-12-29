"""Synthetic ISO9660 tests for the owner-side SRW Z texture kit."""
from __future__ import annotations

import struct
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "tools"))
import iso9660  # noqa: E402

BLOCK = iso9660.BLOCK_SIZE


def both(value: int, width: int) -> bytes:
    return value.to_bytes(width, "little") + value.to_bytes(width, "big")


def record(lba: int, length: int, flags: int, identifier: bytes, *, continues: bool = False) -> bytes:
    identifier = bytes(identifier)
    size = 33 + len(identifier) + (len(identifier) % 2 == 0)
    result = bytearray(size)
    result[0] = size
    result[2:10] = both(lba, 4)
    result[10:18] = both(length, 4)
    result[25] = flags | (0x80 if continues else 0)
    result[28:32] = both(1, 2)
    result[32] = len(identifier)
    result[33:33 + len(identifier)] = identifier
    return bytes(result)


def put_records(image: bytearray, lba: int, records: list[bytes]) -> None:
    payload = b"".join(records)
    if len(payload) > BLOCK:
        raise AssertionError("fixture directory does not fit in one sector")
    start = lba * BLOCK
    image[start:start + len(payload)] = payload


def fixture_iso(tim2_payload: bytes = b"TIM2!") -> bytearray:
    """A tiny non-game ISO with nested, raw and multi-extent members."""
    if len(tim2_payload) > BLOCK:
        raise ValueError("TIM2 fixture payload must fit in one sector")

    blocks = 40
    image = bytearray(blocks * BLOCK)
    pvd = bytearray(BLOCK)
    pvd[0] = 1
    pvd[1:6] = b"CD001"
    pvd[6] = 1
    pvd[80:88] = both(blocks, 4)
    pvd[128:132] = both(BLOCK, 2)
    root = record(20, BLOCK, 0x02, b"\x00")
    pvd[156:156 + len(root)] = root
    image[16 * BLOCK:17 * BLOCK] = pvd
    terminator = bytearray(BLOCK)
    terminator[0] = 255
    terminator[1:6] = b"CD001"
    terminator[6] = 1
    image[17 * BLOCK:18 * BLOCK] = terminator

    put_records(image, 20, [
        record(20, BLOCK, 0x02, b"\x00"),
        record(20, BLOCK, 0x02, b"\x01"),
        record(21, BLOCK, 0x02, b"DATA"),
        record(22, 6, 0, b"ROOT.BIN;1"),
    ])
    put_records(image, 21, [
        record(21, BLOCK, 0x02, b"\x00"),
        record(20, BLOCK, 0x02, b"\x01"),
        record(23, len(tim2_payload), 0, b"TIM2.BIN;1"),
        record(24, 3, 0, b"SPLIT.BIN;1", continues=True),
        record(25, 4, 0, b"SPLIT.BIN;1"),
        record(26, BLOCK, 0x02, b"EMPTY"),
    ])
    put_records(image, 26, [
        record(26, BLOCK, 0x02, b"\x00"),
        record(21, BLOCK, 0x02, b"\x01"),
    ])
    image[22 * BLOCK:22 * BLOCK + 6] = b"ROOT!\x00"
    image[23 * BLOCK:23 * BLOCK + len(tim2_payload)] = tim2_payload
    image[24 * BLOCK:24 * BLOCK + 3] = b"SPL"
    image[25 * BLOCK:25 * BLOCK + 4] = b"IT!!"
    return image


class Iso9660Tests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.image_path = self.root / "synthetic.iso"
        self.image_path.write_bytes(fixture_iso())

    def tearDown(self):
        self.temporary.cleanup()

    def test_inventory_nested_files_and_multiextent(self):
        with iso9660.Iso9660Image(self.image_path) as image:
            inventory = image.inventory()
            self.assertEqual(inventory["file_count"], 3)
            self.assertEqual(image.directories(), ["DATA", "DATA/EMPTY"])
            members = {member.path: member for member in image.members()}
            self.assertEqual(members["DATA/SPLIT.BIN;1"].size, 7)
            self.assertEqual(image.read_member(members["DATA/SPLIT.BIN;1"]), b"SPLIT!!")
            self.assertEqual(image.read_member(members["DATA/TIM2.BIN;1"]), b"TIM2!")
            self.assertEqual(image.read_member(members["ROOT.BIN;1"]), b"ROOT!\x00")
            self.assertEqual(inventory["logical_block_size"], BLOCK)

    def test_extract_strips_version_and_never_changes_iso(self):
        original = self.image_path.read_bytes()
        with iso9660.Iso9660Image(self.image_path) as image:
            selected = [m for m in image.members() if m.path == "DATA/TIM2.BIN;1"]
            written = iso9660.extract_members(image, selected, self.root / "out")
            self.assertEqual(written[0].relative_to(self.root / "out").as_posix(), "DATA/TIM2.BIN")
            self.assertEqual(written[0].read_bytes(), b"TIM2!")
        self.assertEqual(self.image_path.read_bytes(), original)

    def test_unsafe_member_path_is_rejected(self):
        with iso9660.Iso9660Image(self.image_path) as image:
            member = iso9660.Member("../evil;1", (iso9660.Extent(22, 6),))
            with self.assertRaises(iso9660.Iso9660Error):
                iso9660.extract_members(image, [member], self.root / "out")

    def test_truncated_and_inconsistent_images_fail_closed(self):
        damaged = bytearray(fixture_iso())
        damaged[16 * BLOCK + 84] ^= 1
        path = self.root / "bad.iso"
        path.write_bytes(damaged)
        with self.assertRaises(iso9660.Iso9660Error):
            iso9660.inspect_iso9660(path)
        path.write_bytes(b"not an iso")
        with self.assertRaises(iso9660.Iso9660Error):
            iso9660.inspect_iso9660(path)

    def test_read_limit_prevents_large_allocation(self):
        with iso9660.Iso9660Image(self.image_path) as image:
            member = next(m for m in image.members() if m.path == "ROOT.BIN;1")
            with self.assertRaises(iso9660.Iso9660Error):
                image.read_member(member, max_bytes=2)


if __name__ == "__main__":
    unittest.main()
