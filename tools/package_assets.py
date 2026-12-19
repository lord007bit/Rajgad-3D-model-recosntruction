"""Build the downloadable archives from the actual local deliverables.

Usage: python3 tools/package_assets.py [fort] — with no argument every fort in
tools/forts.config.json is packaged.
"""
import sys
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public/assets'
CONFIG = json.loads((ROOT / 'tools' / 'forts.config.json').read_text())


def archive(name, files):
    with zipfile.ZipFile(OUT / name, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for path, target in files:
            if not path.is_file():
                raise FileNotFoundError(path)
            z.write(path, target)
    print(name, (OUT / name).stat().st_size, 'bytes')


def package(fort):
    cfg = CONFIG[fort]
    stem = cfg['zipStem']
    renders = sorted((OUT / cfg['renders']).glob('*.jpg'))
    if len(renders) != 5:
        raise ValueError(f'Exactly five real GLB renders are required for {fort} (found {len(renders)}).')
    archive(f'{stem}-model-renders.zip',
            [(p, cfg['renders'] + '/' + p.name) for p in renders] + [(OUT / cfg['stats'], 'camera-presets-and-statistics.json')])
    plate_archive = None
    if cfg['plates']:
        plates = sorted((ROOT / cfg['plates']).glob('*.jpg'))
        if not plates:
            raise ValueError(f'No cinematic plates found for {fort} in {cfg["plates"]}.')
        plate_archive = f'{stem}-cinematic-plates.zip'
        archive(plate_archive, [(p, 'interpretive-plates/' + p.name) for p in plates]
                + [(OUT / cfg['documentation'], 'image-provenance-and-notes.md')])
    source = [(p, str(p.relative_to(ROOT))) for p in (ROOT / 'tools').glob('*.py')]
    source += [(p, str(p.relative_to(ROOT))) for p in (ROOT / 'tools').glob('*.mjs')]
    source += [(p, str(p.relative_to(ROOT))) for p in (ROOT / 'research/source').rglob('*') if p.is_file() and not p.name.startswith('survey-')]
    source += [(ROOT / 'tools/forts.config.json', 'tools/forts.config.json')]
    source += [(ROOT / 'README.md', 'README.md'), (OUT / cfg['documentation'], 'ATTRIBUTION.md')]
    archive(f'{stem}-source-files.zip', source)
    include = [cfg['glb'], cfg['stats'], cfg['inventoryCsv'], cfg['inventory'], cfg['documentation'],
               cfg['validation'], f'{stem}-pbr-textures.zip', f'{stem}-model-renders.zip',
               f'{stem}-source-files.zip']
    if plate_archive:
        include.append(plate_archive)
    archive(f'{stem}-complete-archive.zip', [(OUT / k, k) for k in include])


for fort in ([sys.argv[1]] if len(sys.argv) > 1 else list(CONFIG)):
    if fort not in CONFIG:
        raise SystemExit(f'Unknown fort "{fort}" — expected one of {", ".join(CONFIG)}')
    package(fort)

(OUT / 'download-manifest.json').write_text(json.dumps(
    [{'name': p.name, 'bytes': p.stat().st_size} for p in sorted(OUT.glob('*')) if p.is_file() and p.name != 'download-manifest.json'],
    indent=2))
