import fs from 'node:fs'
import { chromium } from 'playwright'

const browser = await chromium.launch({ headless: true, args: ['--no-sandbox', '--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--disable-dev-shm-usage'] })
try {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1250 }, deviceScaleFactor: 1 })
  page.on('pageerror', e => console.error(e.message))
  await page.goto(process.env.ATLAS_URL || 'http://localhost:5173/', { waitUntil: 'networkidle' })
  await page.getByRole('button', { name: 'Open 3D model', exact: true }).click()
  await page.waitForSelector('.model-stage[data-ready="true"]', { timeout: 120000 })
  await page.addStyleTag({ content: '.main-container{padding:0!important;max-width:none!important}.scene-stage{height:1080px!important}.viewer-shell{border:0!important}' })
  fs.mkdirSync('public/assets/renders', { recursive: true })
  const names = ['Fort overview', 'Padmavati Machi', 'Sanjeevani Machi', 'Suvela Machi', 'Balekilla']
  for (const [i, name] of names.entries()) {
    await page.getByRole('button', { name: 'View ' + name, exact: true }).click()
    await page.locator('.scene-stage').scrollIntoViewIfNeeded()
    await page.waitForTimeout(1000)
    const image = await page.locator('.model-stage canvas').evaluate(el => el.toDataURL('image/jpeg', .96))
    const filename = `${String(i + 1).padStart(2, '0')}-${name.toLowerCase().replaceAll(' ', '-')}.jpg`
    fs.writeFileSync('public/assets/renders/' + filename, Buffer.from(image.split(',')[1], 'base64'))
    console.log('Captured 1920 x 1080:', filename)
  }
} finally {
  await browser.close()
}