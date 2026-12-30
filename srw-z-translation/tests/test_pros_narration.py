"""Regression tests for the complete MTV_PROS opening narration."""
from __future__ import annotations

import io
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parents[1]
REAL_PROS = PROJECT.parent / 'google_drive' / 'MtV_ProS.BIN'
sys.path.insert(0, str(PROJECT / 'tools'))

import build_translator_package as btp  # noqa: E402


def _pro_record(vpro: int, *texts: str) -> bytes:
    buf = bytearray(40)
    buf[32:36] = b'vpro'
    struct.pack_into('<I', buf, 36, vpro)
    for text in texts:
        payload = text.encode('cp932')
        buf.extend(b'rawt' + struct.pack('<I', len(payload)) + payload)
    return bytes(buf)


class ProSNarrationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.path = Path(self.temporary.name) / 'MtV_ProS.BIN'
        self.path.write_bytes(b'container')

    def tearDown(self):
        self.temporary.cleanup()

    def _extract(self, records):
        with mock.patch.object(
                btp.banlz, 'decompress_all',
                return_value=[(b'hdr', record) for record in records]):
            return btp.extract_pros_rawt(self.path)

    def test_every_rawt_field_is_retained_and_continuations_are_joined(self):
        records = [
            _pro_record(1, '　一つ目の文、', '続き。', '別の文。'),
            _pro_record(2, '地球という星から', '…。'),
            _pro_record(3),
        ]
        fields = self._extract(records)
        self.assertEqual(len(fields), 5)
        self.assertEqual([row['field'] for row in fields], [1, 2, 3, 1, 2])

        with mock.patch.object(
                btp.banlz, 'decompress_all',
                return_value=[(b'hdr', record) for record in records]):
            rows = btp.load_pros_narration(self.path)
        self.assertEqual([row['field_count'] for row in rows], [2, 1, 2])
        self.assertEqual(rows[0]['text'], '　一つ目の文、続き。')
        self.assertEqual(rows[1]['text'], '別の文。')
        self.assertEqual(rows[2]['text'], '地球という星から…。')
        for row in rows:
            self.assertEqual(row['text'], ''.join(
                field['text'] for field in row['fields']))

    def test_renderer_has_jp_and_pl_for_every_narrative_element(self):
        rows = [
            {'record': 2, 'vpro': 2, 'field_numbers': [1, 2],
             'field_count': 2, 'text': '地球という星から…。'},
            {'record': 3, 'vpro': 3, 'field_numbers': [1],
             'field_count': 1, 'text': '別の文。'},
        ]
        text = btp.build_pros_narration_file(rows)
        self.assertEqual(text.count('   JP:'), 2)
        self.assertEqual(text.count('   PL:'), 2)
        self.assertIn('地球という星から…。', text)
        self.assertIn('pola rawt 1, 2', text)
        self.assertIn('MtV_ProS.BIN', text)

    def test_truncated_rawt_is_not_silently_dropped(self):
        record = bytearray(40)
        record.extend(b'rawt' + struct.pack('<I', 100) + b'abc')
        with self.assertRaisesRegex(ValueError, 'exceeds record'):
            self._extract([bytes(record)])


class ShippedProSPackageTests(unittest.TestCase):
    PACKAGE = PROJECT / 'build' / 'plik_dla_tlumacza.zip'

    @unittest.skipUnless(PACKAGE.exists(), 'package not built')
    def test_delivered_package_contains_the_complete_prologue_file(self):
        with zipfile.ZipFile(self.PACKAGE) as outer:
            with zipfile.ZipFile(io.BytesIO(
                    outer.read('widoki.zip'))) as views:
                text = views.read('00_narracje_prologu.md').decode('utf-8')
        self.assertEqual(text.count('   JP:'), 19)
        self.assertEqual(text.count('   PL:'), 19)
        self.assertIn('28 pól `rawt`', text)
        self.assertIn('地球という星から', text)

    @unittest.skipUnless(REAL_PROS.exists(), 'real ProS source not available')
    def test_real_source_renders_exactly_the_delivered_file(self):
        rows = btp.load_pros_narration(REAL_PROS)
        self.assertEqual(sum(row['field_count'] for row in rows), 28)
        expected = btp.build_pros_narration_file(rows)
        with zipfile.ZipFile(self.PACKAGE) as outer:
            with zipfile.ZipFile(io.BytesIO(
                    outer.read('widoki.zip'))) as views:
                delivered = views.read('00_narracje_prologu.md').decode('utf-8')
        self.assertEqual(delivered, expected)


if __name__ == '__main__':
    unittest.main()
