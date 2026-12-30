// Dựng lại MỘT PHẦN composition (dùng bởi render.py): node partial.mjs <job.json>
// job = {kit, comp, ranges:[[f0,f1]], out, every, concurrency, quality, gl}
// → <out>/sua/<frame>.jpg (đoạn sửa) + <out>/soat/<frame>.jpg (mỗi `every` khung một ảnh, để soát phần không sửa) + <out>/info.json
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const job = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const req = createRequire(path.join(job.kit, "package.json"));
const { bundle } = req("@remotion/bundler");
const { openBrowser, selectComposition, renderFrames } = req("@remotion/renderer");

const chromiumOptions = job.gl ? { gl: job.gl } : {};
const serveUrl = await bundle({ entryPoint: path.join(job.kit, "src", "index.ts"), rootDir: job.kit, rspack: true });
const browser = await openBrowser("chrome", { chromiumOptions });
try {
  const composition = await selectComposition({ serveUrl, id: job.comp, inputProps: {}, puppeteerInstance: browser, chromiumOptions, timeoutInMilliseconds: 180000 });
  const info = { frames: composition.durationInFrames, width: composition.width, height: composition.height };
  fs.writeFileSync(path.join(job.out, "info.json"), JSON.stringify(info));
  if (job.soat) {                                                    // đo khối đè nhau: kit/src/kit/soat.tsx in kết quả ra console
    const ra = new Map();
    await renderFrames({
      serveUrl, composition, inputProps: { soat: true }, puppeteerInstance: browser, chromiumOptions, frameRange: [0, info.frames - 1], everyNthFrame: job.every, scale: 0.25,
      outputDir: null, imageFormat: "jpeg", jpegQuality: job.quality, concurrency: job.concurrency, timeoutInMilliseconds: 180000, onStart: () => undefined, onFrameUpdate: () => undefined, onFrameBuffer: () => undefined,
      onBrowserLog: (l) => { const i = l.text.indexOf("@@KHOI "); if (i >= 0) { const [f, r] = JSON.parse(l.text.slice(i + 7)); ra.set(f, r); } },
    });
    fs.writeFileSync(path.join(job.out, "khoi.json"), JSON.stringify([...ra].sort((a, b) => a[0] - b[0])));
  } else if (job.frames === info.frames) {
    const pass = async (dir, frameRange, everyNthFrame) => {
      fs.mkdirSync(path.join(job.out, dir), { recursive: true });
      await renderFrames({
        serveUrl, composition, inputProps: {}, puppeteerInstance: browser, chromiumOptions, frameRange, everyNthFrame,
        outputDir: null, imageFormat: "jpeg", jpegQuality: job.quality, concurrency: job.concurrency, timeoutInMilliseconds: 180000,
        onStart: () => undefined, onFrameUpdate: () => undefined,
        onFrameBuffer: (buf, f) => fs.writeFileSync(path.join(job.out, dir, `${f}.jpg`), buf),
      });
    };
    await pass("soat", [0, info.frames - 1], job.every);
    for (const [a, b] of job.ranges) await pass("sua", [a, Math.min(b, info.frames - 1)], 1);
  }
} finally {
  await browser.close({ silent: true });
}
process.exit(0);
