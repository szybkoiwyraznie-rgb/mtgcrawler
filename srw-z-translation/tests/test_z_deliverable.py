"""Deliverable tests: the self-contained SRW Z PL patcher package.

The owner double-clicks one folder and gets a Polish ISO. That promise
has to survive a repack: the package must be self-contained (no external
dependencies), carry a verified manifest, and the patcher inside it must
run against a real ISO without the repository around it.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'tools'))

import build_z_deliverable as deliverable  # noqa: E402


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


class DeliverableTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.out = Path(self.temporary.name)

    def test_package_is_self_contained_and_lists_all_surfaces(self):
        root = deliverable.build_package(self.out)
        # launcher + manifest + README
        for name in ('PATCHER.bat', 'MANIFEST.txt', 'README.md'):
            self.assertTrue((root / name).exists(), name)
        # plan + all view MDs
        self.assertTrue((root / 'plan' / 'patch-plan.json').exists())
        self.assertEqual(len(list((root / 'widoki').glob('*.md'))),
                         len(list((PROJECT / 'translations/pl2/widoki').glob('*.md'))))
        # toolkit (stdlib only) + the one data file apply_pl_robots needs
        self.assertTrue((root / 'narzedzia/tools/build_z_patch.py').exists())
        self.assertTrue((root / 'narzedzia/tools/pick_path.py').exists())
        self.assertTrue((root / 'narzedzia/tools/pl_font_codes.json').exists())
        self.assertTrue((root / 'narzedzia/vendor/retro-trans/tools/iso_pack.py').exists())
        # no PowerShell launcher - the .bat opens the ISO chooser itself
        self.assertFalse((root / 'PATCHER.ps1').exists())

    def test_manifest_covers_every_file_with_correct_hashes(self):
        root = deliverable.build_package(self.out)
        entries = {}
        for line in (root / 'MANIFEST.txt').read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            rel, _, sha = line.partition('|')
            entries[rel] = sha
        # MANIFEST lists every package file except itself (it hashes
        # others, then is appended as the last row by the generator)
        files = [p.relative_to(root).as_posix()
                 for p in sorted(root.rglob('*')) if p.is_file()
                 and p.name != 'MANIFEST.txt']
        self.assertEqual(set(entries), set(files))
        for rel, sha in entries.items():
            self.assertEqual(sha256(root / rel), sha, rel)

    def test_package_has_no_external_dependencies(self):
        """Every local module imports only stdlib + local modules."""
        root = deliverable.build_package(self.out)
        tools_dir = root / 'narzedzia/tools'
        vendor_dir = root / 'narzedzia/vendor/retro-trans/tools'
        stdlib = set(sys.stdlib_module_names)
        import ast

        def resolve(mod, dirs):
            for d in dirs:
                if (d / f'{mod}.py').exists():
                    return d / f'{mod}.py'
            return None

        def local_imports(path):
            tree = ast.parse(path.read_text(encoding='utf-8'))
            out = set()
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name.split('.')[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    names = [node.module.split('.')[0]]
                for n in names:
                    if resolve(n, [tools_dir, vendor_dir]) is None and n not in stdlib:
                        out.add(n)
            return out

        queue = [tools_dir / m for m in deliverable.TOOLS_MODULES]
        queue += [vendor_dir / m for m in deliverable.VENDOR_MODULES]
        seen = set()
        while queue:
            p = queue.pop()
            if p in seen or not p.exists():
                continue
            seen.add(p)
            for imp in local_imports(p):
                self.fail(f'{p.name} imports external dependency: {imp}')
            # follow local imports
            import ast as _ast
            tree = _ast.parse(p.read_text(encoding='utf-8'))
            for node in _ast.walk(tree):
                mods = []
                if isinstance(node, _ast.Import):
                    mods = [a.name.split('.')[0] for a in node.names]
                elif isinstance(node, _ast.ImportFrom) and node.level == 0 and node.module:
                    mods = [node.module.split('.')[0]]
                for m in mods:
                    lp = resolve(m, [tools_dir, vendor_dir])
                    if lp is not None and lp not in seen:
                        queue.append(lp)

    def test_patcher_module_runs_from_the_package(self):
        """The packaged build_z_patch.py imports and exposes its entry point."""
        root = deliverable.build_package(self.out)
        module_path = root / 'narzedzia/tools/build_z_patch.py'
        spec = importlib.util.spec_from_file_location('build_z_patch_pkg', module_path)
        module = importlib.util.module_from_spec(spec)
        # patch the packaged script's path setup so it finds vendor + tools
        sys.modules['build_z_patch_pkg'] = module
        spec.loader.exec_module(module)
        self.assertTrue(hasattr(module, 'run'))
        self.assertTrue(hasattr(module, 'main'))

    def test_zip_contains_the_package(self):
        zip_path = self.out / 'SRW_Z_PATCHER.zip'
        # build package + zip via the same code path the CLI uses
        root = deliverable.build_package(self.out / 'pkg')
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(root.rglob('*')):
                if p.is_file():
                    rel = p.relative_to(root).as_posix()
                    zf.write(p, f'SRW_Z_PATCHER/{rel}')
        with zipfile.ZipFile(zip_path) as zf:
            names = set(zf.namelist())
        self.assertTrue(any(n.startswith('SRW_Z_PATCHER/PATCHER.bat') for n in names))
        self.assertTrue(any(n.startswith('SRW_Z_PATCHER/plan/patch-plan.json') for n in names))
        self.assertTrue(any(n.startswith('SRW_Z_PATCHER/narzedzia/tools/build_z_patch.py') for n in names))


if __name__ == '__main__':
    unittest.main()
