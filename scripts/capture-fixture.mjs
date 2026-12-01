// Regenerate the illustrative screenshots shipped with the simulated checks.
import { chromium } from '@playwright/test'
import { mkdir } from 'node:fs/promises'
const browser = await chromium.launch({
  executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH || undefined,
})
try {
  await mkdir('public/evidence', { recursive: true })
  const cases = [
    [
      'checkout',
      760,
      'Delivery details',
      '<label>Email address</label><p class="field">shopper@example.test</p><label>Delivery address</label><p class="field">24 Willow Lane, Greenfield</p><button>Continue</button>',
    ],
    [
      'mobile',
      375,
      'Shop the collection',
      '<div class="shelf"><article>01<br><strong>Canvas tote</strong></article><article>02<br><strong>Ceramic cup</strong></article><article>03<br><strong>Tea towel</strong></article></div>',
    ],
    [
      'image',
      760,
      'Canvas tote',
      "<div class=\"shelf\"><article><img alt=\"\" src=\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='100'%3E%3Cpath fill='none' stroke='%238e7c62' stroke-width='6' d='M44 45v-17q15-25 32 0v17'/%3E%3Cpath fill='%23cebb9d' d='M25 35h70l5 62H20z'/%3E%3C/svg%3E\"></article><div><strong>Everyday canvas tote</strong><p>Natural · $24.00</p></div></div>",
    ],
  ]
  for (const [id, width, title, body] of cases) {
    const page = await browser.newPage({ viewport: { width, height: 350 } })
    await page.setContent(
      '<style>*{box-sizing:border-box}body{margin:0;background:#f7f5ed;color:#24372f;font:16px Arial}header{background:#263d33;color:white;padding:16px 24px;font-weight:bold}main{padding:18px 24px}small,label{font-size:12px}h1{font:32px Georgia;margin:10px 0 18px}.field{border:1px solid #aab4a8;padding:8px;margin:3px 0 8px;max-width:450px;background:white}button{background:#2b493c;color:white;padding:10px 30px;border:none}.shelf{display:flex;gap:9px;width:399px;align-items:center}article{flex:1;background:#e6dfcc;padding:18px 10px;line-height:2.5}</style><header>FIELD GOODS</header><main><small>Storefront / ' +
        id +
        '</small><h1>' +
        title +
        '</h1>' +
        body +
        '</main>',
    )
    await page.screenshot({ path: 'public/evidence/' + id + '.png' })
    await page.close()
  }
} finally {
  await browser.close()
}
