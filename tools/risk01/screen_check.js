// Real browser check. NODE: node screen_check.js PAGE.html [SCREENSHOT_FOLDER]
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
(async () => {
  const browser = await chromium.launch();
  for (const [width, height] of [[1240, 860], [390, 844], [320, 720]]) {
    const page = await browser.newPage({viewport: {width, height}, deviceScaleFactor: 2});
    const errors = [];
    page.on('pageerror', e => errors.push(String(e)));
    page.on('request', r => { if (!r.url().startsWith('file:')) errors.push(r.url()); });
    await page.goto(pathToFileURL(process.argv[2]).href);
    const text = id => page.locator(id).innerText();
    assert.match(await text('#vrows'), /В резерве\s+61,2/);
    assert.match(await text('#vstate'), /открыты/);
    const seen = [];
    for (let i = 0; i < 7; i++) {
      await page.click('#next');
      seen.push((await text('#vrows')).match(/Капитал\s+([\d,]+)/)[1]);
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), String(width));
      if (i === 0) assert.match(await text('#vnote'), /не хватает свободных денег/);
      if (i === 2 && process.argv[3]) await page.screenshot({path: `${process.argv[3]}/${width}.png`, fullPage: true});
    }
    assert.deepEqual(seen, ['100', '94', '92', '96', '103', '104', '107']);
    assert.match(await text('#vrows'), /Свободно\s+107[\s\S]*просадка\s+9 из 50/);
    assert.match(await text('#title'), /\+6/);
    const crash = (await text('#crash')).match(/Остановлен|Открыт/g);
    assert.deepEqual(crash, ['Открыт', 'Открыт', ...Array(5).fill('Остановлен')]);
    await page.reload();
    assert.match(await text('#vrows'), /Свободно\s+107/);
    assert.deepEqual(errors, []);
    console.log(width, height, 'OK');
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
