import { useEffect, useRef, useState } from 'react'
import { Archive, ArrowDownToLine, ArrowRight, Box, Check, FileJson, FileText, Images, Layers3, ListTree, Package, X } from 'lucide-react'
import { formatMB, type Fort } from './data'

const files = [
  { name: 'PBR material library', detail: 'Base color, normal and packed material maps', format: 'ZIP', url: 'rajgad-pbr-textures.zip', Icon: Layers3 },
  { name: 'Structure inventory', detail: 'Architectural register with evidence and source IDs', format: 'CSV', url: 'structure-inventory.csv', Icon: ListTree },
  { name: 'Historical documentation', detail: 'Research references, methodology and limitations', format: 'MD', url: 'historical-documentation.md', Icon: FileText },
  { name: 'Polygon statistics', detail: 'Exact geometry counts, scale and camera presets', format: 'JSON', url: 'model-statistics.json', Icon: FileJson },
  { name: 'Model renders', detail: 'Five viewpoints captured from the exported GLB', format: 'ZIP', url: 'rajgad-model-renders.zip', Icon: Images },
  { name: 'Cinematic plates', detail: 'Five interpretive illustrations, separate from the GLB', format: 'ZIP', url: 'rajgad-cinematic-plates.zip', Icon: Images },
  { name: 'Reproducibility files', detail: 'Source geography, build scripts and attribution', format: 'ZIP', url: 'rajgad-source-files.zip', Icon: Archive },
]

export default function Downloads({ fort, close }: { fort: Fort; close: () => void }) {
  const { stats } = fort
  const availableFiles = fort.id === 'rajgad' ? files : files.filter(f => !['Cinematic plates'].includes(f.name)).map(f => ({ ...f, url: f.url.startsWith('rajgad-') ? f.url.replace('rajgad-', 'torna-') : `torna-${f.url}` }))
  const [tab, setTab] = useState<'model' | 'files'>('model')
  const [started, setStarted] = useState('')
  const panel = useRef<HTMLDivElement>(null)
  const closeButton = useRef<HTMLButtonElement>(null)
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null
    const overflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'; closeButton.current?.focus()
    const keys = (event: KeyboardEvent) => {
      if (event.key === 'Escape') close()
      if (event.key !== 'Tab' || !panel.current) return
      const controls = Array.from(panel.current.querySelectorAll<HTMLElement>('button:not([disabled]), a[href], input, select, [tabindex="0"]'))
      const first = controls[0], last = controls[controls.length - 1]
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus() }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus() }
    }
    document.addEventListener('keydown', keys)
    return () => { document.body.style.overflow = overflow; document.removeEventListener('keydown', keys); previous?.focus({ preventScroll: true }) }
  }, [close])
  return <div className="modal-backdrop" onMouseDown={e => { if (e.target === e.currentTarget) close() }}><div className="download-dialog" role="dialog" aria-modal="true" aria-labelledby="download-title" ref={panel}>
    <header className="dialog-header"><div className="eyebrow"><i />Fort Atlas <span>/ Asset library</span></div><button ref={closeButton} className="icon-button" onClick={close} aria-label="Close downloads"><X size={19} /></button></header>
    <div className="dialog-title"><h2 id="download-title">Download assets</h2><p>{fort.title} <span>/</span> Historical reconstruction, c. 1674 CE</p></div>
    <div className="dialog-tabs" role="tablist" aria-label="Download category"><button id="model-tab" role="tab" aria-controls="asset-tab-content" aria-selected={tab === 'model'} onClick={() => { setTab('model'); setStarted('') }}><Box size={15} />3D environment</button><button id="files-tab" aria-controls="asset-tab-content" role="tab" aria-selected={tab === 'files'} onClick={() => { setTab('files'); setStarted('') }}><Archive size={15} />Supporting files</button></div>
    <div role="tabpanel" id="asset-tab-content" aria-labelledby={tab === 'model' ? 'model-tab' : 'files-tab'}>
    {tab === 'model' ? <div className="model-download"><div className="download-preview"><img src={fort.cover} alt={fort.coverAlt} /><span>PROJECT {fort.series.replace('NO. ', '')}</span></div><div className="file-heading"><div className="file-icon"><Box size={21} /></div><div><h3>{fort.title} environment</h3><code>{fort.glb}</code></div><span className="file-format">GLB 2.0</span></div>
      <dl className="download-facts"><div><dt>Triangles</dt><dd>{stats.triangles.toLocaleString()}</dd></div><div><dt>Materials</dt><dd>{stats.materials} PBR materials</dd></div><div><dt>Textures</dt><dd>{stats.embeddedTextures} embedded maps</dd></div><div><dt>Scale</dt><dd>1 unit = 1 metre</dd></div></dl><p className="asset-disclaimer">An interpretive exterior reconstruction with inferred superstructures. Review the historical notes before production use.</p>
      <a className="button primary download-main" href={`/assets/${fort.glb}`} download onClick={() => setStarted('GLB')}><ArrowDownToLine size={17} />Download GLB<span>{formatMB(stats.sizeBytes)}</span></a><a className="all-assets-link" href={`/assets/${fort.completeArchive}`} download onClick={() => setStarted('Complete archive')}><Package size={14} />Download complete archive <ArrowRight size={14} /></a>
    </div> : <div className="supporting-files">{availableFiles.map(f => <a href={`/assets/${f.url}`} download key={f.name} onClick={() => setStarted(f.name)}><f.Icon size={19} /><span><strong>{f.name}</strong><small>{f.detail}</small></span><em>{f.format}</em><ArrowDownToLine size={15} /></a>)}</div>}
    </div>{started && <div className="download-status" role="status"><Check size={14} />{started} download started.</div>}
  </div></div>
}