// node render.mjs <webdir> stills t1,t2 outdir | video out.mp4 fromFrame toFrame
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
const require = createRequire(process.env.KIT_NM + '/');
const { chromium } = require('playwright');
const [, , WEB, mode, a, b, c] = process.argv;
const ROOT = path.resolve(WEB);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.woff2': 'font/woff2', '.json': 'application/json' };
const server = http.createServer((req, res) => {
  const p = path.resolve(ROOT, '.' + path.posix.normalize('/' + decodeURIComponent(req.url.split('?')[0])));
  if (!p.startsWith(ROOT)) { res.writeHead(403); return res.end(); }
  fs.readFile(p, (e, d) => { if (e) { res.writeHead(404); return res.end(); } res.writeHead(200, { 'content-type': types[path.extname(p)] || 'application/octet-stream' }); res.end(d); });
}).listen(0, '127.0.0.1');
await new Promise(r => server.once('listening', r));
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
page.on('pageerror', e => console.log('[pageerror]', e.message));
page.on('console', m => { if (m.type() === 'error') console.log('[console]', m.text()); });
await page.goto(`http://127.0.0.1:${server.address().port}/index.html?scale=${process.env.SCALE || 0.75}`);
await page.waitForFunction(() => window.ready, null, { timeout: 120000 });
await page.evaluate(() => window.ready);
const t0 = Date.now();
if (mode === 'thumb') {
  const d = await page.evaluate(t => window.thumb(t), Number(a));
  fs.writeFileSync(b, Buffer.from(d.split(',')[1], 'base64'));
} else if (mode === 'stills') {
  fs.mkdirSync(b, { recursive: true });
  for (const t of a.split(',').map(Number)) {
    const d = await page.evaluate(t => window.renderAt(t), t);
    fs.writeFileSync(path.join(b, `s_${t.toFixed(2)}.jpg`), Buffer.from(d.split(',')[1], 'base64'));
  }
} else {
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', a], { stdio: ['pipe', 'inherit', 'inherit'] });
  const f0 = Number(b), f1 = Number(c);
  for (let f = f0; f < f1; f++) {
    const d = await page.evaluate(t => window.renderAt(t), f / 30);
    if (!ff.stdin.write(Buffer.from(d.split(',')[1], 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
    if ((f - f0) % 60 === 0) console.log(`frame ${f} (${((Date.now() - t0) / 1000 / (f - f0 + 1)).toFixed(2)} s/quadro)`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
}
console.log('ok em', ((Date.now() - t0) / 1000).toFixed(1), 's');
await browser.close(); server.close();
