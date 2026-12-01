// QA-only screenshot capture. No signup, authentication, or database writes.
'use strict';

const { chromium } = require('playwright');
const fs = require('node:fs');

const output = 'review-screenshots';
fs.mkdirSync(output, { recursive: true });

async function readyPage(context) {
  const page = await context.newPage();
  await page.goto('http://127.0.0.1:8765/', { waitUntil: 'domcontentloaded' });
  await page.locator('#view-grid .grid').waitFor({ timeout: 45000 });
  const message = (await page.locator('#errorMsg').textContent()) || '';
  if (message.trim()) throw new Error('Preview could not load: ' + message.trim());
  return page;
}

async function shot(page, name, fullPage = false) {
  // The sheet and its backdrop animate for 250–300 ms. Wait for them to
  // settle so screenshots show the intended state rather than an in-flight frame.
  await page.waitForTimeout(450);
  const sheetIsOpen = await page.locator('#sheet').evaluate(el => el.classList.contains('open'));
  const shouldShowSheet = name.includes('week-');
  if (sheetIsOpen !== shouldShowSheet) {
    throw new Error('Unexpected sheet state for ' + name + ': open=' + sheetIsOpen);
  }
  await page.screenshot({ path: output + '/' + name + '.png', fullPage });
  console.log('Captured ' + name);
}

async function main() {
  const browser = await chromium.launch({ headless: true });
  try {
    const desktop = await browser.newContext({
      viewport: { width: 1440, height: 900 },
      deviceScaleFactor: 1,
    });
    const d = await readyPage(desktop);
    await shot(d, '01-desktop-grid', true);

    await d.locator('th.wk-head[data-week="1"]').click();
    await d.locator('.sheet.open').waitFor();
    await shot(d, '02-desktop-week-1');
    await d.locator('#closeSheet').click();

    await d.locator('th.wk-head[data-week="6"]').click();
    await d.locator('.sheet.open').waitFor();
    await shot(d, '03-desktop-week-6-minibyes');
    await d.locator('#closeSheet').click();

    await d.locator('.tab[data-tab="mypick"]').click();
    await d.getByText('Week 1 signups are not open yet.').waitFor();
    await shot(d, '04-desktop-closed-signup');

    await d.locator('.tab[data-tab="rules"]').click();
    await shot(d, '05-desktop-rules', true);

    const mobile = await browser.newContext({
      viewport: { width: 390, height: 844 },
      deviceScaleFactor: 1,
      isMobile: true,
      hasTouch: true,
    });
    const m = await readyPage(mobile);
    await shot(m, '06-phone-grid');

    await m.locator('th.wk-head[data-week="6"]').click();
    await m.locator('.sheet.open').waitFor();
    await shot(m, '07-phone-week-6-minibyes');
    await m.locator('#closeSheet').click();

    await m.locator('.tab[data-tab="mypick"]').click();
    await m.getByText('Week 1 signups are not open yet.').waitFor();
    await shot(m, '08-phone-closed-signup');

    await m.locator('.tab[data-tab="rules"]').click();
    await shot(m, '09-phone-rules', true);

    fs.writeFileSync(
      output + '/README.txt',
      'Big Ten Basketball 2027 visual QA from build branch.\n' +
      'Screenshots use live read-only public schedule data.\n' +
      'No users, picks, scores, Auth settings, or production Pages were changed.\n' +
      'This is a visual review package, not a live interactive deployment.\n'
    );
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
