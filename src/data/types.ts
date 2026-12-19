export type FortId = 'rajgad' | 'torna'

export type View = {
  name: string
  subtitle: string
  image: string
  kind: string
  direction: string
  description: string
}

export type Landmark = { x: number; y: number; i: number }

export type Reference = { number: string; title: string; publisher: string; url: string; note: string }

export type CameraPreset = { name: string; position: number[]; target: number[] }

export type AssetStats = {
  filename: string
  sizeBytes: number
  triangles: number
  storedTriangles: number
  vertices: number
  meshes: number
  nodes: number
  materials: number
  embeddedTextures: number
  inventoryEntries: number
  sectionCounts: Record<string, number>
  cameras: CameraPreset[]
  elevationRangeMetres: number[]
}

export type Structure = {
  id: string
  name: string
  section: string
  category: string
  evidence: string
  source: string
  description: string
  node: number
}

export type DocSection = { heading: string; paragraphs: string[] }

export type FortDocs = {
  history: { heading: string; lead: string; plate: { src: string; alt: string; credit: string }; sections: DocSection[] }
  geography: { heading: string; lead: string; facts: { label: string; value: string }[]; sections: DocSection[]; note: string }
  evidence: { lead: string; closing: string[] }
  references: { lead: string; note: string }
}

export type Fort = {
  id: FortId
  title: string
  native: string
  label: string
  series: string
  code: string
  location: string
  referencePeriod: string
  summitElevation: string
  heroHeading: string
  heroText: string
  cover: string
  coverAlt: string
  glb: string
  completeArchive: string
  inventoryCsv: string
  textures: string
  evidence: string[]
  views: View[]
  landmarks: Landmark[]
  references: Reference[]
  stats: AssetStats
  inventory: Structure[]
  docs: FortDocs
}

export type ViewIndex = number
export type ViewMode = 'cinematic' | 'model' | 'clay'
export type Page = 'explorer' | 'forts' | 'inventory' | 'documentation'
