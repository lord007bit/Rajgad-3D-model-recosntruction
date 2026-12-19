import fs from 'node:fs'
import { chromium } from 'playwright'

const fort = process.argv[2] || 'rajgad'
const config = JSON.parse(fs.readFileSync('tools/forts.config.json', 'utf8'))
const cfg = config[fort]
if (!cfg) throw new Error(`Unknown fort "${fort}" — expected one of ${Object.keys(config).join(', ')}`)

const base = (process.env.ATLAS_URL || 'http://localhost:5173/') + (fort === 'rajgad' ? '' : `?fort=${fort}`)
const browser = await chromium.launch({ headless: true, args: ['--no-sandbox', '--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--disable-dev-shm-usage'] })
try {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1250 }, deviceScaleFactor: 1 })
  page.on('pageerror', e => console.error(e.message))
  let modelResponse
  page.on('response', response => { if (new URL(response.url()).pathname.endsWith('.glb')) modelResponse = response })
  await page.goto(base, { waitUntil: 'networkidle' })
  await page.getByRole('button', { name: 'Open 3D model', exact: true }).click()
  await page.waitForSelector('.model-stage[data-ready="true"]', { timeout: 120000 })
  if (!modelResponse || !modelResponse.ok() || new URL(modelResponse.url()).pathname !== `/assets/${cfg.glb}`) {
    throw new Error(`Viewer did not load the expected ${fort} GLB`)
  }
  await page.addStyleTag({ content: '.main-container{padding:0!important;max-width:none!important}.scene-stage{height:1080px!important}.viewer-shell{border:0!important}' })
  fs.mkdirSync('public/assets/' + cfg.renders, { recursive: true })
  for (const [i, name] of cfg.views.entries()) {
    await page.getByRole('button', { name: 'View ' + name, exact: true }).click()
    await page.locator('.scene-stage').scrollIntoViewIfNeeded()
    await page.waitForTimeout(1000)
    const image = await page.locator('.model-stage canvas').evaluate(el => el.toDataURL('image/jpeg', .96))
    const filename = `${String(i + 1).padStart(2, '0')}-${name.toLowerCase().replaceAll(' ', '-')}.jpg`
    fs.writeFileSync(`public/assets/${cfg.renders}/` + filename, Buffer.from(image.split(',')[1], 'base64'))
    console.log('Captured 1920 x 1080:', cfg.renders + '/' + filename)
  }
} finally {
  await browser.close()
}
