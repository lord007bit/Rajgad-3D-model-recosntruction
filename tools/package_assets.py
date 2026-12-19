"""Build the downloadable archives from the actual local deliverables."""
from pathlib import Path
import json, zipfile

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'public/assets'
def archive(name,files):
    with zipfile.ZipFile(OUT/name,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path,target in files:
            if not path.is_file():raise FileNotFoundError(path)
            z.write(path,target)
    print(name,(OUT/name).stat().st_size,'bytes')

renders=sorted((OUT/'renders').glob('*.jpg'))
if len(renders)!=5:raise ValueError('Exactly five real GLB renders are required.')
archive('rajgad-model-renders.zip',[(p,'renders/'+p.name) for p in renders]+[(OUT/'model-statistics.json','camera-presets-and-statistics.json')])
plates=sorted((ROOT/'public/images').glob('*.jpg'))
archive('rajgad-cinematic-plates.zip',[(p,'interpretive-plates/'+p.name) for p in plates]+[(OUT/'historical-documentation.md','image-provenance-and-notes.md')])
source=[(p,str(p.relative_to(ROOT))) for p in (ROOT/'tools').glob('*.py')]
source += [(p,str(p.relative_to(ROOT))) for p in (ROOT/'tools').glob('*.mjs')]
source += [(p,str(p.relative_to(ROOT))) for p in (ROOT/'research/source').rglob('*') if p.is_file() and not p.name.startswith('survey-')]
source += [(ROOT/'README.md','README.md'),(OUT/'historical-documentation.md','ATTRIBUTION.md')]
archive('rajgad-source-files.zip',source)
include=['rajgad_fort_historical.glb','model-statistics.json','structure-inventory.csv','structure-inventory.json','historical-documentation.md','gltf-validation.json','rajgad-pbr-textures.zip','rajgad-model-renders.zip','rajgad-cinematic-plates.zip','rajgad-source-files.zip']
archive('rajgad-complete-archive.zip',[(OUT/k,k) for k in include])
(OUT/'download-manifest.json').write_text(json.dumps([{'name':p.name,'bytes':p.stat().st_size} for p in sorted(OUT.glob('*')) if p.is_file() and p.name!='download-manifest.json'],indent=2))