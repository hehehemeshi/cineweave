const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const dir = path.join(__dirname, 'out'); const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  for (const f of fs.readdirSync(dir).filter(f => f.endsWith('.svg'))) {
    const m = fs.readFileSync(path.join(dir, f), 'utf8').match(/width="(\d+)" height="(\d+)"/); await p.setViewportSize({ width: +m[1], height: +m[2] }); await p.goto('file://' + path.join(dir, f)); await p.screenshot({ path: path.join(dir, f.replace('.svg', '.png')) });
  }
  await b.close();
})();
