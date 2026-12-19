import { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { Aperture, ArrowUpRight, Box, Camera, Check, ChevronDown, ChevronLeft, ChevronRight, CircleHelp, Hand, Image, Info, Layers3, LoaderCircle, MapPin, Maximize, Minimize, Minus, Mouse, MousePointer2, Pause, Play, Plus, RotateCcw, Scan, X } from 'lucide-react'
import { digits, type Fort, type ViewIndex, type ViewMode } from './data'
import type { ModelActions } from './ModelStage'

const ModelStage = lazy(() => import('./ModelStage'))
const modeItems = [
  { key: 'cinematic' as const, name: 'Cinematic view', note: 'Interpretive landscape plates', Icon: Aperture },
  { key: 'model' as const, name: '3D model', note: 'Orbit the actual GLB environment', Icon: Box },
  { key: 'clay' as const, name: 'Clay study', note: 'Inspect the architectural geometry', Icon: Layers3 },
]
const clamp = (n: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, n))
type Props = { active: ViewIndex; setActive: (i: ViewIndex) => void; fort: Fort; onDocumentation: () => void }

export default function Viewer({ active, setActive, fort, onDocumentation }: Props) {
  const { views, landmarks: markers, stats } = fort
  const [mode, setMode] = useState<ViewMode>('cinematic')
  const [menu, setMenu] = useState(false)
  const [info, setInfo] = useState(false)
  const [help, setHelp] = useState(false)
  const [landmarks, setLandmarks] = useState(false)
  const [tour, setTour] = useState(false)
  const [full, setFull] = useState(false)
  const [zoom, setZoom] = useState(1)
  const [pan, setPan] = useState({ x: 0, y: 0 })
  const [frame, setFrame] = useState({ w: 1440, h: 490 })
  const [ratio, setRatio] = useState(2.4)
  const [dragging, setDragging] = useState(false)
  const [modelReady, setModelReady] = useState(false)
  const stage = useRef<HTMLDivElement>(null)
  const modeMenu = useRef<HTMLDivElement>(null)
  const shell = useRef<HTMLDivElement>(null)
  const modelRef = useRef<ModelActions>(null)
  const drag = useRef<{ x: number; y: number; px: number; py: number } | null>(null)
  const view = views[active]
  const imageWidth = Math.max(frame.w, frame.h * ratio) * zoom
  const imageHeight = imageWidth / ratio
  const boundX = Math.max(0, (imageWidth - frame.w) / 2)
  const boundY = Math.max(0, (imageHeight - frame.h) / 2)
  const modeItem = modeItems.find(item => item.key === mode)!
  const choose = useCallback((index: ViewIndex) => {
    setActive(index); setZoom(1); setPan({ x: 0, y: 0 }); setInfo(false); setHelp(false); setMenu(false)
  }, [setActive])
  const step = useCallback((direction: number) => choose(((active + direction + views.length) % views.length) as ViewIndex), [active, choose, views.length])
  const selectMode = (value: ViewMode) => {
    if ((mode === 'cinematic') !== (value === 'cinematic')) setModelReady(false)
    setMode(value); setMenu(false); setInfo(false); setHelp(false); setTour(false)
  }
  const changeZoom = useCallback((direction: number) => {
    if (mode === 'cinematic') setZoom(v => clamp(Math.round((v + direction * 0.2) * 100) / 100, 1, 3))
    else modelRef.current?.zoom(direction > 0 ? 0.8 : 1.25)
  }, [mode])
  const reset = () => {
    if (mode === 'cinematic') { setZoom(1); setPan({ x: 0, y: 0 }) } else modelRef.current?.reset()
  }
  const toggleFull = useCallback(async () => {
    if (document.fullscreenElement) { await document.exitFullscreen(); setFull(false) }
    else if (full) setFull(false)
    else {
      try { if (!shell.current?.requestFullscreen) throw new Error('fallback'); await shell.current.requestFullscreen(); setFull(true) }
      catch { setFull(true) }
    }
    setMenu(false)
  }, [full])

  useEffect(() => {
    const el = stage.current
    if (!el) return
    const resize = new ResizeObserver(entries => { const box = entries[0].contentRect; setFrame({ w: box.width, h: box.height }) })
    resize.observe(el); return () => resize.disconnect()
  }, [])
  useEffect(() => {
    const onChange = () => setFull(!!document.fullscreenElement)
    document.addEventListener('fullscreenchange', onChange)
    return () => document.removeEventListener('fullscreenchange', onChange)
  }, [])
  useEffect(() => {
    if (!full) return
    const prev = document.body.style.overflow; document.body.style.overflow = 'hidden'
    return () => { document.body.style.overflow = prev }
  }, [full])
  useEffect(() => {
    if (!tour) return
    const timer = setTimeout(() => step(1), 6500)
    return () => clearTimeout(timer)
  }, [tour, step])
  useEffect(() => {
    if (!menu) return
    const close = (event: PointerEvent) => { if (!modeMenu.current?.contains(event.target as Node)) setMenu(false) }
    document.addEventListener('pointerdown', close); return () => document.removeEventListener('pointerdown', close)
  }, [menu])
  useEffect(() => {
    const keys = (event: KeyboardEvent) => {
      if (document.querySelector('[role="dialog"]') || (event.target instanceof HTMLElement && ['INPUT', 'SELECT', 'TEXTAREA'].includes(event.target.tagName))) return
      if (event.key === 'Escape') { setMenu(false); setInfo(false); setHelp(false); setFull(false); setTour(false) }
      const focused = shell.current?.contains(document.activeElement) || full
      if (!focused) return
      if (event.key === 'ArrowLeft') { event.preventDefault(); step(-1) }
      if (event.key === 'ArrowRight') { event.preventDefault(); step(1) }
      if (event.key === '+' || event.key === '=') changeZoom(1)
      if (event.key === '-') changeZoom(-1)
      if (event.key.toLowerCase() === 'f') void toggleFull()
    }
    window.addEventListener('keydown', keys); return () => window.removeEventListener('keydown', keys)
  }, [step, changeZoom, toggleFull, full])
  useEffect(() => {
    const el = stage.current
    if (!el || mode !== 'cinematic') return
    const wheel = (event: WheelEvent) => {
      if ((event.target as HTMLElement).closest('button, .scene-panel, .mode-menu')) return
      event.preventDefault(); setTour(false)
      setZoom(v => clamp(v - event.deltaY * .0014, 1, 3))
    }
    el.addEventListener('wheel', wheel, { passive: false }); return () => el.removeEventListener('wheel', wheel)
  }, [mode])
  const stopTourChoose = (i: ViewIndex) => { setTour(false); choose(i) }

  return <section className="workspace" aria-label="Reconstruction explorer">
    <div className={`viewer-shell${full ? ' is-fullscreen' : ''}`} ref={shell} tabIndex={0} aria-label="Scene viewer">
      <div className={`scene-stage${dragging ? ' is-dragging' : ''}`} ref={stage}>
        {mode === 'cinematic' ? <div className="cinematic-stage" onPointerDown={e => {
          if (e.button !== 0) return
          shell.current?.focus({ preventScroll: true }); setTour(false)
          drag.current = { x: e.clientX, y: e.clientY, px: clamp(pan.x, -boundX, boundX), py: clamp(pan.y, -boundY, boundY) }
          e.currentTarget.setPointerCapture(e.pointerId); setDragging(true)
        }} onPointerMove={e => {
          if (!drag.current) return
          setPan({ x: clamp(drag.current.px + e.clientX - drag.current.x, -boundX, boundX), y: clamp(drag.current.py + e.clientY - drag.current.y, -boundY, boundY) })
        }} onPointerUp={() => { drag.current = null; setDragging(false) }} onPointerCancel={() => { drag.current = null; setDragging(false) }} onDoubleClick={() => setZoom(v => v > 1.1 ? 1 : 1.65)}>
          <div className="image-position" style={{ width: imageWidth, height: imageHeight, transform: `translate(calc(-50% + ${clamp(pan.x, -boundX, boundX)}px), calc(-50% + ${clamp(pan.y, -boundY, boundY)}px))` }}>
            <img key={active} className="scene-image" src={view.image} alt={`Interpretive historical view of ${view.name} at ${fort.title}, circa 1674 CE`} draggable={false} onLoad={e => setRatio(e.currentTarget.naturalWidth / e.currentTarget.naturalHeight)} />
            {landmarks && active === 0 && markers.map(m => <button className="landmark" key={m.i} style={{ left: `${m.x}%`, top: `${m.y}%` }} onPointerDown={e => e.stopPropagation()} onClick={() => stopTourChoose(m.i as ViewIndex)}><span />{views[m.i].name}<ArrowUpRight size={12} /></button>)}
          </div>
        </div> : <Suspense fallback={<div className="model-loading"><LoaderCircle className="spin" />Preparing 3D viewer</div>}><ModelStage fort={fort} ref={modelRef} active={active} stats={stats} clay={mode === 'clay'} onReady={setModelReady} onBack={() => selectMode('cinematic')} /></Suspense>}
        <div className="scene-shade" />
        <div className="scene-topline">
          <div className="mode-picker" ref={modeMenu}>
            <button className={`glass-button mode-trigger${menu ? ' pressed' : ''}`} aria-haspopup="menu" aria-expanded={menu} onClick={() => { setMenu(v => !v); setInfo(false); setHelp(false) }}><modeItem.Icon size={15} /><span>{modeItem.name}</span><ChevronDown size={13} className={menu ? 'turn' : ''} /></button>
            {menu && <div className="mode-menu" role="menu" aria-label="Viewer mode">{modeItems.map(item => <button key={item.key} role="menuitemradio" aria-checked={mode === item.key} onClick={() => selectMode(item.key)}><item.Icon size={18} /><span><strong>{item.name}</strong><small>{item.note}</small></span>{mode === item.key && <Check size={15} className="accent" />}</button>)}</div>}
          </div>
          <div className="top-tools"><button className={`glass-button square${info ? ' pressed' : ''}`} aria-label="About this viewpoint" title="About this viewpoint" aria-expanded={info} onClick={() => { setInfo(v => !v); setMenu(false); setHelp(false) }}><Info size={16} /></button><button className="glass-button square" title={full ? 'Exit fullscreen' : 'Enter fullscreen'} aria-label={full ? 'Exit fullscreen' : 'Enter fullscreen'} onClick={() => void toggleFull()}>{full ? <Minimize size={17} /> : <Maximize size={17} />}</button></div>
        </div>
        {info && <aside className="scene-panel"><div className="flex items-center justify-between"><span className="eyebrow">View notes</span><button className="icon-button" aria-label="Close view notes" onClick={() => setInfo(false)}><X size={16} /></button></div><h3>{view.name}</h3><p>{view.description}</p><div className="panel-note">{mode === 'cinematic' ? fort.id === 'torna' ? 'These views are captures of the interpretive GLB.' : 'Cinematic views are interpretive illustrations, not renders of the downloadable model.' : 'This live view displays the geometry and materials of the downloadable GLB.'}</div><button className="text-link" onClick={onDocumentation}>Reconstruction notes <ArrowUpRight size={14} /></button></aside>}
        {help && <aside className="scene-panel controls-panel"><div className="flex items-center justify-between"><span className="eyebrow">Viewer controls</span><button className="icon-button" aria-label="Close viewer controls" onClick={() => setHelp(false)}><X size={16} /></button></div><h3>Explore the scene</h3><dl><div><dt>{mode === 'cinematic' ? 'Pan the image' : 'Orbit the model'}</dt><dd>Drag</dd></div><div><dt>Zoom</dt><dd>Scroll / + / -</dd></div><div><dt>Change viewpoint</dt><dd>Left / Right</dd></div><div><dt>Fullscreen</dt><dd>F</dd></div><div><dt>{mode === 'cinematic' ? 'Quick zoom' : 'Set orbit center'}</dt><dd>Double-click</dd></div></dl><p>Click the scene to use keyboard shortcuts.</p></aside>}
        <div className="scene-bottomline">
          <div className="scene-caption" key={active}><div className="plate-index"><i />VIEWPOINT {digits(active + 1)} <span>/ {digits(views.length)}</span></div><h2>{view.name}</h2><p>{view.kind}</p></div>
          <div className="zoom-tools"><button title="Zoom out" aria-label="Zoom out" disabled={mode === 'cinematic' && zoom <= 1} onClick={() => changeZoom(-1)}><Minus size={16} /></button><button title="Reset viewpoint" className="zoom-reset" aria-label="Reset viewpoint" onClick={reset}><RotateCcw size={14} /></button><button title="Zoom in" aria-label="Zoom in" disabled={mode === 'cinematic' && zoom >= 3} onClick={() => changeZoom(1)}><Plus size={17} /></button></div>
        </div>
      </div>
      <div className="viewer-toolbar">
        <div className="gesture-hints"><span><Hand size={14} />Drag to {mode === 'cinematic' ? 'pan' : 'orbit'}</span><i /><span><Mouse size={14} />Scroll to zoom</span><button title="Viewer controls" aria-label="Viewer controls" onClick={() => { setHelp(v => !v); setInfo(false); setMenu(false) }}><CircleHelp size={13} /></button></div>
        <div className="viewer-actions">
          {mode === 'cinematic' ? <button className={landmarks && active === 0 ? 'selected' : ''} aria-pressed={active === 0 && markers.length ? landmarks : info} onClick={() => { if (active === 0 && markers.length) setLandmarks(v => !v); else setInfo(v => !v) }}><MapPin size={14} />{active === 0 && markers.length ? 'Landmarks' : 'View notes'}{active === 0 && markers.length > 0 && <span className={`tiny-toggle${landmarks ? ' on' : ''}`} />}</button> : <button disabled={!modelReady} onClick={() => modelRef.current?.capture()}><Camera size={14} />Save render</button>}
          <i /><button className="open-model" onClick={() => selectMode(mode === 'cinematic' ? 'model' : 'cinematic')}>{mode === 'cinematic' ? <Box size={15} /> : <Image size={15} />}{mode === 'cinematic' ? 'Open 3D model' : 'Cinematic view'}<ArrowUpRight size={13} /></button>
        </div>
      </div>
    </div>
    <section className="viewpoints" aria-labelledby="viewpoints-title">
      <div className="viewpoints-heading"><div className="flex items-center gap-3"><Scan size={17} className="muted" /><h2 id="viewpoints-title">Viewpoints</h2><span className="scene-count">{digits(views.length)}</span></div><div className="tour-controls"><button className={`tour-button${tour ? ' running' : ''}`} onClick={() => { setTour(v => !v); setMode('cinematic'); setInfo(false); setHelp(false) }}>{tour ? <Pause size={12} /> : <Play size={12} />}{tour ? 'Pause tour' : 'Play tour'}</button><i /><button className="icon-button" aria-label="Previous viewpoint" onClick={() => { setTour(false); step(-1) }}><ChevronLeft size={18} /></button><button className="icon-button" aria-label="Next viewpoint" onClick={() => { setTour(false); step(1) }}><ChevronRight size={18} /></button></div></div>
      <div className="contact-sheet">{views.map((item, i) => <button key={item.name} className={`view-thumbnail${active === i ? ' active' : ''}`} aria-label={`View ${item.name}`} aria-pressed={active === i} onClick={() => stopTourChoose(i as ViewIndex)}>
        <img src={item.image} alt="" draggable={false} /><span className="thumbnail-shade" /><span className="thumb-index">{digits(i + 1)}</span>{active === i && <span className="selected-mark"><Check size={11} strokeWidth={3} /></span>}<span className="thumb-name">{item.name}</span><span className="thumb-arrow"><ArrowUpRight size={15} /></span>{tour && active === i && <span className="tour-progress" />}
      </button>)}</div>
    </section>
    <div className="viewer-footnote"><MousePointer2 size={12} /><span>Select a viewpoint to explore the fort's four principal sections.</span></div>
  </section>
}