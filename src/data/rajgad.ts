import type { Fort } from './types'
import stats from '../../public/assets/model-statistics.json'
import inventory from '../../public/assets/structure-inventory.json'

export const rajgad: Fort = {
  id: 'rajgad',
  title: 'Rajgad Fort',
  native: 'राजगड',
  label: 'Rajgad',
  series: 'NO. 001',
  code: 'RGD.001',
  location: 'Sahyadri Mountains, Maharashtra, India',
  referencePeriod: 'c. 1674 CE',
  summitElevation: '1,376',
  heroHeading: 'A mountain capital, restored in context.',
  heroText: "Explore Rajgad as an inhabited Maratha stronghold during the reign of Chhatrapati Shivaji Maharaj. Mapped foundations and mountain contours anchor an interpretation of its lost architecture.",
  cover: '/images/rajgad-overview.jpg',
  coverAlt: 'Rajgad project cover illustration',
  glb: 'rajgad_fort_historical.glb',
  completeArchive: 'rajgad-complete-archive.zip',
  inventoryCsv: '/assets/structure-inventory.csv',
  textures: '/assets/textures',
  evidence: ['Mapped feature', 'Plan-derived', 'Typological'],
  views: [
    { name: 'Fort overview', subtitle: 'The complete mountain stronghold', image: '/images/rajgad-overview.jpg', kind: 'Aerial panorama', direction: 'Entire environment', description: 'Three fortified mountain spurs meet an elevated central citadel. Together, they form the distinctive silhouette of Rajgad.' },
    { name: 'Padmavati Machi', subtitle: 'The residential plateau', image: '/images/padmavati.jpg', kind: 'Northern plateau', direction: 'Northern spur', description: 'The temple, reservoir and royal foundations recall the everyday life of a working hill capital. Timber ranges and tiled roofs return a sense of scale to the surviving plinths.' },
    { name: 'Sanjeevani Machi', subtitle: 'The layered fortifications', image: '/images/sanjeevani.jpg', kind: 'Western ridgeline', direction: 'Southwestern spur', description: 'A long descending spur carries the celebrated chilkhati system: paired masonry walls, closely spaced drum bastions and passages that follow the mountain edge.' },
    { name: 'Suvela Machi', subtitle: 'The eastern ridge', image: '/images/suvela.jpg', kind: 'Eastern ridgeline', direction: 'Eastern spur', description: 'A narrow basalt ridge opens around the natural Nedhe rock window. Stone reservoirs, modest shrines and fortified watch posts occupy the terraces below.' },
    { name: 'Balekilla', subtitle: 'The royal citadel', image: '/images/balekilla.jpg', kind: 'Citadel perspective', direction: 'Summit citadel', description: 'The highest enclosure gathers royal and administrative spaces behind the Maha Darwaja. Chandra Tale, temple foundations and a sequence of courts shape the summit.' },
  ],
  landmarks: [{ x: 39, y: 51, i: 1 }, { x: 18, y: 75, i: 2 }, { x: 84, y: 57, i: 3 }, { x: 65, y: 24, i: 4 }],
  references: [
    { number: '01', title: 'Rajgad: History & Architecture', publisher: 'Department of Tourism, Government of Maharashtra', url: 'https://maharashtratourism.gov.in/fort/rajgad/', note: 'Historical context, the four principal sections, water systems, and the published summit elevation.' },
    { number: '02', title: 'Spatial Exploration of Rajgad Fort', publisher: 'Patil, Panhalkar, Jadhav & Chavan, Journal of Geomatics, 2026', url: 'https://doi.org/10.58825/jog.2026.20.1.205', note: 'Figures 8 and 9 inform the site envelope and the locations of architectural features. The original UAV point cloud is not part of this reconstruction.' },
    { number: '03', title: 'Mapped footprints & site features', publisher: 'OpenStreetMap contributors, ODbL 1.0', url: 'https://www.openstreetmap.org/#map=17/18.24550/73.68250', note: 'Georeferenced temple plans, palace foundations, cisterns and gateway points. Individual feature IDs are recorded in the structure inventory.' },
    { number: '04', title: 'Global Terrain Tiles', publisher: 'Mapzen / Tilezen, with USGS SRTM terrain data', url: 'https://registry.opendata.aws/terrain-tiles/', note: 'The regional elevation surface is sampled into a local metric grid. Finer sampling does not add new survey detail.' },
  ],
  stats: stats as Fort['stats'],
  inventory: inventory as Fort['inventory'],
  docs: {
    history: {
      heading: 'A capital in the Sahyadris',
      lead: 'Before Raigad, there was Rajgad. For more than two decades, this mountain stronghold was a seat of Chhatrapati Shivaji Maharaj’s rule.',
      plate: { src: '/images/balekilla.jpg', alt: 'Interpretive illustration of the occupied Balekilla citadel', credit: 'Plate 05 / Balekilla, an interpretive reconstruction' },
      sections: [
        { heading: 'A functioning fort, not a ruin', paragraphs: ['The reconstruction uses approximately 1674 CE as its reference horizon. It brings back the occupied courts, roofed halls, reservoirs and inhabited plateaus that are difficult to read in the surviving foundations.', 'The reference year does not imply that Rajgad was the coronation capital. The coronation took place at Raigad, a different fort. Nor does it establish the exact appearance of every building in this model.'] },
        { heading: 'Four parts of one landscape', paragraphs: ["Padmavati's residential plateau, Sanjeevani's layered western walls, Suvela's rocky eastern ridge and the summit of Balekilla form a connected architectural landscape. Their differences matter more than a generic image of a castle."] },
      ],
    },
    geography: {
      heading: 'The mountain comes first',
      lead: "The environment begins with Rajgad's geography, rather than a fortress placed on an invented hill.",
      facts: [
        { label: 'Geographic origin', value: '18.2455 N, 73.6825 E' },
        { label: 'Terrain extent', value: '3,280 x 2,304 m' },
        { label: 'World units', value: 'Metres, Y-up' },
        { label: 'Published summit elevation', value: '1,376 m' },
      ],
      sections: [
        { heading: 'Regional relief, local interpretation', paragraphs: ['Mapzen elevation tiles supply the surrounding terrain. Their roughly 30 m source resolution is interpolated onto an 8 m mesh. This gives a continuous surface, not an 8 m archaeological survey.', 'The outer envelope is traced from the published plan in Patil et al. Mapped temple and water-body footprints anchor the buildings. Local terrace grading accommodates occupied plinths and reservoir beds.'] },
      ],
      note: 'The tourism elevation, the DEM and the published drone survey do not agree exactly. The model keeps its source elevation field instead of artificially stretching the summit to a preferred figure.',
    },
    evidence: {
      lead: 'A surviving foundation can locate a building. It cannot, on its own, tell us the height of its roof.',
      closing: ['The 3D asset is an exterior architectural study, not a certified archaeological replica. Roof forms, wall heights and residential arrangements need specialist review. Engine-specific collision, LODs, navigation and performance profiling are not included.', 'The cinematic gallery contains AI-assisted illustrations. Only the live 3D view and the model render archive show the exported GLB itself.'],
    },
    references: {
      lead: 'The reconstruction draws on published site research, mapped remains and openly accessible terrain data.',
      note: 'Geographic features: OpenStreetMap contributors, ODbL 1.0. Terrain: Mapzen / Tilezen and USGS SRTM. Full credits, feature IDs and reconstruction limits are included in the downloadable dossier.',
    },
  },
}
