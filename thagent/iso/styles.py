"""Các PHONG CÁCH phim của Skill Minh họa (vẽ hoàn toàn bằng code) + ảnh mẫu: CÙNG một cảnh (làng nhỏ ven đồi) vẽ theo từng phong cách.
python -m thagent.iso.styles previews   → web/styles/<id>.jpg"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

from ..paths import ROOT

STYLES = [
    {"id": "dao-diorama", "name": "Đảo Diorama", "kit": "iso",
     "desc": "Thế giới isometric 3D trên các hòn đảo nổi; camera bay từ đảo này sang đảo kia, ngày đêm đổi màu, cửa sổ sáng đèn.",
     "hop": "mọi đề tài — đặc biệt hành trình qua nhiều thời kỳ / địa điểm, giải thích cấu tạo"},
    {"id": "giay-cat", "name": "Giấy Cắt", "kit": "paper", "mode": "paper",
     "desc": "Rối giấy 2D cuộn ngang: lớp đồi núi thị sai, nhân vật giấy có khớp, bóng đổ và vân giấy.",
     "hop": "mọi đề tài — chuyện đời thường, lịch sử, truyện cổ, hành trình"},
    {"id": "bong-roi", "name": "Bóng Rối", "kit": "paper", "mode": "shadow",
     "desc": "Hình bóng đen như múa rối bóng trên nền trời hoàng hôn rực, mặt trời / trăng khổng lồ phía sau.",
     "hop": "mọi đề tài — đặc biệt chuyện cảm xúc, sâu lắng, huyền thoại"},
    {"id": "phan-bang", "name": "Phấn Bảng", "kit": "paper", "mode": "chalk", "hidden": True,
     "desc": "Nét phấn màu vẽ tay trên bảng xanh, như thầy giáo vừa kể vừa vẽ.",
     "hop": "bài giảng, giải thích kiến thức, mẹo học, khoa học phổ thông"},
    {"id": "ban-ve", "name": "Bản Vẽ", "kit": "paper", "mode": "blueprint", "hidden": True,
     "desc": "Bản vẽ kỹ thuật: nét trắng mảnh trên giấy xanh có lưới ô.",
     "hop": "kỹ thuật, kiến trúc, xây dựng, cách một thứ vận hành"},
]
BY_ID = {s["id"]: s for s in STYLES}
ALIAS = {"isometric": "dao-diorama", "iso": "dao-diorama", "paper": "giay-cat", "shadow": "bong-roi", "chalk": "phan-bang", "blueprint": "ban-ve"}


for _s, _en in zip(STYLES, [("Diorama Islands", "An isometric 3D world on floating islands; the camera flies island to island as day turns to night."),
                             ("Paper Cut-out", "Side-scrolling 2D paper puppets: parallax hill layers, jointed paper characters, soft shadows and paper grain."),
                             ("Shadow Play", "Black shadow-puppet silhouettes against a blazing dusk sky with a huge sun or moon behind."),
                             ("Chalkboard Sketch", "Hand-drawn coloured chalk on a green board."),
                             ("Tech Drawing", "Thin white technical lines on gridded blue paper.")]):
    _s["name_en"], _s["desc_en"] = _en


def known(look: str | None) -> bool:
    from .catalog import BY_ID as CAT
    k = (look or "").strip().lower()
    return k in BY_ID or k in ALIAS or k in CAT


def get(look: str | None) -> dict:
    """Phong cách theo mã: 5 phong cách có bộ đồ nghề riêng, hoặc 99 phong cách trong danh mục (catalog.py) — mục danh mục mang
    kit iso / paper (mode paper|shadow) / free (tự vẽ bằng canvas K.g theo mô tả)."""
    from .catalog import BY_ID as CAT, GROUP_NAME
    k = ALIAS.get((look or "").strip().lower(), (look or "").strip().lower())
    if k in BY_ID:
        return BY_ID[k]
    c = CAT.get(k)
    if not c:
        return STYLES[0]
    st = {**c, "catalog": True, "group_name": GROUP_NAME[c["group"]][0]}
    if c["kit"] in ("paper", "shadow"):
        st.update(kit="paper", mode=c["kit"])
    return st


def brief(st: dict) -> str:
    """Câu dặn Claude về bộ đồ nghề cho phong cách này."""
    if st["kit"] == "iso":
        kit = "bộ đồ nghề ISOMETRIC (filmkit: K.iso, K.house, K.person, K.camera…) — KHÔNG dùng PAPER"
    elif st["kit"] == "paper":
        kit = f"bộ đồ nghề 2D cuộn ngang: dòng đầu trong FILM là `const P = PAPER(K, {{ mode: '{st['mode']}' }});` (P.camera, P.sky, P.layer, P.hills, P.house, P.person, P.crowd…)"
    else:
        kit = ("canvas tự do: vẽ trực tiếp bằng `K.g` (CanvasRenderingContext2D 1080×1920) + các hàm thời gian / chữ của K "
               "(K.at, K.inout, K.stamp, K.title, K.vignette…) — tự dựng hình, màu, chất liệu đúng phong cách này; vẫn một thế giới liền mạch, có chuyển động")
    if st.get("catalog"):
        kit += (f". Đây là phong cách THỬ NGHIỆM trong danh mục (nhóm «{st['group_name']}», tiếng Anh: {st['name_en']}): "
                "bám sát CHẤT LIỆU mô tả (màu, nét, ánh sáng, khung hình, nhịp), có thể tự viết hàm vẽ riêng trong film.js; "
                "đồ vật / đề tài nhắc trong mô tả chỉ để tả chất liệu — KHÔNG đưa vào phim nếu kịch bản không nói tới")
    return kit + CONTENT


CONTENT = (". PHONG CÁCH CHỈ LÀ CÁCH VẼ. Cái được vẽ lấy 100% từ kịch bản: thời đại, đất nước, bối cảnh, nhân vật (tuổi, nghề, trang phục), "
           "nhà cửa, đồ vật, cờ, phương tiện đúng chuyện đang kể — không bê cảnh của ảnh mẫu / phim mẫu / phim trước; "
           "chuyện đời thường thì không có lính, súng, cờ, chiến trận; không tự vẽ bản đồ quốc gia bằng tay (bản đồ Việt Nam chỉ dùng P.mapVN / K.mapVN — lãnh thổ NGÀY NAY, đủ Hoàng Sa, Trường Sa; không dùng cho một thời kỳ lịch sử)")


SAMPLE_PAPER = """FILM(function (K) {
  const P = PAPER(K, { mode: '%(mode)s' });
  return function (t) {
    K.light(16.5); P.camera([{ t: 0, x: 120, y: -230, z: 1.25 }, { t: 3, x: 220, y: -230, z: 1.3 }], t); P.sky(t, { clouds: 4 });
    P.layer(.35, () => { P.hills(-1600, 1800, 110, 380, '#8A9AAE', 5, { snow: 1, peak: 200, freq: .0022 }); });
    P.layer(.6, () => { P.hills(-1600, 1800, 40, 170, '#86A06A', 3); });
    P.layer(1, () => {
      P.ground(-1400, 1600, 0, '#B9A66A');
      P.house(-330, 0, 1, { kind: 'thatch', w: 260, win: 2, smoke: 1, lit: .9 }); P.bamboo(40, 0, 1, 5); P.tree(560, 0, .9);
      P.field(-60, 0, 120, 1);
      P.buffalo(470, 0, .8, { face: -1 });
      P.person(140 + t * 40, 0, 1, { top: '#6B5A44', hat: 'nonla', hold: 'hoe', ph: t * 7 });
      P.person(330, 0, 1, { face: -1, dress: 'aodai', top: '#E9E2D2', hairStyle: 'long', hold: 'basket', mood: 'happy' });
      P.person(390, 0, 1, { face: -1, age: 'child', top: '#C9A64A', wave: 1 });
    });
    P.flushGlow(); K.stamp('%(name)s', 'Phong cách', 1, { color: '#F6EBD2', tag: '#2F4E8C', size: 104 }); P.grain(.12); K.vignette(.28);
  };
});"""

SAMPLE_ISO = """FILM(function (K) {
  const { iso } = K;
  return function (t) {
    K.light(16.5); K.sky(t, { clouds: 5 }); K.camera([{ t: 0, at: [0, 0, 1], k: 52 }, { t: 3, at: [.4, .4, 1], k: 54 }], t);
    iso.box(-6, -6, -1.8, 12, 12, 1.55, K.T('#8F7A64'), { layer: -1 }); iso.box(-6, -6, -.25, 12, 12, .25, K.T('#9CC069'), { layer: -1, bias: 1 });
    K.road([[-6, 1.2], [6, 1.2]]);
    K.house(-4.6, -4.4, 3.4, 3, 2.4, { door: 1, lit: .9 }); K.smoke(-2.2, -3, 3.4, t);
    K.tree(1.8, -3.6, 1.2); K.tree(4, 3.4, 1, { kind: 'pine' }); K.tree(-4.4, 3.8, .9);
    const w = K.walk([[-5, 1.2], [5, 1.2]], t, 0, 1);
    K.person(w.x, w.y, 0, { ...w, body: '#2F4E8C', hat: 'cap', hatColor: '#1E1E22' });
    K.stamp('%(name)s', 'Phong cách', 1, { color: '#FFE9A8', tag: '#2B211A', size: 104 });
    K.vignette(.25);
  };
});"""


def sample_film(st: dict) -> str:
    return (SAMPLE_ISO if st["kit"] == "iso" else SAMPLE_PAPER) % {"name": st["name"].upper(), "mode": st.get("mode", "paper")}


def _sample_project(d: Path, st: dict):
    import numpy as np
    import soundfile as sf
    words = "Một ngôi làng nhỏ ven đồi".split()
    ws, t = [], 0.3
    for w in words:
        ws.append({"text": w, "start": round(t, 2), "end": round(t + .32, 2)}); t += .36
    text = " ".join(words) + "."
    ws[-1]["text"] += "."
    (d / "transcript.json").write_text(json.dumps({"words": ws, "sentences": [{"text": text, "start": .3, "end": t}], "duration_s": 3.0},
                                                  ensure_ascii=False), encoding="utf-8")
    sf.write(str(d / "voice.wav"), np.zeros(48000 * 3, dtype="float32"), 48000)
    (d / "film.js").write_text(sample_film(st), encoding="utf-8")


def previews(ids: list[str] | None = None, out_dir: Path | None = None) -> list[Path]:
    from ..hyper import compose, runtime
    from ..hyper.job import Job
    from PIL import Image
    from . import build as B
    out_dir = out_dir or (ROOT / "web" / "styles")
    out_dir.mkdir(parents=True, exist_ok=True)
    outs = []
    for st in STYLES:
        if ids and st["id"] not in ids:
            continue
        d = Path(tempfile.mkdtemp(prefix=f"style_{st['id']}_"))
        _sample_project(d, st)
        sp = B.spec(d)
        j = Job(sp, d / "hf", d)
        proj = j.dir / "project"
        compose.build(j.spec, proj)
        r = runtime.run_cli(["snapshot", "--at", "1.75", "."], cwd=proj, timeout=300)
        pngs = sorted((proj / ".hyperframes").rglob("*.png"))
        if not pngs:
            raise SystemExit(f"{st['id']}: không chụp được\n" + (r.stdout + r.stderr)[-800:])
        o = out_dir / f"{st['id']}.jpg"
        Image.open(pngs[-1]).convert("RGB").resize((540, 960), Image.LANCZOS).save(o, quality=86)
        outs.append(o)
        shutil.rmtree(d, ignore_errors=True)
        print(o)
    return outs


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "previews":
        previews(a[1:] or None)
    else:
        print(__doc__)
