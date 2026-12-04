// C-Cut · chạy thử film.js không cần trình duyệt (canvas giả) để bắt lỗi lúc chạy: node filmcheck.js <thư-mục-assets/iso> <film.js> <cue.json>
const fs = require('fs'), [A, F, CUEF] = process.argv.slice(2), noop = () => {};
const ctx = new Proxy({}, { get: (o, k) => k in o ? o[k] : k === 'measureText' ? () => ({ width: 100 }) : k === 'getTransform' ? () => ({ a: 1, d: 1, e: 0, f: 0 }) : /^create/.test(k) ? () => ({ addColorStop: noop }) : noop, set: (o, k, v) => { o[k] = v; return true; } });
global.window = global;
for (const f of ['lemo_engine.js', 'vnmap.js', 'filmkit.js', 'paperkit.js']) (0, eval)(fs.readFileSync(A + '/' + f, 'utf8'));
(0, eval)(fs.readFileSync(F, 'utf8'));
const cue = JSON.parse(fs.readFileSync(CUEF, 'utf8')), draw = FILMRUN({ width: 1080, height: 1920, getContext: () => ctx }, cue);
const errs = [];
for (let t = 0; t <= cue.dur; t += 0.5) { try { draw(t); } catch (e) { errs.push(`giây ${t.toFixed(1)}: ${(e.stack || String(e)).split('\n').slice(0, 2).join(' ')}`); if (errs.length > 4) break; } }
if (errs.length) { console.log(errs.join('\n')); process.exit(1); }
console.log('ok');
