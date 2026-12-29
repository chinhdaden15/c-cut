"""Ảnh tĩnh xem trước (không render video): vẽ đúng như renderer tại các frame chỉ định.

python -m thagent.stills <project> [frame ...]     # không truyền frame → tự lấy điểm nhấn + đầu mỗi cảnh MG
Ghi: projects/<id>/stills/f_<frame>.jpg và contact sheet projects/<id>/stills/sheet.jpg
"""
from __future__ import annotations

import json
import subprocess
import sys

import cv2
import numpy as np

from . import imgio
from . import mg as MG, pipeline as P, render as R, timeline as T
from .typography import draw_group

W, H = 1080, 1920


def _grab(path: str, src_frame: int, gray=False) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{src_frame / 30:.4f}", "-i", path, "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "gray" if gray else "rgb24", "-"], capture_output=True).stdout
    shape = (H, W) if gray else (H, W, 3)
    return np.frombuffer(raw, np.uint8).reshape(shape).astype(np.float32) / 255


def render_stills(pid: str, frames: list[int] | None = None) -> list[str]:
    global W, H
    c = P.Ctx(pid)
    pl = c.project.plan
    from . import neon as _NE
    _NE.set_style(pl)                                # ảnh duyệt đúng phong cách chữ sẽ dựng
    from . import th_rules as TR
    if TR.apply(pl, c.project.words, c.dir):
        c.save()
    W, H = pl.width, pl.height                       # khung dựng thật (ngang / dọc theo clip gốc)
    from . import captions_th as CAP
    caps = CAP.chunks(pl, c.project.words, CAP.load_phrases(c.dir)) if pl.captions else None
    R.use_frame(W, H, bool(caps))
    T.build_mapping(pl)
    from .channels import theme
    theme(pl.mg, c.dir)
    anchors = json.loads(c.path("work", "anchors.json").read_text())
    from . import callouts as _CO
    _CO.attach_objects(anchors, c.path("work", "gaze.json"), pl.fps)
    atl = R.timeline_anchors(pl, anchors)
    from . import stage as _STG
    _STG.fit_zoom(pl, atl, pl.height)
    from . import layouts as _LY
    _LY.set_anchors(pl, atl)
    pos = R.resolve_layout(pl, atl, W, H)
    cards = [v for v in pl.visuals if v.enabled and v.status == "ready" and v.file]
    cpos = {v.id: R.card_layout(pl, v, atl, W, H) for v in cards}
    from . import callouts as CO
    cos = [x for x in pl.callouts if x.get("enabled", True)]
    colay = CO.layout_all(pl, atl, W, H)
    from . import mg2 as MG2
    OV = None
    if pl.mg2:                                       # cảnh MG2: render 1 lần (lưu đệm — lúc xuất video dùng lại), lấy khung từ đó
        from .hyper.overlay import Overlays
        try:
            OV = Overlays(MG2.prerender(pl, c.path("work", "x").parent, atl, print), W, H, pl.fps)
        except Exception as e:                       # cảnh lỗi → vẫn ra ảnh tĩnh phần còn lại, báo lỗi để sửa
            print(f"LỖI dựng cảnh MG2: {str(e)[:600]}")
    cov2 = MG2.covers(pl)
    if not frames:
        frames = sorted({g.hit + 4 for g in pl.text_groups if g.enabled} |
                        {int(s["start"]) + min(60, (int(s["end"]) - int(s["start"])) * 2 // 3) for s in pl.mg2 if s.get("enabled", True)} |
                        {int(x["end"]) - CO.EXIT - 4 for x in cos} |
                        {sc["start"] + 25 for m in pl.mg for sc in m["scenes"]})
    out_dir = c.path("stills", "x").parent
    for old in out_dir.glob("*.jpg"):
        old.unlink()
    files, thumbs = [], []
    for f in frames:
        f = max(0, min(f, pl.duration_frames - 1))
        sf = T.tl_to_src_frame(pl, f)
        base = _grab(c.project.proxy, sf)
        a = _grab(str(c.path("work", "alpha.mp4")), sf, gray=True)[..., None]
        z, zcx, zcy = R.zoom_at(pl, f)
        if z > 1.0005:
            M = np.float32([[z, 0, (1 - z) * zcx * W], [0, z, (1 - z) * zcy * H]])
            base = cv2.warpAffine(base, M, (W, H), borderMode=cv2.BORDER_REFLECT)
            a = cv2.warpAffine(a[..., 0], M, (W, H))[..., None]
        base, a2, _lay, lk = _LY.apply(pl, f, base, a[..., 0])       # khung thẻ / chia đôi / pip — như lúc dựng
        a = a2[..., None]
        bh = np.zeros((H, W, 4), np.float32); fr = bh.copy()
        full2 = any(x <= f < y for x, y in cov2) or lk > 0.3
        if OV:
            hg = OV.rgba(f / pl.fps, "front")
            if hg is not None:
                hk = _LY.hien_do_hoa(pl, f, _lay, lk)
                fr[..., :3] = hg[..., :3] * (hg[..., 3:4] * hk)
                fr[..., 3] = hg[..., 3] * hk
        for v in cards:
            R.draw_card(bh if v.zone == "above_head" else fr, v, f, *cpos[v.id])
        capcur, gshift = None, {}
        if caps and not full2:
            busy = any(x["start"] <= f < x["end"] for x in cos) or any(
                m.get("enabled", True) and not MG2.full(m) and int(m["start"]) <= f < int(m["end"]) for m in pl.mg2)
        MG.chain(pl.mg)
        mgsp, txon = R.mg_spans(pl), R.chu_dong(pl, f)
        act = [g for g in pl.text_groups if g.enabled and g.start <= f < g.end and not full2]
        if caps and not full2:
            inmg = any(x <= f < y for x, y in mgsp)
            if not txon and (not busy or inmg):
                capcur, gshift = R.caption_with(caps, act, pos, f, atl, H, W, (z, zcx, zcy), inmg, pl.text_groups, lambda x: R.zoom_at(pl, x))
            if capcur and CAP.started_in(caps, f, list(mgsp) + list(MG2.covers(pl))):
                capcur = None
        dy = {}
        for g in act:
            ax, ay = pos[g.id]
            sh = gshift.get(g.id)
            if sh is None:                               # như lúc dựng: giữ chỗ đã dời khi phụ đề dẫn hết sớm
                cap0 = [CAP_ for CAP_ in (caps or []) if CAP_[0] <= g.start + 3 < CAP_[1]] if caps else []
                sh = R.caption_with(caps, [g], pos, g.start + 3, atl, H, W, R.zoom_at(pl, g.start + 3), False, pl.text_groups)[1].get(g.id, 0) if cap0 else 0
            dy[g.id] = sh
            draw_group(bh if R.layer_of(g) == "behind_subject" else fr, g, f, ax, ay + sh)
        from . import stage as STG
        if not full2:
            STG.draw_all(pl, f, bh, fr, atl)
        gmask = np.zeros((H, W), np.float32)
        for x in ([] if full2 else cos):
            L = colay.get(x["id"], {})
            CO.draw(bh if L.get("layer") == "behind" else fr, x, L, f, gmask)
        o = base * (1 - bh[..., 3:4]) + bh[..., :3]
        o = o * (1 - a) + base * a
        o = R.draw_highlights(o, pl, f, z, zcx, zcy)
        o = CO.blur_behind(o, gmask)
        o = MG2.blur_bg(o, pl, f)
        if act:
            o = R.nen_chu(o, R.khoi_chu(act, pos, dy), f, W > H, {})
        o = o * (1 - fr[..., 3:4]) + fr[..., :3]
        o = _LY.noi_len(_lay, o, base)
        MG.chain(pl.mg)
        o = R.overlay_mg(o, pl, f)
        if caps:
            cl = np.zeros((H, W, 4), np.float32)
            low = full2 or any(x <= f < y for x, y in mgsp)    # cảnh MG che kín: phụ đề ở dải dưới
            band = (_lay is not None and _lay.get("kind") == "pip") or any(
                m.get("kind") == "clip" and int(m["start"]) <= f < int(m["end"]) for m in pl.mg2 if m.get("enabled", True))
            if not txon:
                CAP.draw_at(cl, CAP.current(caps, f, atl, H, W) if full2 else capcur, low, band)
            o = o * (1 - cl[..., 3:4]) + cl[..., :3]
        fl = R.flash_at(pl, f)
        if fl > 0:
            o = o + (1 - o) * fl
        img = cv2.cvtColor((np.clip(o, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
        p = out_dir / f"f_{f:05d}.jpg"
        imgio.imwrite(str(p), img)
        files.append(str(p))
        t = cv2.resize(img, (270, 480) if H > W else (480, 270))
        cv2.putText(t, T.tc(f), (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        thumbs.append(t)
    if thumbs:
        cols = 6 if H > W else 4
        rows = [thumbs[i:i + cols] for i in range(0, len(thumbs), cols)]
        rows[-1] += [np.zeros_like(thumbs[0])] * (cols - len(rows[-1]))
        imgio.imwrite(str(out_dir / "sheet.jpg"), np.vstack([np.hstack(r) for r in rows]))
    return files


def main():
    fs = render_stills(sys.argv[1], [int(x) for x in sys.argv[2:]] or None)
    print(f"{len(fs)} ảnh tĩnh → projects/{sys.argv[1]}/stills/ (xem sheet.jpg)")


if __name__ == "__main__":
    main()
