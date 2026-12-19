export const views = [
  { name: 'Fort overview', subtitle: 'The complete mountain stronghold', image: '/images/rajgad-overview.jpg', kind: 'Aerial panorama', direction: 'Entire environment', description: 'Three fortified mountain spurs meet an elevated central citadel. Together, they form the distinctive silhouette of Rajgad.' },
  { name: 'Padmavati Machi', subtitle: 'The residential plateau', image: '/images/padmavati.jpg', kind: 'Northern plateau', direction: 'Northern spur', description: 'The temple, reservoir and royal foundations recall the everyday life of a working hill capital. Timber ranges and tiled roofs return a sense of scale to the surviving plinths.' },
  { name: 'Sanjeevani Machi', subtitle: 'The layered fortifications', image: '/images/sanjeevani.jpg', kind: 'Western ridgeline', direction: 'Southwestern spur', description: 'A long descending spur carries the celebrated chilkhati system: paired masonry walls, closely spaced drum bastions and passages that follow the mountain edge.' },
  { name: 'Suvela Machi', subtitle: 'The eastern ridge', image: '/images/suvela.jpg', kind: 'Eastern ridgeline', direction: 'Eastern spur', description: 'A narrow basalt ridge opens around the natural Nedhe rock window. Stone reservoirs, modest shrines and fortified watch posts occupy the terraces below.' },
  { name: 'Balekilla', subtitle: 'The royal citadel', image: '/images/balekilla.jpg', kind: 'Citadel perspective', direction: 'Summit citadel', description: 'The highest enclosure gathers royal and administrative spaces behind the Maha Darwaja. Chandra Tale, temple foundations and a sequence of courts shape the summit.' },
] as const

export type ViewIndex = 0 | 1 | 2 | 3 | 4
export type ViewMode = 'cinematic' | 'model' | 'clay'
export type Page = 'explorer' | 'inventory' | 'documentation'
export type Structure = { id: string; name: string; section: string; category: string; evidence: string; source: string; description: string; node: number }
export type CameraPreset = { name: string; position: number[]; target: number[] }
export type AssetStats = { filename: string; sizeBytes: number; triangles: number; storedTriangles: number; vertices: number; meshes: number; nodes: number; materials: number; embeddedTextures: number; inventoryEntries: number; sectionCounts: Record<string, number>; cameras: CameraPreset[]; elevationRangeMetres: number[] }
export const references = [
  { number: '01', title: 'Rajgad: History & Architecture', publisher: 'Department of Tourism, Government of Maharashtra', url: 'https://maharashtratourism.gov.in/fort/rajgad/', note: 'Historical context, the four principal sections, water systems, and the published summit elevation.' },
  { number: '02', title: 'Spatial Exploration of Rajgad Fort', publisher: 'Patil, Panhalkar, Jadhav & Chavan, Journal of Geomatics, 2026', url: 'https://doi.org/10.58825/jog.2026.20.1.205', note: 'Figures 8 and 9 inform the site envelope and the locations of architectural features. The original UAV point cloud is not part of this reconstruction.' },
  { number: '03', title: 'Mapped footprints & site features', publisher: 'OpenStreetMap contributors, ODbL 1.0', url: 'https://www.openstreetmap.org/#map=17/18.24550/73.68250', note: 'Georeferenced temple plans, palace foundations, cisterns and gateway points. Individual feature IDs are recorded in the structure inventory.' },
  { number: '04', title: 'Global Terrain Tiles', publisher: 'Mapzen / Tilezen, with USGS SRTM terrain data', url: 'https://registry.opendata.aws/terrain-tiles/', note: 'The regional elevation surface is sampled into a local metric grid. Finer sampling does not add new survey detail.' },
]

export const formatMB = (n: number) => `${(n / 1_000_000).toFixed(1)} MB`
export const digits = (n: number) => String(n).padStart(2, '0')