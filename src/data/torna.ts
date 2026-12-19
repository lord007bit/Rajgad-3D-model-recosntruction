import type { Fort } from './types'
import stats from '../../public/assets/torna-model-statistics.json'
import inventory from '../../public/assets/torna-structure-inventory.json'

const names = ['Fort overview', 'Zunjar Machi', 'Budhla Machi', 'Summit Plateau', 'Entrance Approach']
const images = names.map((name, i) => `/assets/renders/torna/${String(i + 1).padStart(2, '0')}-${name.toLowerCase().replace(/ /g, '-')}.jpg`)
export const torna: Fort = {
  id: 'torna', title: 'Torna Fort', native: 'तोरणा', label: 'Torna', series: 'NO. 002', code: 'TRN.002',
  location: 'Sahyadri Mountains, Maharashtra, India', referencePeriod: 'c. 1674 CE', summitElevation: '1,403',
  heroHeading: 'Prachandagad: the immense fort.',
  heroText: 'A conceptual study of Torna under Chhatrapati Shivaji Maharaj. Synthetic terrain and speculative structures are not a surveyed replica or a production-ready reconstruction.',
  cover: images[0], coverAlt: 'Interpretive 3D model of Torna Fort', glb: 'torna_fort_historical.glb',
  completeArchive: 'torna-complete-archive.zip', inventoryCsv: '/assets/torna-structure-inventory.csv', textures: '/assets/textures/torna',
  evidence: ['Plan-derived', 'Typological'],
  views: names.map((name, i) => ({ name, subtitle: ['The mountain stronghold', 'Fortified ridge', 'The rocky machi', 'The upper enclosure', 'Bini and Kothi gateways'][i], image: images[i], kind: 'Interpretive model view', direction: name, description: 'An interpretive reconstruction; exact locations, forms and terrain require independent survey.' })),
  landmarks: [],
  references: [
    { number: '01', title: 'Torna Fort', publisher: 'Maharashtra Tourism', url: 'https://maharashtratourism.gov.in/fort/torna/', note: 'Historical context, gateways and principal features.' },
    { number: '02', title: 'Torna Fort', publisher: 'Wikipedia contributors', url: 'https://en.wikipedia.org/wiki/Torna_Fort', note: 'Published history, coordinates and summit elevation.' },
    { number: '03', title: 'Torna', publisher: 'Durgbharari', url: 'https://durgbharari.in/torna/', note: 'Marathi historical and site context.' },
  ],
  stats: stats as Fort['stats'], inventory: inventory as Fort['inventory'],
  docs: {
    history: { heading: 'Prachandagad in the Sahyadris', lead: 'Torna is associated with Shivaji Maharaj’s early expansion in 1646. The model takes approximately 1674 as its reference horizon.', plate: { src: images[0], alt: 'Interpretive 3D reconstruction of Torna', credit: 'Model view / interpretive reconstruction' }, sections: [{ heading: 'A working hill fort', paragraphs: ['The named gateways, machis and temples are documented features. Their precise appearance and the proposed occupied buildings are not established by the available sources.'] }] },
    geography: { heading: 'An interpreted mountain', lead: 'The mountain geometry is synthetic, not a measured digital elevation model.', facts: [{ label: 'Approximate origin', value: '18.2761 N, 73.6227 E' }, { label: 'Terrain extent', value: '2,944 x 2,304 m' }, { label: 'World units', value: 'Metres, Y-up' }, { label: 'Published summit elevation', value: '1,403 m' }], sections: [{ heading: 'Limits of the terrain', paragraphs: ['The ridge skeleton, perimeter and local relief are an interpretive synthesis rather than surveyed terrain. Normalising the summit does not establish faithful proportions or elevations elsewhere.'] }], note: 'Source accounts of the machi orientations differ; the layout requires verification against surveyed mapping.' },
    evidence: { lead: 'Documented names do not establish the precise 1674 appearance or location of each feature.', closing: ['Buildings, walls and terrain are hypotheses requiring specialist review. No game-engine collision, LODs, navigation or performance profiling is included.', 'The gallery images are captures of the exported GLB.'] },
    references: { lead: 'Historical accounts and regional architectural traditions inform this interpretive study.', note: 'These sources do not provide a complete measured 1674 plan. See the downloadable notes for limitations.' },
  },
}
