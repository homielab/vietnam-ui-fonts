// Screenshots sample.html in Edge, at 100% and 150% scaling.
import { chromium } from 'playwright'

const page = new URL('sample.html', import.meta.url).href
const browser = await chromium.launch({ channel: 'msedge' })
for (const scale of [1, 1.5]) {
  const tab = await browser.newPage({ viewport: { width: 1130, height: 900 }, deviceScaleFactor: scale })
  await tab.goto(page)
  await tab.evaluate(() => document.fonts.ready)
  await tab.screenshot({ path: `windows/edge-${scale * 100}.png`, fullPage: true })
}
await browser.close()
