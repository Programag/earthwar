// usage: node shoot.js <outdir> [frames comma list | all] [w] [h]
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const ROOT = __dirname;
const [outDir, which = 'all', w = '1280', h = '720'] = process.argv.slice(2);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  fs.readFile(p, (e, d) => {
    if (e) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'text/plain' }); res.end(d);
  });
}).listen(8765, async () => {
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: +w, height: +h } });
  page.on('console', m => { if (m.type() === 'error' && !m.text().includes('404')) console.log('console:', m.text()); });
  page.on('pageerror', e => { console.log('pageerror:', e.message); process.exit(1); });
  await page.goto(`http://localhost:8765/film2.html?job=${process.env.JOB}`);
  await page.waitForFunction('window.ready === true', null, { timeout: 900000 });
  const n = await page.evaluate('window.frameCount');
  const list = which === 'all' ? [...Array(n).keys()] : which.split(',').map(Number);
  const t0 = Date.now();
  for (const i of list) {
    const r = await page.evaluate(i => window.renderFrame(i), i);
    fs.writeFileSync(path.join(outDir, `c_${String(i).padStart(4, '0')}.png`), Buffer.from(r.color.split(',')[1], 'base64'));
    fs.writeFileSync(path.join(outDir, `d_${String(i).padStart(4, '0')}.png`), Buffer.from(r.depth.split(',')[1], 'base64'));
    if (i % 25 === 0) console.log('frame', i, ((Date.now() - t0) / 1000).toFixed(1) + 's');
  }
  await browser.close(); server.close();
});
