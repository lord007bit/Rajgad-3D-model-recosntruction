import { useCallback, useEffect, useState } from 'react'
import { ArrowDownToLine, ArrowRight, ArrowUpRight, BookOpen, CalendarDays, ChevronRight, Compass, Layers3, MapPin, Menu, Mountain, X } from 'lucide-react'
import Viewer from './Viewer'
import Downloads from './Downloads'
import { Documentation, Inventory } from './Archive'
import type { AssetStats, Page, Structure, ViewIndex } from './data'
import statistics from '../public/assets/model-statistics.json'
import inventory from '../public/assets/structure-inventory.json'

const stats = statistics as AssetStats
const records: Structure[] = inventory
const navItems: { id: Page; name: string }[] = [{ id: 'explorer', name: 'Explorer' }, { id: 'inventory', name: 'Structure inventory' }, { id: 'documentation', name: 'Documentation' }]
const currentPage = (): Page => {
  const hash = window.location.hash.replace('#', '')
  return hash === 'inventory' || hash === 'documentation' ? hash : 'explorer'
}

function BrandMark({ small = false }: { small?: boolean }) {
  return <svg width={small ? 29 : 42} height={small ? 29 : 42} viewBox="0 0 46 46" fill="none" aria-hidden="true" className="brand-mark"><path d="M3 36.5 8 34l2-5.5 6.3-.8 2.6-10.5 5.2-2.5 1.5-5.2 4.3 1.1.7 9 5 3.3 1.7 8.7L43 36.5H3Z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" /><path d="m5.5 35 9.8-3.5 3.5-7.1 8.7-3.6 5.5 3.7.8 7.1 5.8 3.5M10 36.5l9.4-3.8 2.5-5.6 6.5-2.5 1.6 5.5 6.5 5.5M17.6 36.5l6.2-3.4 2.5-3.5 2.5 4.1 4.2 2.8M25.9 10.5V3.1l9 2.7-9 2.7" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" strokeLinecap="round" /><path d="M26.2 3.6 33 5.8l-6.8 2.1V3.6Z" fill="currentColor" /></svg>
}

export default function App() {
  const [page, setPage] = useState<Page>(currentPage)
  const [active, setActive] = useState<ViewIndex>(0)
  const [downloads, setDownloads] = useState(false)
  const [mobileMenu, setMobileMenu] = useState(false)
  const closeDownloads = useCallback(() => setDownloads(false), [])
  useEffect(() => {
    const change = () => { setPage(currentPage()); setMobileMenu(false); window.scrollTo({ top: 0, behavior: 'instant' }) }
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])
  useEffect(() => {
    document.title = `${page === 'explorer' ? 'Rajgad Fort' : page === 'inventory' ? 'Structure inventory' : 'Reconstruction notes'} | Fort Atlas`
  }, [page])
  const navigate = (next: Page) => {
    window.location.hash = next; setPage(next); setMobileMenu(false); window.scrollTo({ top: 0, behavior: 'instant' })
  }
  const openSection = (i: ViewIndex) => { setActive(i); navigate('explorer') }
  return <>
    <a className="skip-link" href="#main-content" onClick={e => { e.preventDefault(); document.getElementById('main-content')?.focus() }}>Skip to content</a>
    <header className="site-header"><div className="header-inner">
      <a href="#explorer" className="brand" aria-label="Fort Atlas home" onClick={() => { setActive(0); navigate('explorer') }}><BrandMark /><span className="brand-type"><strong>Fort Atlas</strong><small>DIGITAL HERITAGE</small></span></a>
      <nav className="desktop-nav" aria-label="Main navigation">{navItems.map(item => <a key={item.id} href={`#${item.id}`} className={page === item.id ? 'active' : ''} aria-current={page === item.id ? 'page' : undefined}>{item.id === 'explorer' && <Compass size={15} />}{item.name}</a>)}</nav>
      <div className="header-actions"><button className="button primary asset-button" onClick={() => { setDownloads(true); setMobileMenu(false) }}><ArrowDownToLine size={15} /><span>Download assets</span></button><button className="mobile-menu-button icon-button" aria-label={mobileMenu ? 'Close navigation' : 'Open navigation'} aria-expanded={mobileMenu} onClick={() => setMobileMenu(v => !v)}>{mobileMenu ? <X size={21} /> : <Menu size={21} />}</button></div>
    </div>{mobileMenu && <nav className="mobile-nav" aria-label="Mobile navigation">{navItems.map(item => <a href={`#${item.id}`} key={item.id} className={page === item.id ? 'active' : ''} onClick={() => navigate(item.id)}>{item.name}<ChevronRight size={15} /></a>)}</nav>}</header>
    <main id="main-content" className="main-container" tabIndex={-1}>
      {page === 'explorer' && <div className="page-enter">
        <section className="project-heading" aria-labelledby="project-title"><div className="project-identity"><div className="eyebrow"><i />Historical 3D reconstruction <span className="series-number">/ &nbsp; NO. 001</span></div><div className="title-line"><h1 id="project-title">Rajgad Fort</h1><span className="native-title" lang="mr">राजगड</span></div><div className="project-location"><MapPin size={14} /><span>Sahyadri Mountains, Maharashtra, India</span></div></div>
          <dl className="project-metadata"><div><dt><CalendarDays size={13} />Reference period</dt><dd>c. 1674 CE</dd></div><div><dt><Mountain size={15} />Summit elevation</dt><dd>1,376 <span>m</span></dd></div></dl>
        </section>
        <Viewer active={active} setActive={setActive} stats={stats} onDocumentation={() => navigate('documentation')} />
        <section className="project-context"><div className="context-copy"><div className="eyebrow"><i />About the reconstruction</div><h2>A mountain capital, restored in context.</h2><p>Explore Rajgad as an inhabited Maratha stronghold during the reign of Chhatrapati Shivaji Maharaj. Mapped foundations and mountain contours anchor an interpretation of its lost architecture.</p></div><div className="context-links"><button onClick={() => navigate('inventory')}><Layers3 size={19} /><span><strong>Structure inventory</strong><small>{stats.inventoryEntries} evidence-graded records</small></span><ArrowUpRight size={16} /></button><button onClick={() => navigate('documentation')}><BookOpen size={19} /><span><strong>Reconstruction notes</strong><small>Historical sources & methodology</small></span><ArrowUpRight size={16} /></button></div></section>
      </div>}
      {page === 'inventory' && <Inventory records={records} onExplore={openSection} />}
      {page === 'documentation' && <Documentation stats={stats} />}
    </main>
    <footer className="site-footer"><div className="footer-inner"><span className="footer-brand"><BrandMark small /><strong>Fort Atlas</strong><i />Digital Heritage Archive</span><button onClick={() => setDownloads(true)}>Project files <ArrowRight size={13} /></button><span className="footer-version">RGD.001 <i /> V1.0</span></div></footer>
    {downloads && <Downloads stats={stats} close={closeDownloads} />}
  </>
}