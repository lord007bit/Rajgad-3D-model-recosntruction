# Fort Atlas / Rajgad Fort

A responsive historical reconstruction explorer built with React, TypeScript, Vite, Tailwind CSS and Three.js. All fonts, images, textures and model resources are served locally. No API keys or external runtime services are needed.

## Run

```sh
npm install
npm run dev
```

`npm run build` creates the deployable site in `dist/`. Deploy the entire directory, including its `assets/`, `images/` and `fonts/` directories.

## Project contents

- `public/assets/rajgad_fort_historical.glb`: metric, Y-up environment containing all four sectors, surrounding terrain, embedded PBR maps and five camera presets.
- `public/assets/historical-documentation.md`: research basis, historical context, inventory conventions, attribution and explicit limits.
- `public/assets/structure-inventory.csv` and `.json`: per-entry source and evidence grade, linked to named GLB nodes.
- `public/assets/model-statistics.json`: computed geometry counts, geographic extent, elevations and camera positions.
- `public/assets/textures/`: editable source texture maps.
- `public/images/`: cinematic interpretive plates, not exported-mesh renders.
- `public/assets/renders/`: views rendered from the actual GLB.
- `tools/`: the reproducible geometry, material and packaging pipeline.
- `research/source/`: geographic input data. The two survey reference images are private working references and are not redistributed with the production site or ZIP packages.
- `verification/`: screenshots and functional checks.

## Rebuild the environment

Python 3.11, NumPy, Pillow, SciPy and Shapely are required. From the project root:

```sh
python -m pip install numpy pillow scipy shapely
python tools/build_asset.py
```

Place the included OpenStreetMap extract and elevation tile files under `research/source/` (as arranged in the source archive). Geometry generation is deterministic. The map outline digitisation is in `tools/geography.py`; it does not require the research paper's original image files. Model generation does not require a network connection.

The detailed 3.28 x 2.304 km terrain is surrounded by a separate, coarser 25.6 km regional DEM. Shading combines a continuously blended geographic color atlas with tiled surface normals. The source bundle includes the CC0 Poly Haven landscape scans used to author those materials.

After rebuilding the GLB, run `node tools/check-model.mjs`. With the site running locally, `node tools/render-model.mjs` captures the five real 1920 x 1080 camera renders. Then run `python tools/package_assets.py`, `node tools/check-interface.mjs`, and `npm run build`. Browser checks require Playwright Chromium (`npx playwright install --with-deps chromium`). Set `ATLAS_URL` to check a different local deployment.

## Viewing

The cinematic gallery offers five illustrations, pan and zoom, contextual landmarks, an automatic tour and fullscreen. The 3D and clay modes load the downloadable GLB, with orbit, pan, zoom and exportable screenshots. Double-clicking a surface sets its orbit target. Keyboard shortcuts are available when the viewer is focused. The inventory supports search, section/evidence filters and expanded records; the research dossier links to the original sources.

## Accuracy boundary

This is an evidence-graded exterior study, not an independently authenticated, exhaustive replica of the year 1674. Geographic terrain, mapped remains and inferred superstructures have different evidentiary status. The cinematic illustrations are not photogrammetric records. Game-specific collision meshes, LOD chains, navigation, interiors and hardware performance certification are not supplied.
### Torna prototype and catalogue

The catalogue also includes an **interpretive Torna prototype**, selected at `?fort=torna` or via the Forts page. This is not a verified historical reconstruction or a production-ready game environment: the terrain is synthetic, feature locations and several buildings are speculative, and the relative orientation of the machis requires verification. See `public/assets/torna-historical-documentation.md` for sources and limitations. The gallery consists of direct model captures, not independent evidence.

To rebuild locally, install the Python dependencies documented above and run `python3 tools/build_torna.py`, `node tools/check-model.mjs torna`, and (with the Vite server running) `node tools/render-model.mjs torna`. `python3 tools/package_assets.py torna` assembles the archives. Generated GLB and ZIP files follow the existing Git-ignore convention and must be built locally; the viewer requires the GLB to be present.
