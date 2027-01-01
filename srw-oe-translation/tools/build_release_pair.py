#!/usr/bin/env python3
"""Build and verify EN and/or PL patchers, without game data."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parent.parent
LANGS=('en','pl')
KIT_NAME={'en':'srw-oe-translation-v{version}.zip','pl':'srw-oe-translation-pl-v{version}.zip'}


def kit_name(lang,version):
    return KIT_NAME[lang].format(version=version)


def verify_kit(out,version,lang):
    name=kit_name(lang,version)
    path=out/name
    with zipfile.ZipFile(path)as z:
        if z.testzip()is not None or len(z.namelist())!=len(set(z.namelist())):
            raise ValueError('bad ZIP: '+name)
        manifest_path = 'tools/RELEASE_MANIFEST.json' if lang == 'pl' else 'RELEASE_MANIFEST.json'
        manifest=json.loads(z.read(manifest_path))
        if (manifest['language']!=lang or manifest['version']!=version or
            manifest['validation']['errors'] or not manifest['validation']['filled']):
            raise ValueError('wrong/invalid active-language manifest: '+name)
        if set(manifest['sha256_by_file']) != set(z.namelist())-{manifest_path}:
            raise ValueError('incomplete artifact manifest')
        for member,digest in manifest['sha256_by_file'].items():
            if hashlib.sha256(z.read(member)).hexdigest()!=digest:
                raise ValueError('artifact member hash mismatch: '+member)
        if lang=='pl':
            if b'--lang pl'not in z.read('PATCH.bat')or b'--lang pl'not in z.read('CHECK_DLC.bat'):
                raise ValueError('wrong PL launcher/checker')
            coverage=json.loads(z.read('translation/PL_COVERAGE.json'))
            if not isinstance(coverage.get('partial'),bool)or coverage['totals']['errors']:
                raise ValueError('invalid/missing PL coverage')
            (out/'PL_COVERAGE.json').write_text(json.dumps(coverage,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return dict(name=name,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def verify_pair(out,version):
    return {lang:verify_kit(out,version,lang)for lang in LANGS}


def write_sums(out,records):
    (out/'SHA256SUMS.txt').write_text(''.join(f'{r["sha256"]}  {r["name"]}\n'for r in records.values()),encoding='ascii')


def build(out,version,langs=LANGS):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,80}',version):
        raise ValueError('unsafe release version')
    langs=tuple(lang for lang in LANGS if lang in langs)
    if not langs:
        raise ValueError('no language selected')
    if out.exists()and any(out.iterdir()):
        raise ValueError('release output must be empty; refusing stale/mixed assets')
    out.mkdir(parents=True,exist_ok=True)
    for lang in langs:
        subprocess.run([sys.executable,str(ROOT/'tools/build_distribution.py'),'--lang',lang,
                        '--version',version,'--out',str(out.resolve())],cwd=ROOT,check=True)
    records= {lang:verify_kit(out,version,lang)for lang in langs}
    write_sums(out,records)
    if set(langs)==set(LANGS):
        coverage=json.loads((out/'PL_COVERAGE.json').read_text(encoding='utf-8'))
        (out/'RELEASE_PAIR.json').write_text(json.dumps(dict(version=version,artifacts=records,
            PL_partial=bool(coverage['partial']),game_binaries_included=False),indent=2)+'\n',encoding='utf-8')
    return records


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--version',required=True)
    p.add_argument('--lang',choices=LANGS,action='append',
                   help='build one language (repeatable); default is both EN and PL')
    a=p.parse_args()
    langs=tuple(dict.fromkeys(a.lang)) if a.lang else LANGS
    print(json.dumps(build(a.out,a.version,langs),indent=2))
