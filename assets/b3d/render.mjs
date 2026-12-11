// Dựng phim Hoạt hình 3D bằng Three.js trong Chrome headless (bộ Node + Chrome của HyperFrames đi kèm app).
//   node render.mjs plan.full.json [--stills t1,t2,…] [--frames a-b]
// Môi trường: CCUT_CHROME = đường dẫn chrome-headless-shell, CCUT_PUPPETEER = thư mục puppeteer-core.
// Ra: <out_dir>/f_0000.jpg … (cả phim) hoặc <out_dir>/still_000.00.jpg (ảnh tĩnh). In "Fra:N" mỗi khung (app đọc tiến độ).
import http from 'http'; import fs from 'fs'; import path from 'path'; import {createRequire} from 'module'; import {fileURLToPath} from 'url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2); const planPath = path.resolve(argv[0]);
const opt = {}; for (let i = 1; i < argv.length; i += 2) opt[argv[i]] = argv[i + 1];
const PLAN = JSON.parse(fs.readFileSync(planPath, 'utf8'));
const OUT = PLAN.out_dir; fs.mkdirSync(OUT, {recursive: true});
const puppeteer = createRequire(import.meta.url)(process.env.CCUT_PUPPETEER);
const allow = [HERE, path.dirname(planPath), PLAN.parts_dir, PLAN.assets].map((p) => path.resolve(p) + path.sep);
const TYPES = {'.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.hdr': 'application/octet-stream', '.bin': 'application/octet-stream', '.gltf': 'model/gltf+json', '.ttf': 'font/ttf'};
const srv = http.createServer((q, r) => {
  let u = decodeURIComponent(q.url.split('?')[0]), p;
  if (u.startsWith('/f/')) { p = u.slice(3); if (/^[A-Za-z]:\//.test(p) === false && !p.startsWith('/')) p = '/' + p; p = path.resolve(p); }
  else p = path.join(HERE, u === '/' ? 'index.html' : u);
  if (!allow.some((a) => (p + path.sep).startsWith(a) || p.startsWith(a))) { r.writeHead(403); r.end(); return; }      // chỉ phát file của job
  fs.readFile(p, (e, d) => { if (e) { r.writeHead(404); r.end(); return; }
    r.writeHead(200, {'Content-Type': TYPES[path.extname(p).toLowerCase()] || 'application/octet-stream'}); r.end(d); });
});
await new Promise((ok) => srv.listen(0, '127.0.0.1', ok));
const port = srv.address().port;
const W = PLAN.w || 1080, H = PLAN.h || 1920;
const b = await puppeteer.launch({executablePath: process.env.CCUT_CHROME, headless: true, protocolTimeout: 600000,
  args: ['--use-angle=' + (process.env.CCUT_ANGLE || (process.platform === 'darwin' ? 'metal' : process.platform === 'win32' ? 'd3d11' : 'default')), '--enable-gpu',
         '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--no-proxy-server', '--mute-audio', '--disable-audio-output',
         `--window-size=${W},${H}`]});
let failed = false;
try {
  const pg = await b.newPage(); await pg.setViewport({width: W, height: H});
  pg.on('console', (m) => { const t = m.text(); if (/^(SIGNFIT|WARN|INFO|BUDGET)/.test(t)) console.log(t); });
  pg.on('pageerror', (e) => { console.log('Error: ' + e.message); failed = true; });
  const enc = (p) => '/f/' + path.resolve(p).replace(/\\/g, '/').split('/').map(encodeURIComponent).join('/').replace(/^\//, '');
  await pg.goto(`http://127.0.0.1:${port}/?plan=${encodeURIComponent(enc(planPath))}`);
  await pg.waitForFunction('window.ready === true || window.fail', {timeout: 600000});
  const fail = await pg.evaluate(() => window.fail || null); if (fail) throw new Error(fail);
  console.log('INFO GPU ' + await pg.evaluate(() => window.gpu));
  const NF = await pg.evaluate(() => window.NF), FPS = PLAN.fps || 24;
  const save = async (f, file) => { const u = await pg.evaluate((x) => window.renderAt(x), f); fs.writeFileSync(file, Buffer.from(u.slice(u.indexOf(',') + 1), 'base64')); };
  if (opt['--stills']) {
    for (const ts of opt['--stills'].split(',')) {
      const t = parseFloat(ts), f = Math.min(NF - 1, Math.round(t * FPS));
      const file = path.join(OUT, `still_${t.toFixed(2).padStart(6, '0')}.jpg`); await save(f, file); console.log('STILL ' + file);
    }
  } else {
    const [a, z] = (opt['--frames'] || `0-${NF - 1}`).split('-').map(Number);
    const hw = opt['--jpeg'] ? false : await pg.evaluate(() => window.encStart());
    if (hw) {                                                        // H.264 nén trong trình duyệt → <out_dir>/video.h264
      console.log('INFO nén H.264 ' + hw);
      const fd = fs.openSync(path.join(OUT, 'video.h264'), 'w'), put = (b) => { if (b) fs.writeSync(fd, Buffer.from(b, 'base64')); };
      for (let f = a; f <= z; f++) { put(await pg.evaluate((x) => window.encFrame(x), f)); console.log(`Fra:${f + 1}`); }
      put(await pg.evaluate(() => window.encEnd())); fs.closeSync(fd);
    } else {
      for (let f = a; f <= z; f++) { await save(f, path.join(OUT, `f_${String(f).padStart(4, '0')}.jpg`)); console.log(`Fra:${f + 1}`); }
    }
    for (const l of await pg.evaluate(() => window.signStats())) console.log(l);
    if (process.env.CCUT_PROF) console.log('INFO PROF ' + JSON.stringify(await pg.evaluate(() => window.prof())));
    console.log('DONE');
  }
} catch (e) { console.log('Error: ' + (e && e.message || e)); failed = true; }
await b.close(); srv.close();
process.exit(failed ? 1 : 0);
