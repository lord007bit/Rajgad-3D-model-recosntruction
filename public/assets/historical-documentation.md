# Rajgad Fort: Historical Reconstruction

Fort Atlas / Deccan Heritage Series / Study 001 / Version 1.0

## Scope and reference date

This environment interprets Rajgad as an occupied Maratha hill fort around 1674 CE, during the reign of Chhatrapati Shivaji Maharaj. The date is a reconstruction horizon, not evidence of the state of every building in a particular year. Rajgad was an earlier capital; it must not be confused with Raigad, the coronation site and later capital.

This is an evidence-graded digital environment, not a conservation survey or a certified, exhaustive reconstruction. No complete 1674 building survey is available in the sources used. Lost roofs, upper storeys, openings, fittings, and many building uses remain uncertain. Historical and archaeological specialist review is required before representing the model as authoritative.

## Geographic basis

- Local origin: WGS84 longitude 73.6825, latitude 18.2455. A local tangent-plane approximation is used for this small site.
- Units: metres. +X is east, +Y is up, -Z is north. Model height zero corresponds to a 700 m elevation offset in the source DEM.
- Detailed terrain extent: 3,280 m east-west by 2,304 m north-south. A separate 25.6 km square, 128 m grid DEM ring supplies the distant Sahyadri skyline. No vertical exaggeration.
- Six zoom-14 Mapzen Terrarium tiles are decoded to a regional elevation field. The source is approximately 30 m resolution; the 8 m model grid is interpolation, not an 8 m survey.
- A local grading pass forms the inhabited Padmavati terraces, the occupied summit, plinth platforms and reservoir beds. Interpreted escarpments give the summit its steep edge. These fine landforms are reconstruction decisions, not additional measurement. Cliffs smaller than the source resolution cannot be recovered precisely.
- Maharashtra Tourism gives a summit elevation of 1,376 m. That published figure is a site reference, not a measured model maximum. The DEM is not artificially stretched to match it. The file model-statistics.json records the actual model terrain range.
- The outer site outline was manually digitised from the graticule in Patil et al., Figure 8. It is approximate and is not the authors' UAV dataset. Treating an enclosing outline as a continuous walled boundary is an interpretation. Individual wall courses have not been field measured.
- OpenStreetMap supplies mapped building and reservoir footprints, identified gate points, paths, and the central enclosure. Observed surviving plans are not automatically proof of original 1674 dimensions or use.

## Four principal sections

**Padmavati Machi.** Padmavati Lake, Padmavati and Rameshwar temples, Hatti Take, the Rajwada enclosure, administrative and storage foundations, residential and garrison ranges. The courtyard organization is conjectural. Present-day trekking accommodation and modern tourist facilities are deliberately excluded.

**Sanjeevani Machi.** A long southwestern spur with the unusual paired chilkhati fortification system. Its outside wall, separate inner wall, masonry passages, rounded bastions, ridge hall and Alu gateway follow the mapped landform. Reconstructed wall thicknesses, upper masonry, passage widths and battlement rhythm are not field measurements.

**Suvela Machi.** Eastern ridge, Nedhe natural rock aperture, Hatti rock area, Kaleshwari bastion, east terminal bastion, mapped tanks and shrine sites. The natural rock window has real through-geometry, but is not a scan of the outcrop.

**Balekilla.** Upper citadel enclosure, the Maha Darwaja, Chandra Tale, Janani and Brahmeshwar temple sites, royal and service buildings, plinths, courtyards and connecting routes. Residential and ceremonial elevations are plausible regional forms, rather than documented original facades.

## Evidence grades

1. Mapped feature: a feature or footprint is present in the mapped source. This supports its location or existence, not the complete submitted elevation.
2. Plan-derived: geometry or approximate siting is interpreted from the published site plan, survey-identified features, or mapped alignments. These are not exact survey coordinates.
3. Typological: a plausible regional structure or range fills a historic function. Its location, dimensions and appearance are inferential.

