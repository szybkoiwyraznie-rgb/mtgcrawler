"""Build BOTH real text-only kits offline, checking workflow's release contract."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import build_release_pair as R
import build_distribution as D


class PairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.tmp.cleanup)
        cls.root=Path(cls.tmp.name);cls.out=cls.root/'pair';cls.version='test-pair'
        cls.records=R.build(cls.out,cls.version)

    def test_both_languages_same_version_and_current_tools(self):
        self.assertEqual(set(self.records),{'en','pl'})
        for lang,record in self.records.items():
            with zipfile.ZipFile(self.out/record['name'])as z:
                m=json.loads(z.read('tools/RELEASE_MANIFEST.json' if lang == 'pl' else 'RELEASE_MANIFEST.json'))
                self.assertEqual(m['language'],lang);self.assertEqual(m['version'],self.version)
                self.assertFalse(m['validation']['errors'])
                self.assertFalse(m['game_data_included'])
                self.assertEqual(z.read('tools/build_translation_patch.py'),(R.ROOT/'tools/build_translation_patch.py').read_bytes())
                for stem in D._resolve(R.ROOT/'tools'):
                    compile(z.read(f'tools/{stem}.py'),stem,'exec')
                self.assertFalse(any(Path(n).suffix.lower()in{'.iso','.edat','.cpk','.bin','.dat','.fta','.pbp','.sav'}for n in z.namelist()))
            self.assertEqual(hashlib.sha256((self.out/record['name']).read_bytes()).hexdigest(),record['sha256'])

    def test_pl_has_coverage_correct_launchers_and_no_missing_metadata(self):
        with zipfile.ZipFile(self.out/self.records['pl']['name'])as z:
            self.assertIn(b'--lang pl --fixed-pilots',z.read('PATCH.bat'))
            self.assertIn('tools/fixed-pilot-test-v410-hashes.json',z.namelist())
            self.assertIn('CZYTAJ_TO.txt',z.namelist())
            self.assertEqual({n for n in z.namelist() if '/' not in n}, {'PATCH.bat', 'CHECK_DLC.bat', 'AKTUALIZUJ_PILOTOW.bat', 'CZYTAJ_TO.txt'})
            self.assertNotIn(b'the font step takes a moment',z.read('PATCH.bat'))
            self.assertNotIn(b'recompresses font.cpk',z.read('PATCH.bat'))
            self.assertIn(b'--lang pl',z.read('CHECK_DLC.bat'))
            self.assertIn('translation/tokeny.tsv',z.namelist())
            c=json.loads(z.read('translation/PL_COVERAGE.json'))
            self.assertFalse(c['partial']);self.assertEqual(c['source_return'],json.loads((R.ROOT/'pakiet_PL/snapshot.json').read_text())['source_return'])
            self.assertGreater(c['totals']['filled'],0)
        self.assertFalse(json.loads((self.out/'RELEASE_PAIR.json').read_text())['PL_partial'])
        self.assertTrue((self.out/'SHA256SUMS.txt').exists())
        self.assertTrue((self.out/'RELEASE_PAIR.json').exists())

    def test_missing_pl_does_not_validate_as_english_only_release(self):
        empty=self.root/'missing';empty.mkdir()
        with self.assertRaises(FileNotFoundError):R.verify_pair(empty,self.version)

    def test_refuses_stale_output(self):
        with self.assertRaisesRegex(ValueError,'stale'):R.build(self.out,self.version)

    def test_version_cannot_escape_output_or_inject_shell(self):
        for version in ['../outside','a/b','bad\nversion','$(echo nope)']:
            with self.assertRaisesRegex(ValueError,'unsafe'):R.build(self.root/'unsafe',version)


class WorkflowTests(unittest.TestCase):
    WF = R.ROOT.parent / '.github/workflows'

    def _text(self, name):
        return (self.WF / name).read_text()

    def _publish(self, name):
        return self._text(name).split('  publish:', 1)[1]

    def test_languages_are_separate_workflows(self):
        self.assertFalse((self.WF / 'release.yml').exists(),
                         'wspólny EN+PL release.yml ma nie istnieć')
        pl, en = self._text('release-oe-pl.yml'), self._text('release-oe-en.yml')
        self.assertIn('--lang pl', pl)
        self.assertIn('--lang en', en)
        self.assertNotIn('--lang en', pl)
        self.assertNotIn('--lang pl', en)
        self.assertIn('tools/build_release_pair.py', pl)
        self.assertIn('tools/build_release_pair.py', en)
        self.assertNotIn('"$EN" "$PL"', pl)
        self.assertNotIn('"$EN" "$PL"', en)

    def test_publish_downloads_artifact_after_checkout(self):
        """`actions/checkout` czyści workspace — artefakt musi być pobrany po nim.

        Regresja z 2026-11-10 (przebieg 448): krok `Checkout` stał *po*
        `download-artifact`, więc `git clean -ffdx` kasował `release/` i
        publikacja padała na `test -f` mimo zielonego builda.
        """
        for name in ('release-oe-pl.yml', 'release-oe-en.yml'):
            with self.subTest(name):
                publish = self._publish(name)
                checkout = publish.index('uses: actions/checkout@v4')
                download = publish.index('uses: actions/download-artifact@v4')
                self.assertLess(checkout, download,
                                'w jobie publish checkout musi poprzedzać download-artifact')
                self.assertIn('path: release', publish)

    def test_release_notes_file_appended_by_workflow_exists(self):
        """`cat`-owane pliki opisu wydania muszą istnieć w repozytorium."""
        import re
        named = []
        for name in ('release-oe-pl.yml', 'release-oe-en.yml'):
            named.extend(re.findall(r'cat\s+(srw-oe-translation/[\w./-]+\.md)', self._text(name)))
        self.assertTrue(named, 'workflow powinien brać README wydania z repozytorium')
        for name in named:
            self.assertTrue((R.ROOT.parent / name).is_file(), f'brak {name}')

    def test_each_language_publishes_only_after_main_merge_on_its_paths(self):
        for name, marker in (('release-oe-pl.yml', 'pakiet_PL/**'),
                             ('release-oe-en.yml', 'pakiet_EN/**')):
            with self.subTest(name):
                text = self._text(name)
                self.assertIn('branches: [main]', text)
                self.assertIn('pull_request:', text)
                self.assertIn(marker, text)
                self.assertIn("github.ref == 'refs/heads/main'", text)
                self.assertIn('needs: build', text)
                self.assertIn('uses: actions/download-artifact@v4', text)
                self.assertIn('sha256sum --check SHA256SUMS.txt', text)
                self.assertIn('release/README.md', text)
                self.assertNotIn('srw-y-translation', text)
                self.assertNotIn('srw-z-translation', text)
                self.assertNotIn('list_connector', text)
                self.assertNotIn('local/pakiet_v', text)
                publish = self._publish(name)
                self.assertIn("github.event_name == 'push' && github.ref == 'refs/heads/main'", publish)
                self.assertNotIn('workflow_dispatch', publish.split('if:', 1)[1].split('\n', 2)[0])
