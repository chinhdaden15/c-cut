"""python -m thagent.iso check  <dự-án>                 kiểm iso_plan.json (cảnh phủ đủ câu, phần tử hợp lệ, từ "at" có trong lời)
   python -m thagent.iso stills <dự-án> [giây …]        ảnh tĩnh (mặc định ~10 mốc đều) → <dự-án>/iso_stills.jpg (Read để xem)
   python -m thagent.iso render <dự-án>                 xuất <dự-án>/iso_9x16.mp4 (giọng + nhạc nếu có)"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from . import build as B


def _job(pdir: Path, sp: dict):
    from ..hyper.job import Job
    return Job(sp, pdir / "hf_iso", pdir)


def stills(pdir: Path, ts: list[float] | None = None) -> Path:
    from ..hyper import compose, runtime
    sp = B.spec(pdir)
    j = _job(pdir, sp)
    proj = j.dir / "project"
    compose.build(j.spec, proj)
    if not ts and (pdir / "film.js").exists():          # phim: mỗi câu 2 mốc (giữa, gần cuối)
        sents, d = B.load_voice(pdir)
        ts = [0.3, 2.2] + [x for s in sents[1:] for x in (s["start"] + (s["end"] - s["start"]) * .45, s["end"] - .2)] + [d - 0.3]
        ts = [round(min(t, d - 0.1), 2) for t in ts][:20]
    if not ts:
        d = float(sp["duration"])
        ts = []
        for sc in sp["scenes"][1:]:                      # mỗi cảnh 1–2 mốc: giữa và gần cuối (đã vẽ xong)
            s, du = float(sc["start"]), float(sc["duration"])
            ts += [s + du * 0.55] + ([s + du - 0.4] if du > 4 else [])
        ts = [round(min(t, d - 0.1), 2) for t in ts][:16]
    base = proj / ".hyperframes" / "artifacts" / "snapshots"
    before = set(base.rglob("*.png")) if base.exists() else set()
    r = runtime.run_cli(["snapshot", "--at", ",".join(f"{t:.2f}" for t in ts), "."], cwd=proj, timeout=600)
    pngs = sorted((set(base.rglob("*.png")) if base.exists() else set()) - before, key=lambda p: p.name)
    if not pngs:
        raise SystemExit("không chụp được ảnh tĩnh:\n" + (r.stdout + r.stderr)[-1500:])
    from PIL import Image
    cols, tw, th = 4, 360, 640
    rows = -(-len(pngs) // cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
    for i, p in enumerate(pngs):
        sheet.paste(Image.open(p).convert("RGB").resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
    out = pdir / "iso_stills.jpg"
    sheet.save(out, quality=88)
    print(json.dumps({"stills": str(out), "times": ts}, ensure_ascii=False))
    return out


def render(pdir: Path, progress=print) -> Path:
    if (pdir / "film.js").exists():                 # phim Cartoon (skill minh-hoa): đã mua / miễn phí / còn lượt thử (1 lượt = 1 dự án)
        from ..license import require
        require("minh-hoa", pdir, progress)
    sp = B.spec(pdir)
    st = _job(pdir, sp).run(progress=progress, force=True, check=not (pdir / "film.js").exists())   # phim canvas: đã chạy thử bằng node + ảnh tĩnh, bỏ soát bố cục DOM
    out = Path(sp["output"]["path"])
    if not out.exists():
        raise SystemExit(f"không xuất được: {st}")
    return out


def main(argv=None):
    a = list(argv if argv is not None else sys.argv[1:])
    if len(a) < 2:
        print(__doc__); return 2
    cmd, pdir = a[0], Path(a[1])
    try:
        if cmd == "check":
            sp = B.spec(pdir)
            print(json.dumps({"ok": True, "scenes": len(sp["scenes"]) - 1, "duration": round(sp["duration"], 1)}, ensure_ascii=False))
        elif cmd == "stills":
            stills(pdir, [float(x) for x in a[2:]] or None)
        elif cmd == "render":
            print(render(pdir))
        else:
            print(__doc__); return 2
    except B.PlanError as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False)); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
