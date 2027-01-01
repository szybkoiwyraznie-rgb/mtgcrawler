"""Kontrakt GitHub Releases dla patchera PL i upscalera 4K — bez plików gry."""
from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
WF = PROJECT.parent / '.github/workflows'
sys.path.insert(0, str(PROJECT / 'tools'))
import build_hd_zip as hd  # noqa: E402


def _publish(name: str) -> str:
    return (WF / name).read_text(encoding='utf-8').split('  publish:', 1)[1]


class WorkflowContract(unittest.TestCase):
    def test_translation_and_hd_are_separate_workflows(self):
        pl = (WF / 'release-z-pl.yml').read_text(encoding='utf-8')
        hd_wf = (WF / 'release-z-hd.yml').read_text(encoding='utf-8')
        self.assertIn('build_patcher_zip.py', pl)
        self.assertNotIn('build_hd_zip.py', pl)
        self.assertIn('build_hd_zip.py', hd_wf)
        self.assertNotIn('build_patcher_zip.py', hd_wf)
        self.assertIn("'!srw-z-translation/hd/**'", pl)
        self.assertIn("'srw-z-translation/hd/**'", hd_wf)
        self.assertNotIn('srw-oe-translation', pl)
        self.assertNotIn('srw-y-translation', pl)
        self.assertNotIn('srw-oe-translation', hd_wf)
        self.assertNotIn('srw-y-translation', hd_wf)
        self.assertNotIn('pip install', pl)
        self.assertNotIn('pip install', hd_wf)
        self.assertNotIn('test_srwz_hd', hd_wf)

    def test_publish_only_after_main_merge(self):
        for name in ('release-z-pl.yml', 'release-z-hd.yml'):
            with self.subTest(name):
                text = (WF / name).read_text(encoding='utf-8')
                self.assertIn('branches: [main]', text)
                self.assertIn('pull_request:', text)
                self.assertIn("github.event_name == 'push' && github.ref == 'refs/heads/main'", text)
                publish = _publish(name)
                checkout = publish.index('uses: actions/checkout@v4')
                download = publish.index('uses: actions/download-artifact@v4')
                self.assertLess(checkout, download)
                self.assertIn('path: release', publish)
                self.assertIn('release/README.md', publish)
                self.assertIn('sha256sum --check SHA256SUMS.txt', publish)

    def test_github_readmes_exist_and_cover_the_three_questions(self):
        pl = (PROJECT / 'docs/release-notes/README_GITHUB_PL.md').read_text(encoding='utf-8')
        hd_md = (PROJECT / 'docs/release-notes/README_GITHUB_HD.md').read_text(encoding='utf-8')
        for text, keys in (
            (pl, ('Co to jest', 'Zaawansowanie', 'Jak odpalić', 'WIP')),
            # HD description is bilingual: Polish first, then English.
            (hd_md, ('Co to jest', 'Zaawansowanie', 'Jak odpalić',
                     'What this is', 'How complete', 'How to run', '4K')),
        ):
            for key in keys:
                self.assertIn(key, text)
        # Must not mention removed internal folders (e.g. podglad/)
        # or duplicated textures.
        self.assertNotIn('podglad', hd_md)
        self.assertNotIn('zdublowanych', hd_md)


class HdZip(unittest.TestCase):
    def test_tracked_hd_tree_is_zipped_without_game_images(self):
        members = hd.files()
        self.assertIn('SRW_Z_HD/URUCHOM_HD.bat', members)
        self.assertIn('SRW_Z_HD/CZYTAJ_TO.txt', members)
        self.assertIn('SRW_Z_HD/dane/katalog.json', members)
        self.assertTrue(any(n.endswith('RealESRGAN_ANIME_6B.bin') for n in members))
        forbidden = {'.iso', '.chd', '.img'}
        self.assertFalse(any(Path(n).suffix.lower() in forbidden for n in members))
        self.assertFalse(any('podglad' in n.replace('\\', '/') for n in members))
        pngs = [n for n in members if n.lower().endswith('.png')]
        allowed = {f'SRW_Z_HD/paczka_startowa/ze_zrzutow/{name}' for name in hd.STARTER_KEEP}
        self.assertTrue(set(pngs) <= allowed)
        self.assertEqual(len(hd.STARTER_KEEP), 6)

    def test_starter_rejects_duplicate_upscaler_textures(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / 'paczka_startowa'
            fake.mkdir()
            (fake / 'extra.png').write_bytes(b'nope')
            old = hd.STARTER
            hd.STARTER = fake
            try:
                with self.assertRaises(SystemExit):
                    hd._starter_files()
            finally:
                hd.STARTER = old

    def test_builder_writes_checksum_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            hd.write_zip(out / 'srw-z-hd-vtest.zip', {'SRW_Z_HD/CZYTAJ_TO.txt': b'ok'})
            path = out / 'srw-z-hd-vtest.zip'
            with zipfile.ZipFile(path) as z:
                self.assertEqual(z.read('SRW_Z_HD/CZYTAJ_TO.txt'), b'ok')
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(len(digest), 64)
            with self.assertRaises(SystemExit):
                hd.write_zip(path, {'SRW_Z_HD/CZYTAJ_TO.txt': b'ok'})


if __name__ == '__main__':
    unittest.main()