Every inventory record includes a source, an evidence grade and a named GLB node. The register counts modeled entries, not the number of independently authenticated historic buildings. Some entries group many continuous wall segments or path treads. Not all 48 tanks or 52 survey feature labels are represented individually.

## Architectural material study

Original, deterministic architectural texture sets represent coursed local basalt, lime-finished walling, dark timber, overlapping clay roof tiles and natural basalt strata. CC0 surface scans from Poly Haven provide ground-scale detail: Aerial Grass Rock and Rocky Terrain 02. These are landscape material analogues, not Rajgad site samples. The intact superstructures use restrained one-storey timber-and-masonry forms rather than European castle towers or monumental domed palaces. The timber texture is a regional visual analogue, not a species identification from archaeological evidence. Additional residential/garrison ranges, saffron pennants and vegetation are indicative embellishments, not evidence of the quantity or positions of lost houses.

Texture maps include sRGB base color, linear tangent-space normal maps, and packed roughness/metallic channels (G roughness, B metalness). Separate material files are supplied in rajgad-pbr-textures.zip. glTF uses scalar PBR values for water, foliage, iron and cloth. Textures and images are embedded in the GLB; no external URI is required. Texture wrapping is intentional on tiled surfaces.

## Integration notes

Import rajgad_fort_historical.glb with a glTF 2.0 compatible importer. Retain a one-metre scale and the file's up-axis conversion. The root node separates terrain and the four fort sections. Repeatable building shells share meshes where dimensions agree. Walling, vegetation, and paths are grouped to limit draw calls. Five named perspective cameras are included.

The exact triangle, vertex, mesh, node, texture and material counts are generated from the exported accessors, not estimated. Rendered triangles include each instance; stored triangles count shared meshes once. See model-statistics.json. This asset is an exterior environment. Engine-specific collision, LOD chains, navmeshes, occlusion cells, lightmap UVs, furnished interiors, and platform frame-budget certification are not supplied. Add and profile these in the target engine before production use.

## Image provenance

The five cinematic plates are AI-assisted interpretive illustrations. They are not photographs, archaeological evidence, or direct renders of the exported geometry. The interactive 3D and clay views load the actual GLB. The separate model-render collection is captured from the actual file using its five camera presets. The two collections should not be confused.

## References and attribution

1. Department of Tourism, Government of Maharashtra. "Rajgad." https://maharashtratourism.gov.in/fort/rajgad/ . Historical context, section descriptions and published reference elevation.
2. Patil, A., Panhalkar, S., Jadhav, S. and Chavan, M. (2026). "Spatial Exploration of Rajgad Fort: An Integrated Approach of UAV Technology and Geographical Information System." Journal of Geomatics 20(1), 25-32. https://doi.org/10.58825/jog.2026.20.1.205 . Figures 8 and 9 used for geographic reference. The publication acknowledges the absence of DGPS ground control. No author endorsement or access to the original photogrammetry is implied.
3. Geographic data: copyright OpenStreetMap contributors, licensed under ODbL 1.0. https://www.openstreetmap.org/copyright and https://opendatacommons.org/licenses/odbl/1-0/ . Source extract and feature IDs are included in the reproducibility archive. No present-day path should be treated as an authenticated seventeenth-century route solely because it is mapped.
4. Terrain Tiles: Mapzen / Tilezen via the AWS Registry of Open Data, https://registry.opendata.aws/terrain-tiles/ . SRTM terrain data courtesy of the U.S. Geological Survey. See https://github.com/tilezen/joerd/blob/master/docs/attribution.md for source-specific credits. Native source tiles are retained in the source bundle.
5. Ground detail materials: Poly Haven, https://polyhaven.com/a/aerial_grass_rock and https://polyhaven.com/a/rocky_terrain_02 . CC0 1.0. Original files and their source URLs are included in the reproducibility archive; local color balancing and channel packing are applied for glTF. No live materials API is used by the website.

## Verification boundary

The file structure, embedded resources, geometry counts, browser loading, and downloadable files can be technically validated. Those tests do not validate historical certainty. A measured archaeological survey, primary-source review, expert sign-off and target-engine performance testing remain separate requirements.