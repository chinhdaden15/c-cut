"""PHONG CÁCH TỐI GIẢN (minimalism edit — kiểu các kênh TikTok người dùng theo đuổi, 2026-12) — cảnh HyperFrames + GSAP toàn khung,
dùng chung Text to Video / Voice to Motion (`s.mg("m_title", t0, t1, …)`) và Talking Head (plan.mg2 kind "m_…").

Ngữ pháp hình (rút từ xem từng khung các video mẫu):
  - nền: than gần đen có đèn rọi mềm từ trên + hạt phim (theme "dark") HOẶC giấy trắng ngà sáng giữa tối góc (theme "paper");
    over true → trong suốt + dải tối phía trên (đặt chữ lên video người nói / b-roll).
  - chữ HAI TẦNG: vài chữ nhỏ nhạt (lead) hiện ở hai đầu dòng → chữ CHÍNH khổng lồ, chữ khít, đập vào (nhoè → nét, phóng → về);
    chữ chính đỏ / gạch chân đỏ tự vẽ / khối đỏ / serif nghiêng / phát sáng. Dòng phụ lệch phải.
  - chữ hiện TỪNG TỪ (mờ nhoè → nét, ~0.1 s/từ), không nảy bật.
  - vật thật cắt nền đen trắng ở 2/3 dưới, trượt lên; có thể nằm trên đĩa tròn đỏ / đen; lưới mờ cục bộ sau vật.
  - trang trí NHỎ ở mép: thước vạch dọc, mã vạch + chữ đơn cách — không rải hình khắp khung.
  - một màu nhấn (mặc định đỏ #FF3B30) đặt đúng vào thứ cần nhìn.
  - chuyển cảnh tăng tốc: vào = phóng 1.14 → 1 + nhoè 18px → 0 (expo.out 0.55 s); ra = thu 0.92 + nhoè + trôi lên (0.22 s).

Mẫu (mốc "at" = GIÂY từ đầu cảnh; theme "dark"|"paper"; over true để chồng lên video; accent đổi màu nhấn; label = chữ nhỏ mã vạch):
  m_title    lead "chữ nhỏ dẫn", word "CHỮ CHÍNH", sub "dòng phụ", style underline|red|box|serif|glow, image (ảnh vật, PNG
             tách nền tốt nhất — ảnh nền trắng trên theme paper tự hoà nền), circle true|"acc"|"ink", slash true (nét cọ chéo),
             at [lead, word, sub, image]
  m_words    lines [{text, at, hl}] (≤4) — câu nhỏ giữa khung hiện từng từ, từ hl đậm + đỏ (style serif → nghiêng có chân); size "big"
  m_object   image, lead, word, labels [{text, at}] (≤4, chú thích có đường dẫn mảnh chỉ vào vật), circle, at [vật]
  m_portrait people [{image, name, role, year, at}] (1–3) — NGƯỜI THẬT được nhắc tên: ảnh chân dung thật đen trắng trên mẩu giấy
             xé mép + băng dính, tên Anton gradient, vai trò Playfair nghiêng sát trên tên; lead / word = tiêu đề chung (tuỳ chọn)
  m_nodes    mode fan|venn|people, n (số nút / người), items [nhãn], hl (chỉ số nút nhấn), top "câu trên", bottom "câu dưới", at [...]
  m_compare  a {label, value, sub, image}, b {…}, title, at [a, b, kết]
  m_number   value_to, decimals, prefix, unit, title (lead), sub, hit_at
  m_steps    title, items [text…] (≤5), at [...]
  m_chart    value_from, value_to, suffix, label, title, sub, hit_at
Pack "minimal" (look tối giản): kinetic / money / chart / compare / checklist / headline (+ drum, flipstack, doc, pipeline, spring) dựng
bằng chính các mẫu trên → lời gọi cũ tự ra phong cách mới.
"""
from __future__ import annotations

import base64
import html as _h
import json
import random
import re
from functools import lru_cache
from pathlib import Path

ACC = "#FF3B30"
KINDS = {"m_title", "m_words", "m_object", "m_portrait", "m_nodes", "m_compare", "m_number", "m_steps", "m_chart"}


def E(s) -> str:
    return _h.escape(str(s if s is not None else ""), quote=True)


def px(v) -> str:
    return f"calc({round(float(v), 2)}px*var(--s))"


def _at(sc, i, default):
    a = sc.get("at") or []
    try:
        return round(float(a[i]), 3) if i < len(a) and a[i] is not None else default
    except (TypeError, ValueError):
        return default


@lru_cache(maxsize=1)
def _grain() -> str:
    import cv2
    import numpy as np
    g = np.random.default_rng(9).normal(128, 38, (160, 160)).clip(0, 255).astype(np.uint8)
    ok, b = cv2.imencode(".png", g)
    return "data:image/png;base64," + base64.b64encode(b.tobytes()).decode()


def _img(src) -> str:
    if not src:
        return ""
    s = str(src)
    if s.startswith("data:"):
        return s
    if s.startswith("3d:"):                      # icon 3D trong kho chung (m_object / m_title / m_compare image="3d:…")
        try:
            from . import icons3d as I3
            s = str(I3.path(s[3:]))
        except Exception:
            return ""
    p = Path(s)
    if not p.exists():
        return ""
    ext = p.suffix.lower().lstrip(".")
    mime = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "webp": "webp", "svg": "svg+xml"}.get(ext, "png")
    return f"data:image/{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def _has_alpha(src) -> bool:
    if str(src).startswith("3d:"):              # icon 3D kho chung: PNG nền trong
        return True
    try:
        from PIL import Image
        im = Image.open(str(src))
        if im.mode not in ("RGBA", "LA", "P"):
            return False
        a = im.convert("RGBA").getchannel("A")
        return a.getextrema()[0] < 250
    except Exception:
        return False


CSS = """
.mz{position:absolute;inset:0;overflow:hidden;font-family:'Be Vietnam Pro',sans-serif;color:var(--ink);font-synthesis:none;
 -webkit-font-smoothing:antialiased}
.mz.dark{--ink:#F4F4F1;--mute:rgba(244,244,241,.5);--line:rgba(244,244,241,.15);--card:#191919;--cardb:rgba(255,255,255,.09);--disc:#1E1E1E}
.mz.paper{--ink:#111111;--mute:rgba(17,17,17,.48);--line:rgba(17,17,17,.13);--card:#FFFFFF;--cardb:rgba(0,0,0,.07);--disc:#141414}
.mz .mbg{position:absolute;inset:0}
.mz.dark .mbg{background:radial-gradient(80% 44% at 50% -2%,#2E2E2E 0%,rgba(46,46,46,0) 72%),radial-gradient(130% 85% at 50% 48%,#131313 40%,#060606 100%)}
.mz.paper .mbg{background:radial-gradient(95% 62% at 50% 36%,#FCFBF8 0%,#EFEDE8 58%,#DAD7CF 100%)}
.mz.dark .mbg.b-flat{background:#0B0B0B}
.mz.dark .mbg.b-navy{background:radial-gradient(80% 44% at 50% -2%,#1F2C42 0%,rgba(31,44,66,0) 72%),radial-gradient(130% 85% at 50% 48%,#0D1522 40%,#060A11 100%)}
.mz.dark .mbg.b-navy_grid{background:radial-gradient(120% 80% at 50% 45%,transparent 30%,rgba(3,6,12,.8) 100%),
 linear-gradient(rgba(170,190,225,.07) 1.5px,transparent 1.5px) 0 0/calc(72px*var(--s)) calc(72px*var(--s)),
 linear-gradient(90deg,rgba(170,190,225,.07) 1.5px,transparent 1.5px) 0 0/calc(72px*var(--s)) calc(72px*var(--s)),#0C1420}
.mz.dark.v-navy,.mz.dark.v-navy_grid{--card:#142033;--cardb:rgba(170,190,225,.12);--disc:#16233A}
.mz .mfr{position:absolute;inset:calc(34px*var(--s));border:1.5px solid var(--line)}
.mz.dark .mbg.b-grid{background:radial-gradient(120% 80% at 50% 45%,transparent 30%,rgba(0,0,0,.75) 100%),
 linear-gradient(rgba(244,244,241,.07) 1.5px,transparent 1.5px) 0 0/calc(72px*var(--s)) calc(72px*var(--s)),
 linear-gradient(90deg,rgba(244,244,241,.07) 1.5px,transparent 1.5px) 0 0/calc(72px*var(--s)) calc(72px*var(--s)),#101010}
.mz.dark .mbg.b-dots{background:radial-gradient(110% 75% at 50% 42%,transparent 25%,rgba(0,0,0,.85) 100%),
 radial-gradient(circle,rgba(244,244,241,.16) calc(2.2px*var(--s)),transparent calc(2.6px*var(--s))) 0 0/calc(30px*var(--s)) calc(30px*var(--s)),#0E0E0E}
.mz.paper .mbg.b-paper_grid{background:radial-gradient(110% 75% at 50% 40%,transparent 40%,rgba(120,110,95,.28) 100%),
 linear-gradient(rgba(17,17,17,.07) 1.2px,transparent 1.2px) 0 0/calc(48px*var(--s)) calc(48px*var(--s)),
 linear-gradient(90deg,rgba(17,17,17,.07) 1.2px,transparent 1.2px) 0 0/calc(48px*var(--s)) calc(48px*var(--s)),#F3F1EC}
.mz .mgr{position:absolute;inset:-10%;opacity:.07;background-size:calc(220px*var(--s))}
.mz.paper .mgr{opacity:.05}
.mz .scrim{position:absolute;left:0;right:0;top:0;height:38%;background:linear-gradient(rgba(0,0,0,.72),rgba(0,0,0,.38) 55%,rgba(0,0,0,0))}
.mz .cam,.mz .stg{position:absolute;inset:0;transform-origin:50% 45%}
.mz .w{display:inline-block;white-space:pre}
.mz.dark{--g0:#FFFFFF;--gk:rgba(0,0,0,.55)}.mz.paper{--g0:#161616;--gk:rgba(0,0,0,.12)}
.mz{--gr:linear-gradient(180deg,var(--g0) .185em,color-mix(in srgb,var(--acc) 42%,var(--g0)) .7em,var(--acc) 1.21em,color-mix(in srgb,var(--acc) 78%,#000) 1.52em)}   /* mốc theo em: hộp nới cho dấu mà dải màu trên thân chữ đứng yên */
.mz .big{font-family:'Anton','Be Vietnam Pro',sans-serif;font-weight:400;letter-spacing:.012em;line-height:1.04;text-transform:uppercase;
 filter:drop-shadow(0 0 .07em color-mix(in srgb,var(--acc) 55%,transparent)) drop-shadow(0 .04em .22em var(--gk))}
.mz .big,.mz .big span,.mz .big .w,.mz .acc.hb{background-image:var(--gr);-webkit-background-clip:text;background-clip:text;color:transparent;
 -webkit-text-fill-color:transparent;text-shadow:none}   /* chữ trong suốt: bóng kế thừa sẽ lộ xuyên qua làm tối chữ */
.mz .big span,.mz .big .w{display:inline-block;padding:.36em 0 .32em;margin-top:-.1em;margin-bottom:-.2em;line-height:1.04}   /* hộp tô màu phải trùm hết dấu: Anton có dấu cao 1,21em, dấu nặng xuống 0,33em (người dùng 2026-12-29: dấu bị cắt nửa) */
.mz .big .dx{padding:.36em 0 .32em;margin:-.36em 0 -.32em}
.mz .big .kch{margin-top:-.36em;margin-bottom:-.32em}   /* chữ cái tách rời nằm trong .w: không cộng khoảng chừa dấu hai lần (dòng giãn xa) */
.mz .big .sf{text-transform:none}
.mz .acc.hb{padding:.32em 0 .26em;margin-top:-.32em;margin-bottom:-.26em;filter:drop-shadow(0 0 .1em color-mix(in srgb,var(--acc) 50%,transparent))}
.mz .lead{position:relative;z-index:2;font-family:'Playfair Display',Georgia,serif;font-style:italic;font-weight:500;color:var(--ink);opacity:.92;letter-spacing:-.01em;line-height:1.05}
.mz .sf{font-family:'Playfair Display',Georgia,serif;font-style:italic;font-weight:600;letter-spacing:-.03em}
.mz .acc{color:var(--acc)}
.mz .ul{position:relative;display:inline-block}
.mz .ul>.u{position:absolute;left:.02em;right:.02em;bottom:0;height:.07em;background:var(--acc);transform-origin:0 50%;display:none}
.mz .bx{position:relative;display:inline-block;padding:0 .1em;color:#fff;isolation:isolate}
.mz .bx>.u{position:absolute;inset:.1em 0 .02em;background:var(--acc);z-index:-1;transform-origin:0 50%;display:none}
.mz.dark .glw{color:var(--acc);text-shadow:0 0 .18em color-mix(in srgb,var(--acc) 75%,transparent),0 0 .55em color-mix(in srgb,var(--acc) 45%,transparent)}
.mz .mono{font-family:Menlo,'SF Mono',monospace;font-weight:500;letter-spacing:.2em;text-transform:uppercase;color:var(--mute)}
.mz .pill{display:inline-block;border-radius:999px;padding:.34em .95em;font-weight:700;border:1.5px solid var(--line);background:var(--card);
 color:var(--ink);white-space:nowrap;line-height:1.1}
.mz .pill.on{background:var(--acc);color:#fff;border-color:var(--acc)}
.mz .card{position:absolute;border-radius:calc(34px*var(--s));overflow:hidden;background:var(--card);border:1px solid var(--cardb);
 box-shadow:0 calc(34px*var(--s)) calc(80px*var(--s)) rgba(0,0,0,.38)}
.mz .card>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.mz .obj{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;object-position:50% 100%}
.mz .bw{filter:grayscale(1) contrast(1.1)}
.mz.paper .mul{mix-blend-mode:multiply}
.mz .soft{-webkit-mask-image:radial-gradient(closest-side,#000 62%,transparent 100%)}
.mz .lgrid{position:absolute;background-image:linear-gradient(var(--line) 1.5px,transparent 1.5px),linear-gradient(90deg,var(--line) 1.5px,transparent 1.5px);
 background-size:calc(66px*var(--s)) calc(66px*var(--s));-webkit-mask-image:radial-gradient(closest-side,#000 25%,transparent 100%)}
.mz .disc{position:absolute;border-radius:50%}
.mz .rl{position:absolute;top:16%;bottom:16%;width:calc(14px*var(--s));display:flex;flex-direction:column;justify-content:space-between;align-items:center}
.mz .tk{width:calc(12px*var(--s));height:calc(70px*var(--s));background:repeating-linear-gradient(var(--line) 0 2px,transparent 2px calc(9px*var(--s)))}
.mz .dm{width:calc(7px*var(--s));height:calc(7px*var(--s));background:var(--mute);transform:rotate(45deg)}
.mz .vt{writing-mode:vertical-rl;font-size:calc(15px*var(--s))}
.mz .bc{position:absolute;left:50%;top:5.2%;transform:translateX(-50%);text-align:center}
.mz .ldr{position:absolute;inset:0;overflow:visible}
"""


def _barcode(seed: str, h=46, n=34) -> str:
    r = random.Random(seed)
    x, rects = 0, []
    for i in range(n):
        w = r.choice((2, 2, 3, 4, 6))
        if i % 2 == 0:
            rects.append(f'<rect x="{x}" y="0" width="{w}" height="{h}"/>')
        x += w
    return (f'<svg viewBox="0 0 {x} {h}" style="width:{px(x * 1.25)};height:{px(h)};fill:var(--ink);opacity:.8;display:block;margin:0 auto">'
            + "".join(rects) + "</svg>")


def _chrome(sc, V) -> str:
    """trang trí mép kiểu tạp chí: thước vạch dọc hai bên + mã vạch + chữ đơn cách. Rất nhỏ, chừa giữa khung."""
    if sc.get("chrome") is False or sc.get("over"):
        return ""
    lab = E(str(sc.get("label") or "C-CUT ORIGINAL")[:22])
    side = lambda x: (f'<div class="rl mch" style="{x}"><div class=tk></div><div class=dm></div><div class="mono vt">{lab}</div>'
                      f'<div class=dm></div><div class=tk></div></div>')
    return side("left:3.2%") + side("right:3.2%")


# ------------------------------------------------------------------ nền: 8 kiểu, mỗi video một bộ 3 kiểu riêng, xoay theo cảnh
# người dùng (2026-12-10): nền CHỈ đen / trắng / xanh đen — không nền đỏ, vàng hay màu chói (màu nhấn chỉ ở chi tiết nhỏ)
BGV = ("studio", "flat", "grid", "dots", "navy", "navy_grid", "paper", "paper_grid", "clear")
DARK_BGV, LIGHT_BGV = ("studio", "flat", "grid", "dots", "navy", "navy_grid"), ("paper", "paper_grid")
TH_BG = {"blur": "clear", "cream": "paper", "charcoal": "studio", "dots": "dots", "spot": "studio", "gradient": "navy", "none": "clear"}
ALIAS = {"accent": "navy", "red": "navy", "yellow": "navy"}      # kiểu nền chói cũ → xanh đen


def bg_set(seed: str, avoid: list | None = None) -> list[str]:
    """bộ nền của MỘT video: 2 kiểu tối + 1 kiểu sáng / khối màu — tránh bộ các video gần nhất (avoid)."""
    rnd = random.Random(str(seed))
    best = None
    for _ in range(12):
        st = rnd.sample(DARK_BGV, 2) + [rnd.choice(LIGHT_BGV)]
        score = sum(1 for x in st if x in (avoid or []))
        if best is None or score < best[0]:
            best = (score, st)
        if score == 0:
            break
    return best[1]


def bg_at(bset: list[str], i: int) -> str:
    """cảnh thứ i của video: tối A, tối B, tối A, SÁNG, tối B, tối A, SÁNG… — không hai cảnh liền nhau trùng nền."""
    a, b, c = (list(bset) + ["studio", "flat", "paper"])[:3]
    return [a, b, a, c, b, a, b, c][i % 8]


def _bgv(sc) -> str:
    v = ALIAS.get(sc.get("bgv"), sc.get("bgv"))
    if v in BGV:
        return v
    if sc.get("bg") in TH_BG:                              # Talking Head: nền theo công thức nhịp (blur = lộ người nói làm mờ)
        return TH_BG[sc["bg"]]
    th = sc.get("theme")
    return "paper" if th in ("paper", "light", "cream", "white") else "navy" if th in ("navy", "accent") else "studio"


def _theme(sc) -> str:
    if sc.get("_vh"):
        return "dark"
    v = _bgv(sc)
    return "paper" if v.startswith("paper") else "dark"


def _frame(sc, V, inner, theme=None, acc=None) -> str:
    if sc.get("_vh"):                                     # người nói ở trong ô: nền do layouts vẽ, đồ hoạ chữ sáng, không trang trí mép
        acc = acc or sc.get("accent") or sc.get("_acc") or ACC
        return f'<div class="mz dark v-clear" style="--acc:{acc}"><div class=cam><div class=stg>{inner}</div></div></div>'
    v = "clear" if sc.get("over") else _bgv(sc)
    theme = _theme(dict(sc, bgv=v))
    acc = acc or sc.get("accent") or sc.get("_acc") or ACC
    grain = f'<div class=mgr style="background-image:url({_grain()})"></div>'
    if sc.get("over"):                                    # over=true: trong suốt + dải tối trên (chồng lên video người nói / b-roll)
        bg = '' if sc.get("quang") else '<div class=scrim></div>'          # quang: bộ ghép V2M tự làm dịu nền đúng chỗ sau chữ, ảnh giữ độ sáng
    elif v == "clear":                                    # lộ video gốc phía sau (Talking Head blur): chỉ phủ tối nhẹ cho chữ nổi
        bg = '<div class=mbg style="background:rgba(0,0,0,.22)"></div>'
    else:
        bg = f'<div class="mbg b-{v}"></div>' + grain + ('<div class=mfr></div>' if v == "flat" else "")
    return (f'<div class="mz {theme} v-{v}" style="--acc:{acc}">{bg}<div class=cam>{_chrome(sc, V)}<div class=stg>{inner}</div></div></div>')


def _js(body: str, D: float | None = None) -> str:
    """khung JS chung: tăng tốc vào / ra (speed ramp có nhoè), đẩy máy quay chậm, hạt phim nhảy, hàm hiện từng từ."""
    d = f"{float(D):.3f}" if D else "(typeof D!=='undefined'?D:5)"
    return (f"const DD={d};const Q=s=>document.querySelectorAll(sel+' '+s);const K=parseFloat(getComputedStyle(q('.mz')).getPropertyValue('--s'))||"
            "(q('.mz').offsetWidth/1080);"
            # chữ phải hiện XONG trước lúc rời cảnh một khoảng đủ đọc (HOLD theo số chữ): mốc hiện trễ / nhịp quá thưa → kéo sớm, dồn nhịp
            "const NW=Q('.w').length;const HOLD=Math.min(2.4,Math.max(1.1,NW*.24));const LIM=Math.max(.35,DD-.22-HOLD);"
            "const AT=(t,d)=>Math.max(.05,Math.min(t,LIM-(d||0)));"
            "const WI=(els,t,st)=>{if(!els||els.length===0)return;const n=els.length;st=(st===0?0:(st||.09));"
            "if(n>1)st=Math.max(.025,Math.min(st,(LIM-.05-.32)/(n-1)));const d=.32+st*(n-1);t=AT(t,d);"
            "tl.fromTo(els,{opacity:0,filter:'blur(14px)',y:16},{opacity:1,filter:'blur(0px)',y:0,"
            "duration:.32,ease:'power3.out',stagger:st},t);tl.set(els,{filter:'none'},t+d+.02)};"
            "const SLAM=(els,t)=>{if(!els||els.length===0)return;const n=els.length,d=.5+.04*(n-1);t=AT(t,d);"
            "tl.fromTo(els,{opacity:0,scale:1.5,filter:'blur(24px)'},{opacity:1,scale:1,filter:'blur(0px)',"
            "duration:.5,ease:'expo.out',stagger:.04},t);tl.set(els,{filter:'none'},t+d+.02)};"
            # mọi tween trong thân cảnh (đường, chấm, thẻ, số đếm) cũng phải xong trước LIM; tween nền chạy suốt cảnh (≥ 60% DD) giữ nguyên
            "const TP=(v,p)=>{if(typeof p!=='number')return p;const d=(v&&v.duration)||0;if(d>=DD*.6)return p;let s=Math.min(p,LIM-d);"
            "if(s<.05){if(v&&d)v.duration=Math.max(.15,LIM-.05);s=.05}return s};"
            "const TL={from:(a,v,p)=>tl.from(a,v,TP(v,p)),to:(a,v,p)=>tl.to(a,v,TP(v,p)),set:(a,v,p)=>tl.set(a,v,TP(v,p)),"
            "fromTo:(a,f,v,p)=>tl.fromTo(a,f,v,TP(v,p))};"
            "tl.fromTo(q('.stg'),{scale:1.14,opacity:0,filter:'blur(18px)'},{scale:1,opacity:1,filter:'blur(0px)',duration:.55,ease:'expo.out'},0);"
            "tl.set(q('.stg'),{filter:'none'},.56);"
            "tl.fromTo(q('.cam'),{scale:1},{scale:1.04,duration:DD,ease:'none'},0);"
            "if(q('.mbg'))tl.from(q('.mbg'),{opacity:0,duration:.18},0);"
            "if(Q('.mch').length)tl.from(Q('.mch'),{opacity:0,duration:.6,stagger:.08},.15);"
            + re.sub(r"\btl\.(from|fromTo|to|set)\(", r"TL.\1(", body) +
            "tl.to(q('.stg'),{scale:.92,y:-60,opacity:0,filter:'blur(16px)',duration:.22,ease:'power3.in'},Math.max(.6,DD-.22));")


def _words(text, cls="w", hl=None, hlcls="acc") -> str:
    hlw = {x.strip("?!.,:;\"'*").lower() for x in str(hl or "").split()}
    out = []
    for w in str(text or "").split():
        star = w.startswith("*") or w.endswith("*") or w.strip("?!.,").startswith("*")
        clean = w.replace("*", "")
        on = star or (clean.strip("?!.,:;\"'").lower() in hlw and hlw)
        out.append(f'<span class="{cls}{(" " + hlcls) if on else ""}">{E(clean)}</span>')
    return " ".join(out)


_FW = {500: "BeVietnamPro-Medium.ttf", 600: "BeVietnamPro-Bold.ttf", 700: "BeVietnamPro-Bold.ttf", 800: "BeVietnamPro-ExtraBold.ttf"}


@lru_cache(maxsize=16)
def _font(weight: int, serif: bool):
    from PIL import ImageFont
    from .hyper.compose import FONT_DIR
    f = "PlayfairDisplay-Italic-VF.ttf" if serif else "Anton-Regular.ttf" if weight == 400 else _FW.get(weight, "BeVietnamPro-ExtraBold.ttf")
    try:
        return ImageFont.truetype(str(Path(FONT_DIR) / f), 200)
    except Exception:
        return None


def _tw(line: str, weight=800, ls=-0.055, serif=False) -> float:
    """bề rộng dòng chữ ở cỡ 1px, ĐO bằng đúng font sẽ dựng (không ước theo số ký tự)."""
    f = _font(weight, serif)
    if weight == 400 and not serif:                       # chữ chính .big = Anton IN HOA
        line = line.upper()
    if f is None:
        return len(line) * 0.6
    return f.getlength(line) / 200 + ls * max(0, len(line) - 1)


SAFE = 0.77      # 9:16: vùng an toàn TikTok/Reels x 60–960 → khối căn giữa rộng tối đa ~840px (120–960)


def _fit(text, size, width, k=None, weight=800, ls=-0.055, serif=False, pad=0.0) -> float:
    """cỡ chữ lớn nhất ≤ size mà dòng dài nhất vẫn lọt `width` (đã trừ máy quay đẩy 4% + chừa 3%)."""
    lines = [x for x in str(text or "").replace("*", "").split("\n") if x.strip()] or ["x"]
    w1 = max(_tw(x, weight, ls, serif) for x in lines) + pad
    return round(min(size, width * 0.93 / max(w1, 0.3)), 1)


def _split2(text: str) -> str:
    ws = str(text).split()
    if len(ws) < 2:
        return text
    best = min(range(1, len(ws)), key=lambda j: abs(len(" ".join(ws[:j])) - len(" ".join(ws[j:]))))
    return " ".join(ws[:best]) + "\n" + " ".join(ws[best:])


CAO_AO = {"m_chart": 1420, "chart": 1420, "m_portrait": 1500, "m_object": 1300, "m_nodes": 1240, "m_compare": 1220, "compare": 1220}   # khung ảo khi người nói ở trong ô


def _geom(sc, V):
    if sc.get("_vh"):
        return 1080, sc["_vh"]
    W, H = (1080, 1920) if V else (1920, 1080)
    return W, H


def _toan(sc) -> bool:
    """cảnh toàn khung của video mới (có bộ kiểu, không đứng cạnh ô người nói): chữ to thành cụm, không vạch gạch chân. Dự án cũ giữ cách vẽ cũ."""
    return bool(sc.get("kk")) and not sc.get("khung") and not sc.get("_vh")


def _tach(sc) -> str:
    """bố cục cạnh ô người nói (giu_mat._chon_o) cần tách dòng dẫn / dòng phụ / tiêu đề ra chỗ riêng: "tren" | "duoi" | "doc" | ""."""
    k = sc.get("khung") or {}
    if not k.get("can"):
        return ""
    kd, sh = sc.get("kind"), k.get("shape")
    if sh == "noi_tren" and kd in ("m_title", "m_number"):
        return "tren"                                    # video ngang, người ở trên: dẫn | CHỮ CHÍNH | dòng phụ chung một hàng cho chữ to
    if sh == "noi_nua" and kd in ("m_title", "m_number"):
        return "duoi"                                    # video dọc, đầu người đè lên chân chữ: dòng phụ đứng cạnh đầu
    return "doc" if sh == "portrait" and kd == "m_steps" and sc.get("title") and sc.get("_doc") else ""


def _ngat(text: str, dai: int = 10) -> str:
    """ngắt thành các dòng ngắn ≤ dai chữ cái (từ dài hơn thì đứng riêng)."""
    ra = [""]
    for w in str(text or "").split():
        if ra[-1] and len(ra[-1]) + 1 + len(w) > dai:
            ra.append(w)
        else:
            ra[-1] = (ra[-1] + " " + w).strip()
    return "\n".join(ra)


def _hai_dong(text: str, mot: int = 10) -> str:
    """dòng phụ đứng cạnh: ≤ mot chữ cái một dòng, ngắn thì hai dòng dài xấp xỉ nhau (không để lẻ một từ), dài thì ngắt nhiều dòng."""
    w = str(text or "").split()
    if len(" ".join(w)) <= mot or len(w) < 2:
        return " ".join(w)
    if len(" ".join(w)) > 30:
        return _ngat(text, 13)
    i = min(range(1, len(w)), key=lambda i: (max(len(" ".join(w[:i])), len(" ".join(w[i:]))), len(" ".join(w[:i]))))
    return " ".join(w[:i]) + "\n" + " ".join(w[i:])


def _dong(text: str, **kw) -> str:
    return "<br>".join(_words(x, **kw) for x in str(text).split("\n"))


# mép MỰC thật của chữ trong các phần tử (tính cả dấu, không tính hộp phông) — [trái, trên, phải, dưới] px
_INK = ("const INK=(els,X)=>{const C=INK.c||(INK.c=document.createElement('canvas').getContext('2d'));let r=[1e9,1e9,-1e9,-1e9];els.forEach(e=>{"
        "const T=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);let n;while(n=T.nextNode()){let t=n.data.trim();if(!t||n.parentElement.closest('style'))continue;"
        "const c=getComputedStyle(n.parentElement);if(c.textTransform==='uppercase')t=t.toUpperCase();C.font=`${c.fontStyle} ${c.fontWeight} ${c.fontSize} ${c.fontFamily}`;"
        # X = [trái, phải]: chỉ tính các chữ cái nằm trong khoảng ngang đó (dấu ở chỗ khác không đẩy dòng nhỏ ra xa)
        "const g=document.createRange();if(X){for(let i=0;i<n.data.length;i++){const h=n.data[i];if(!h.trim())continue;g.setStart(n,i);g.setEnd(n,i+1);const b=g.getBoundingClientRect();"
        "if(b.right<X[0]||b.left>X[1])continue;const m=C.measureText(c.textTransform==='uppercase'?h.toUpperCase():h),z=b.height/(m.fontBoundingBoxAscent+m.fontBoundingBoxDescent),y=b.top+m.fontBoundingBoxAscent*z;"
        "r=[Math.min(r[0],b.left),Math.min(r[1],y-m.actualBoundingBoxAscent*z),Math.max(r[2],b.right),Math.max(r[3],y+m.actualBoundingBoxDescent*z)]}continue}"
        "g.selectNodeContents(n);const b=g.getBoundingClientRect(),m=C.measureText(t),z=b.height/(m.fontBoundingBoxAscent+m.fontBoundingBoxDescent),y=b.top+m.fontBoundingBoxAscent*z;"
        "r=[Math.min(r[0],b.left),Math.min(r[1],y-m.actualBoundingBoxAscent*z),Math.max(r[2],b.right),Math.max(r[3],y+m.actualBoundingBoxDescent*z)]}});return r};")
HO = .24              # khoảng hở mực giữa chữ nhỏ và chữ chính, tính theo cỡ chữ nhỏ (người dùng 2026-12-29: xa quá nhìn lạc lõng)


def do_js(than: str) -> str:
    """chạy phần đo–xếp chữ trên BẢN SAO chưa chuyển động rồi chép kết quả sang bản thật; chạy lại khi phông tải xong
    (đo lúc phông chưa có thì chữ rộng hơn thật ~35% → chữ bé hơn chỗ trống, khoảng cách lệch). than dùng S (.stg) và K0 (.kv)."""
    chon = ".l1,.l2,.l3,.nl1,.big,.nbar,.nsub,.sh,.srs,.sr"
    return ("{const G0=q('.kv')||q('.mz'),G1=G0.cloneNode(true),GP=G0.parentElement;"
            "const XEP=()=>{const K0=G1.cloneNode(true);K0.style.visibility='hidden';GP.appendChild(K0);const S=K0.querySelector('.stg');"
            "K0.querySelectorAll('.nv[data-v]').forEach(e=>{e.textContent=e.dataset.v});"       # số đang chạy từ 0: đo theo số cuối
            f"try{{{than}"
            f"const A=[...K0.querySelectorAll('{chon}')],B=[...G0.querySelectorAll('{chon}')];[K0,...A].forEach((e,i)=>{{const o=i?B[i-1]:G0;if(o)"
            "['transform','transformOrigin','width','paddingRight','marginTop','marginRight','marginBottom','marginLeft'].forEach(p=>{if(e.style[p])o.style[p]=e.style[p]});if(o&&e.style.getPropertyPriority('text-align'))o.style.setProperty('text-align',e.style.textAlign,'important')})"
            "}finally{K0.remove()}};XEP();"
            "const P=[];G0.querySelectorAll('*').forEach(e=>{if([...e.childNodes].some(n=>n.nodeType===3&&n.data.trim())){const c=getComputedStyle(e);"
            "P.push(document.fonts.load(`${c.fontStyle} ${c.fontWeight} ${c.fontSize} ${c.fontFamily}`,e.textContent).catch(()=>0))}});"
            "document.fonts.ready.then(XEP);Promise.all(P).then(XEP)}")


def sat_js(sc: dict) -> str:
    """dòng dẫn + dòng phụ đứng SÁT chữ chính thành một cụm: đo mực thật rồi chỉnh lề. Chạy trước fit_js."""
    kd = sc.get("kind")
    if kd == "m_words" and _toan(sc):
        kd = "words"
    elif kd == "m_portrait" and sc.get("kk"):               # vai trò đứng sát trên tên, không chồng lên tên
        kd = "ten"
    elif kd not in ("m_title", "m_number"):
        return ""
    if kd == "ten":
        return ("{" + _INK + "S.querySelectorAll('.tpn,.th0').forEach(e=>{const l=e.querySelector('.lead'),m=e.querySelector('.big');if(!l||!m)return;const A=INK([l]),B=INK([m]);"
                f"m.style.marginTop=(parseFloat(getComputedStyle(m).marginTop)+parseFloat(getComputedStyle(l).fontSize)*{HO}-(B[1]-A[3]))+'px'}})}}")
    if kd == "words":                                        # chữ chạy theo lời: mọi dòng đứng sát nhau, khoảng hở theo dòng nhỏ hơn
        return ("{" + _INK + "const F=e=>parseFloat(getComputedStyle(e.querySelector('.w')||e).fontSize),R=[...S.querySelectorAll('.wl')];"
                f"for(let i=1;i<R.length;i++){{const u=R[i-1],v=R[i],f=F(u)<F(v)?u:v,A=INK([u]),B=INK([v]);v.style.marginTop=(F(f)*{HO + .06:.2f}-(B[1]-A[3]))+'px'}}}}")
    dan, chinh, phu = (".l1", ".l2", ".l3") if kd == "m_title" else (".nl1", ".big", ".nsub")
    ho = (f"const D=(u,v,x,f)=>{{if(!u||!v)return;const p0=INK([f]),X=[p0[0]-14,p0[2]+14];let A=INK([u],u===f?0:X),B=INK([v],v===f?0:X);if(A[2]<A[0])A=INK([u]);if(B[2]<B[0])B=INK([v]);const c=parseFloat(getComputedStyle(f.querySelector('.w')||f).fontSize)*{HO};"
          "x.style.marginTop=(parseFloat(getComputedStyle(x).marginTop)+c-(B[1]-A[3]))+'px'};")
    body = f"const l=S.querySelector('{dan}'),m=S.querySelector('{chinh}'),p=S.querySelector('{phu}');{_INK}{ho}D(l,m,m,l);"
    if kd == "m_title":
        body += "D(m,p,p,p);"
    else:                                                     # số: chân số → vạch → dòng phụ, hai khoảng bằng nhau
        body += ("const v=S.querySelector('.nbar');if(v){const c=p?parseFloat(getComputedStyle(p).fontSize):36,g=c*.5;"
                 "v.style.marginTop=(parseFloat(getComputedStyle(v).marginTop)+g-(v.getBoundingClientRect().top-INK([m])[3]))+'px';"
                 "if(p)p.style.marginTop=(parseFloat(getComputedStyle(p).marginTop)+g-(INK([p])[1]-v.getBoundingClientRect().bottom))+'px'}else if(p)D(m,p,p,p);")
    return "{" + body + "}"


def xep_o(sc: dict, vung) -> dict:
    """→ tham số fit_js cho cảnh cạnh ô người nói: vùng chữ chính + chữ tách riêng [(sel, kiểu, …)]:
    T / P = bám mép trái / phải chữ chính; DT / DP (mép đầu người, đáy) = ngay dưới góc trái / phải chữ chính, cạnh đầu người; A (x0, y0, x1, y1) = ô cố định."""
    t, k = _tach(sc), sc.get("khung") or {}
    x0, y0, x1, y1 = [float(v) for v in vung]
    ra = {"canh": [], "day": False, "to": 1.35}
    tieu = sc.get("kind") == "m_title"
    if k.get("lo") and k["shape"] != "noi_tren":
        dinh, xl, xr, yo = k["lo"]
        y1 = dinh - 18
        if t:
            nang = tieu and any(c in "ạặậẹệịọộợụựỵ" for c in str(sc.get("word") or sc.get("text") or "").lower())
            y1 = dinh + (6 if nang else 44 if tieu else 14)      # tóc đè lên chân chữ chính; có dấu nặng thì chỉ chạm nhẹ, không che mất dấu
            if sc.get("sub"):
                q = ".l3" if tieu else ".nsub"
                ra["canh"] = [(q, "DT", xl - 26, yo - 24) if xl - x0 >= x1 - xr else (q, "DP", xr + 26, yo - 24)]
            ra.update(day=True, to=1.9)
    elif t == "tren":
        dan, phu = (".l1", ".l3") if tieu else (".nl1", ".nsub")
        r = (x1 - x0) * .25
        if sc.get("lead" if tieu else "title"):
            ra["canh"].append((dan, "T", r - 36)); x0 += r
        if sc.get("sub"):
            ra["canh"].append((phu, "P", r - 36)); x1 -= r
        ra["to"] = 1.9
    elif t == "doc":
        ra["canh"] = [(".sh", "A", 600, 150, 960, 690)]
        y0, y1 = 800.0, 1284.0
    ra["vung"] = (x0, y0, x1, y1)
    return ra


def fit_js(vung, canh=(), day: bool = False, to: float = 1.35, ty: float = 1.0, trong: bool = False) -> str:
    """đo khối nội dung thật (chữ, thẻ, nét) rồi co + canh giữa vào vùng (x0, y0, x1, y1 px) — chạy TRƯỚC khi tạo chuyển động."""
    x0, y0, x1, y1 = [round(float(v), 1) for v in vung]
    bo = ",".join(["style"] + [c[0] for c in canh])
    dat, hang = "", any(c[1] in "TP" for c in canh)
    muc = (_INK + f"{{const r=INK([...S.querySelectorAll('.big,.l1,.nl1')].filter(e=>!e.closest('{bo}')));if(r[2]>r[0]){{[a,b,c,d]=r;const v=S.querySelector('.nbar');if(v)add(v.getBoundingClientRect())}}}}") if day or hang else ""
    if canh:
        dat = _INK + (f"const M=()=>INK([...S.querySelectorAll('.big')].filter(e=>!e.closest('{bo}')));let U=[1e9,-1e9];"
                      "const DAT=(e,z,X,Y,r)=>gsap.set(e,{transformOrigin:'0 0',scale:z,x:(X-r[0])/k,y:(Y-r[1])/k});"
                      # (dùng mép mực: co quanh gốc hộp nên bù phần hộp ↔ mực theo z)
                      "const LE=(e,z,X,Y)=>{const h=e.getBoundingClientRect(),i=INK([e]);DAT(e,z,X-(i[0]-h.left)*z,Y-(i[1]-h.top)*z,[h.left,h.top])};")
        for c in canh:
            q, kieu, so = c[0], c[1], [round(v * ty, 1) for v in c[2:]]
            dat += f"{{const e=S.querySelector('{q}');if(e){{const i=INK([e]),w=i[2]-i[0],h=i[3]-i[1],m=M(),v=S.querySelector('.nbar'),f=parseFloat(getComputedStyle(e.querySelector('.w')||e).fontSize)*k*{HO};"
            if kieu == "A":
                dat += f"const r=e.getBoundingClientRect(),z=Math.min({to},{so[2] - so[0]:.1f}/r.width,{so[3] - so[1]:.1f}/r.height);DAT(e,z,{so[0]},{(so[1] + so[3]) / 2:.1f}-r.height*z/2,[r.left,r.top]);"
            elif kieu in "TP":                                # ngang hàng chữ chính, cao ≤ 62% chữ chính, sát mép
                dat += (f"const z=Math.min({to},{so[0]}/w,(m[3]-m[1])*.62/h),X=" + ("m[0]-f*z*2.2-w*z" if kieu == "T" else "m[2]+f*z*2.2")
                        + ";LE(e,z,X,(m[1]+m[3])/2-h*z/2);U=[Math.min(U[0],X,m[0]),Math.max(U[1],X+w*z,m[2])];")
            else:                                             # ngay dưới góc chữ chính (có vạch số thì dưới vạch)
                le = "left" if kieu == "DT" else "right"
                dat += "if(v)m[3]=Math.max(m[3],v.getBoundingClientRect().bottom+9*k);"
                rong = f"{so[0]}-Math.min(m[0],{so[0]}-220*{ty:.3f})" if kieu == "DT" else f"Math.min({x1 - 8 * ty:.1f},Math.max(m[2],{so[0]}+220*{ty:.3f}))-{so[0]}"
                dat += (f"const R={rong},z=Math.min({to},{64 * ty:.1f}/(f/{HO}),R/w,({so[1]}-m[3])/(h+f));e.style.setProperty('text-align','{le}','important');LE(e,z," + (f"{so[0]}-R" if kieu == "DT" else f"{so[0]}+R-w*z") + ",m[3]+f*z);")
            dat += "}}"
        if hang:                                              # cả hàng dẫn | chữ chính | phụ vào giữa khung
            dat += f"if(U[1]>U[0])gsap.set(K0,{{x:'+='+(({x0}+{x1})/2-(U[0]+U[1])/2)}});"
    truoc = "".join(f"gsap.set(S.querySelectorAll('{c[0]}'),{{width:'max-content',margin:0}});" for c in canh)      # trước khi đo: khỏi xô lệch khối chính
    hang_ds = ("S.querySelectorAll('.srs').forEach(e=>gsap.set(e,{width:'max-content'}));const SR=[...S.querySelectorAll('.sr')].filter(e=>{const v=getComputedStyle(e);"      # hàng danh sách có khung / nền: ôm vừa chữ, tính cả khung khi canh
               "return parseFloat(v.borderLeftWidth)>0||!/^(transparent|rgba\\(0, 0, 0, 0\\))$/.test(v.backgroundColor)});SR.forEach(e=>gsap.set(e,{paddingRight:getComputedStyle(e).paddingLeft}));") if trong else ""
    return ("{" + ("" if trong else "const S=q('.stg'),K0=q('.kv');") + truoc + hang_ds + "let a=1e9,b=1e9,c=-1e9,d=-1e9;"
            "const add=r=>{if(r.width<1&&r.height<1)return;a=Math.min(a,r.left);b=Math.min(b,r.top);c=Math.max(c,r.right);d=Math.max(d,r.bottom)};"
            "const tw=document.createTreeWalker(S,NodeFilter.SHOW_TEXT);let n;while(n=tw.nextNode()){if(!n.data.trim()||n.parentElement.closest('" + bo + "'))continue;"
            "const g=document.createRange();g.selectNodeContents(n);add(g.getBoundingClientRect())}"
            "S.querySelectorAll('.ttl').forEach(e=>{const v=getComputedStyle(e);if(parseFloat(v.paddingBottom)>0||parseFloat(v.borderLeftWidth)>0)add(e.getBoundingClientRect())});"   # khung / thẻ sau tiêu đề cũng phải nằm trong vùng
            "S.querySelectorAll('img,.card,.pill,.nbar,.tp,.disc,svg line,svg rect,svg circle,svg path').forEach(e=>{"
            "if(e.getAttribute('opacity')==='0'||e.getAttribute('opacity')==='.0')return;const r=e.getBoundingClientRect();add(r);"
            "const z=/ (\\d+(?:\\.\\d+)?)px \\1px 0px/.exec(' '+getComputedStyle(e).boxShadow);if(z)add({left:r.left,top:r.top,right:r.right+ +z[1],bottom:r.bottom+ +z[1],width:9,height:9})});"      # bóng cứng lệch góc cũng là một phần của thẻ
            + ("SR.forEach(e=>add(e.getBoundingClientRect()));" if trong else "") + ("{" + muc + "}" if muc else "") +
            f"if(c>a){{const w={x1 - x0:.1f},h={y1 - y0:.1f},k=Math.min({to},w/(c-a),h/(d-b));"
            f"gsap.set(K0,{{transformOrigin:'0 0',x:{x0:.1f}+w/2-(a+c)/2*k,y:" + (f"{y1:.1f}-d*k" if day else f"{y0:.1f}+h/2-(b+d)/2*k") + ",scale:k});" + dat + "}}")


# ------------------------------------------------------------------ m_title — tiêu đề hai tầng
def _big_word(word, style, size):
    """chữ chính + kiểu nhấn. Trả (html, selector phụ để vẽ gạch / khối)."""
    word = str(word or "")
    lines = word.split("\n")
    inner = "<br>".join(_words(x, "w bw2") for x in lines)
    if style == "underline":
        return f'<span class=ul>{inner}<i class=u></i></span>'
    if style == "box":
        return f'<span class=bx>{inner}<i class=u></i></span>'
    if style == "serif":
        return f'<span class="sf acc">{inner}</span>'
    if style == "glow":
        return f'<span class=glw>{inner}</span>'
    if style == "plain":
        return inner
    return f'<span class=acc>{inner}</span>'


def t_title(sc, V, D=None):
    W, H = _geom(sc, V)
    lead = str(sc.get("lead") or "").strip()
    word = str(sc.get("word") or sc.get("text") or "").strip().replace("*", "")
    sub = str(sc.get("sub") or "").strip()
    style = sc.get("style") or ("red" if _theme(sc) == "paper" else "underline")
    img = _img(sc.get("image"))
    if len(word) > (11 if V else 18) and " " in word and "\n" not in word and not (
            sc.get("over") and _fit(word, 999, W * (SAFE if V else 0.7), weight=400, ls=.012) >= (110 if V else 90)):
        word = _split2(word)                                   # chồng lên người nói: giữ MỘT dòng nếu vẫn đủ to — không lấn xuống mặt
    over = bool(sc.get("over"))                              # chồng lên người nói: chữ gọn phía trên đầu, không che mặt
    tran = (270 if V else 200) if sc.get("_onmedia") and _toan(sc) else 170 if V else 150      # trên ảnh nền: chữ to thành điểm nhấn (đã né mặt), trên người nói: gọn phía trên đầu
    size = _fit(word, sc.get("size") or (tran if over else (300 if V else 260)), W * (SAFE if V else 0.7), serif=style == "serif",
                weight=600 if style == "serif" else 400, ls=-0.03 if style == "serif" else .012, pad=0.2 if style == "box" else 0)
    lsize = max(44, round(size * 0.25))
    if (sc.get("khung") or {}).get("can") and "\n" in word:
        lsize = max(lsize, round(size * 0.42))                 # chữ chính hai dòng bị co lại cho vừa → chữ dẫn phải to hơn mới đọc được
    lsize = min(lsize, _fit(lead, lsize, W * (SAFE if V else 0.84), weight=500, ls=-0.025), _fit(sub, lsize, W * (SAFE if V else 0.84) / 1.05, weight=700, ls=-0.025))
    if lead:                                                  # chữ dẫn đi LIỀN thành một cụm đọc được (không tách hai đầu dòng)
        row1 = f'<div class=l1 style="font-size:{px(lsize)};text-align:left;position:relative;z-index:2"><span class=lead>{_dong(_hai_dong(lead)) if _tach(sc) == "tren" else _words(lead)}</span></div>'
    else:
        row1 = ""
    # chữ chính có padding-top .26em chừa dấu chồng (Ẩ, Ổ) → bù margin âm để chữ dẫn đứng SÁT chữ chính (khoảng hở ≈ 0,1 cỡ chữ dẫn)
    row2 = f'<div class="l2 big" style="font-size:{px(size)};margin-top:{px(lsize * 0.1 - size * 0.2)};white-space:nowrap">{_big_word(word, style, size)}</div>'
    row3 = (f'<div class=l3 style="font-size:{px(lsize * 1.05)};text-align:right;margin-top:{px(lsize * 0.45)}">'
            f'<span class="lead" style="color:var(--ink);font-weight:700">{_dong(_hai_dong(sub, 10 if _tach(sc) == "tren" else 7) if _tach(sc) else sub, hl=sc.get("sub_hl"), hlcls="sf")}</span></div>') if sub else ""
    top = (11 if V else 9) if img else ((11.5 if V else 8) if over else (36 if V else 30))
    ttl = (f'<div class=tbx style="position:absolute;left:0;right:0;top:{top}%;display:flex;justify-content:center">'
           f'<div class=ttl style="display:inline-flex;flex-direction:column;align-items:stretch">{row1}{row2}{row3}</div></div>')
    grid = (f'<div class="lgrid tg" style="left:12%;right:12%;top:{top - 4}%;height:{30 if V else 46}%"></div>')
    if over:
        grid = '<div class=tg></div>'                        # trên video người nói: không lưới (rối hình)
    obj = ""
    if img:
        bw = " bw" if sc.get("bw", True) else ""
        alpha = _has_alpha(sc.get("image")) if sc.get("image") and not str(sc.get("image")).startswith("data:") else False
        if str(sc.get("image") or "").startswith("3d:"):
            bw = ""                              # icon 3D giữ màu thật
        blend = "" if alpha else " mul soft"
        circ = sc.get("circle")
        ox, ow, oy, oh = (11, 78, 44, 50) if V else (55, 40, 12, 82)
        if not V:
            ttl = ttl.replace('justify-content:center', 'justify-content:flex-start;padding-left:7%')
        disc = ""
        if circ:
            dc = "var(--acc)" if circ in (True, "acc", "red") else "var(--disc)"
            dsz = (ow * W / 100) * 0.78
            disc = (f'<div class="disc od" style="left:{px(ox * W / 100 + ow * W / 200 - dsz / 2)};top:{px(oy * H / 100 + oh * H / 200 - dsz / 2 + 40)};'
                    f'width:{px(dsz)};height:{px(dsz)};background:{dc}"></div>')
        obj = (disc + f'<div class=ob style="position:absolute;left:{ox}%;width:{ow}%;top:{oy}%;height:{oh}%">'
               f'<img class="obj{bw}{blend}" src="{img}"></div>')
    slash = ""
    if sc.get("slash"):
        slash = (f'<svg class=ldr viewBox="0 0 {W} {H}" preserveAspectRatio="none"><path class=sl d="M{-80},{H * .97} C{W * .3},{H * .86} {W * .62},{H * .76} {W + 80},{H * .6}" '
                 f'fill=none stroke="var(--ink)" stroke-width="{70 if V else 60}" stroke-linecap=round /></svg>')
    html = grid + slash + obj + ttl
    t0, t1 = min(_at(sc, 0, .15), .2), _at(sc, 1, .55 if lead else .2)   # chữ dẫn hiện NGAY khi cắt vào — không để khung trống
    t2, t3 = _at(sc, 2, t1 + .55), _at(sc, 3, t1 + .2)
    body = (f"tl.from(q('.tg'),{{opacity:0,scale:.9,duration:.8,ease:'power2.out'}},0);"
            f"WI(Q('.l1 .w'),{t0},.12);SLAM(Q('.l2 .w'),{t1});"
            f"if(q('.l2 .u'))tl.from(q('.l2 .u'),{{scaleX:0,duration:.45,ease:'power3.inOut'}},{t1 + .32});"
            + (f"WI(Q('.l3 .w'),{t2},.1);" if sub else "")
            + (f"if(q('.od'))tl.from(q('.od'),{{scale:0,duration:.6,ease:'expo.out'}},{t3 - .1});"
               f"tl.fromTo(q('.ob'),{{yPercent:22,opacity:0,filter:'blur(16px)'}},{{yPercent:0,opacity:1,filter:'blur(0px)',duration:.85,ease:'expo.out'}},{t3});tl.set(q('.ob'),{{filter:'none'}},{t3 + .86});"
               f"tl.to(q('.ob'),{{y:-18,duration:DD,ease:'sine.inOut'}},{t3 + .85});" if img else "")
            + ("{const p=q('.sl'),L=p.getTotalLength();p.style.strokeDasharray=L;tl.fromTo(p,{strokeDashoffset:L},{strokeDashoffset:0,duration:.7,"
               f"ease:'expo.inOut'}},{max(0.05, t1 - .3)})}}" if slash else ""))
    return _frame(sc, V, html), _js(body, D)


# ------------------------------------------------------------------ m_words — câu nhỏ hiện từng từ
def t_words(sc, V, D=None):
    W, H = _geom(sc, V)
    lines = []
    for i, ln in enumerate((sc.get("lines") or [])[:4]):
        ln = {"text": ln} if isinstance(ln, str) else dict(ln)
        ln["at"] = float(ln.get("at", 0.15 + i * 0.8))
        lines.append(ln)
    if _toan(sc) and lines:
        return _words_cum(sc, V, D, lines, W, H)
    big = sc.get("size") == "big"
    serif = sc.get("style") == "serif"
    longest = max((len(str(x["text"])) for x in lines), default=10)
    size = _fit("x" * min(longest, 28 if big else 34), 130 if big else 84, W * (SAFE if V else 0.62))
    rows = ""
    for i, ln in enumerate(lines):
        txt = str(ln["text"])
        hlc = "sf acc" if serif else "acc hb"
        rows += (f'<div class="wl wl{i}" style="font-size:{px(size)};font-weight:{700 if big else 600};letter-spacing:-.03em;line-height:1.15;'
                 f'text-align:center;margin:{px(size * 0.22)} 0">{_words(txt, hl=ln.get("hl"), hlcls=hlc)}</div>')
    html = (f'<style>.mz .hb{{font-weight:800}}</style><div class=wst style="position:absolute;left:{11 if V else 8}%;right:{11 if V else 8}%;top:0;bottom:{16 if V else 10}%;'
            f'display:flex;flex-direction:column;justify-content:center">{rows}</div>')
    body = ""
    for i, ln in enumerate(lines):
        body += f"WI(Q('.wl{i} .w'),{ln['at']:.3f},.1);"
        if i >= 2:
            body += f"tl.to(Q('.wl{i - 2}'),{{opacity:.35,duration:.4}},{ln['at']:.3f});"
    return _frame(sc, V, html), _js(body, D)


def _words_cum(sc, V, D, lines, W, H):
    """chữ chạy theo lời thành MỘT cụm: từ nhấn chữ khối to màu gradient, phần còn lại chữ nghiêng nhỏ đứng sát trên / dưới."""
    if not any(str(x.get("hl") or "").strip() for x in lines):
        lines[max(range(len(lines)), key=lambda i: (len(lines) > 1 and i > 0, i))]["hl"] = lines[-1]["text"]
    hang = []                                                # (chữ, to?, giây)
    for ln in lines:
        txt, hl = str(ln["text"]).strip(), str(ln.get("hl") or "").strip()
        i = txt.lower().find(hl.lower()) if hl else -1
        phan = [(txt, False)] if i < 0 else [(txt[:i].strip(), False), (txt[i:i + len(hl)], True), (txt[i + len(hl):].strip(" ,"), False)]
        t = ln["at"]
        for x, to in phan:
            if x.strip(" ,.;:"):
                hang.append([x.strip(), to, t])
                t += .16 * len(x.split())
    gop = []                                                 # hai dòng nhỏ liền nhau, ngắn → một dòng
    for h in hang:
        if gop and not h[1] and not gop[-1][1] and len(gop[-1][0]) + len(h[0]) < (20 if V else 30):
            gop[-1][3].append((h[0], h[2])); gop[-1][0] += " " + h[0]
        else:
            gop.append([h[0], h[1], h[2], [(h[0], h[2])]])
    rows, body, co = "", "", []
    for x, to, _, _ in gop:
        fs = _fit(x, 250 if V else 200, W * (.84 if V else .7), weight=400, ls=.012) if to else _fit(x, 88 if V else 70, W * (.8 if V else .6), weight=600, ls=-.01, serif=True)
        if to and fs < (140 if V else 110) and len(x.split()) > 2:      # cụm nhấn dài: hai dòng to thay vì một dòng bé
            x = _split2(x)
            fs = _fit(x, 220 if V else 170, W * (.84 if V else .7), weight=400, ls=.012)
        co.append((x, fs))
    cao = sum(f * (1.32 if g[1] else 1.25) * (x.count("\n") + 1) for (x, f), g in zip(co, gop))      # nhiều từ nhấn: co cả cụm cho lọt khung
    k = min(1, H * (.66 if V else .7) / max(1, cao))
    for i, ((x, fs), (_, to, t, manh)) in enumerate(zip(co, gop)):
        fs = round(fs * k)
        ruot = " ".join(f'<span class="wm{k}">{_words(m)}</span>' for k, (m, _) in enumerate(manh)) if len(manh) > 1 else _dong(x)
        rows += f'<div class="wl wl{i} {"big" if to else "lead"}" style="font-size:{px(fs)};text-align:center;white-space:nowrap{"" if to else ";font-weight:700;opacity:1"}">{ruot}</div>'
        body += "".join(f"WI(Q('.wl{i} .wm{k} .w'),{tm:.3f},.1);" for k, (_, tm) in enumerate(manh)) if len(manh) > 1 else f"WI(Q('.wl{i} .w'),{t:.3f},.1);"
    y_to = [i for i, g in enumerate(gop) if g[1]]
    if sc.get("kk") and sc.get("_mat") and len(y_to) > 1:
        ds, dau = re.findall(r"<div class=\"wl .*?</div>", rows, re.S), 0
        assert len(ds) == len(gop), "dòng chữ chạy không khớp số hàng"
        rows = ""
        for n, cuoi in enumerate(y_to):
            het = len(gop) if n == len(y_to) - 1 else cuoi + 1
            rows += (f'<div class="cum" data-t="{gop[dau][2]:.3f}" style="display:flex;flex-direction:column;align-items:center">' + "".join(ds[dau:het]) + "</div>")
            dau = het
    html = (f'<div class=wst style="position:absolute;left:0;right:0;top:0;bottom:{16 if V else 14}%;display:flex;flex-direction:column;justify-content:center;align-items:center">{rows}</div>')
    return _frame(sc, V, html), _js(body, D)


# ------------------------------------------------------------------ m_object — vật cắt nền + chú thích nét mảnh
def t_object(sc, V, D=None):
    W, H = _geom(sc, V)
    img = _img(sc.get("image"))
    labels = [({"text": x} if isinstance(x, str) else dict(x)) for x in (sc.get("labels") or [])[:4]]
    head = ""
    if sc.get("word") or sc.get("lead"):
        size = _fit(str(sc.get("word", "")), 190 if V else 150, W * (SAFE if V else 0.84), weight=400, ls=.012)
        lead = str(sc.get("lead") or "")
        head = (f'<div class=oh style="position:absolute;left:0;right:0;top:{11.5 if V else 7}%;text-align:center">'
                + (f'<div class=lead style="font-size:{px(max(40, size * .3))};position:relative;z-index:2">{_words(lead)}</div>' if lead else "")
                + f'<div class="big ow2" style="font-size:{px(size)};margin-top:{px(4 - size * .2)}">{_big_word(sc.get("word", ""), sc.get("style") or "red", size)}</div></div>')
    cx, cy, ow, oh = (50, 47, 60, 26) if V else (50, 58, 44, 66)
    bw = " bw" if sc.get("bw", True) else ""
    alpha = _has_alpha(sc.get("image")) if sc.get("image") and not str(sc.get("image")).startswith("data:") else False
    if str(sc.get("image") or "").startswith("3d:"):
        bw = ""                                  # icon 3D giữ màu thật
    disc = ""
    if sc.get("circle"):
        dc = "var(--acc)" if sc["circle"] in (True, "acc", "red") else "var(--disc)"
        d = min(ow * W, oh * H) / 100 * 0.92
        disc = f'<div class="disc od" style="left:{px(cx * W / 100 - d / 2)};top:{px(cy * H / 100 - d / 2)};width:{px(d)};height:{px(d)};background:{dc}"></div>'
    grid = f'<div class="lgrid tg" style="left:{cx - ow / 2 - 8}%;width:{ow + 16}%;top:{cy - oh / 2 - 6}%;height:{oh + 12}%"></div>'
    obj = (f'<div class=ob style="position:absolute;left:{cx - ow / 2}%;width:{ow}%;top:{cy - oh / 2}%;height:{oh}%">'
           f'<img class="obj{bw}{"" if alpha else " mul soft"}" style="object-position:50% 50%" src="{img}"></div>') if img else ""
    # chú thích: xen kẽ trái / phải, đường dẫn mảnh từ nhãn tới mép vật + chấm nhấn
    lab, lines = "", ""
    n = len(labels)
    for i, L in enumerate(labels):
        if V:     # dọc: hai bên vật không đủ chỗ → nhãn xếp HÀNG TRÊN / HÀNG DƯỚI vật, không bao giờ đè lên vật
            up = i % 2 == 0 and not (sc.get("word") or sc.get("lead"))     # có tiêu đề phía trên → mọi nhãn xuống hàng dưới, không đè chữ chính
            row = [j for j in range(n) if ((j % 2 == 0) and not (sc.get("word") or sc.get("lead"))) == up]
            k, m = row.index(i), len(row)
            x = 50 if m == 1 else 24 + 52 * k / (m - 1)
            y = cy - oh / 2 - 7.5 if up else cy + oh / 2 + 2.2
            lab += (f'<div class="olb olb{i}" style="position:absolute;top:{y}%;left:{x}%;transform:translateX(-50%);text-align:center;white-space:nowrap">'
                    f'<div class=mono style="font-size:{px(17)}">{i + 1:02d} //</div>'
                    f'<div style="font-weight:700;font-size:{px(40)};letter-spacing:-.02em;margin-top:{px(4)}">{E(L.get("text", ""))}</div></div>')
            ly = (y + 5.6) if up else (y - 0.6)
            ex, ey = 50 + (x - 50) * 0.45, (cy - oh * 0.22) if up else (cy + oh * 0.22)
            lines += (f'<path class="ll ll{i}" d="M{x * W / 100:.0f},{ly * H / 100:.0f} L{ex * W / 100:.0f},{ey * H / 100:.0f}" fill=none '
                      f'stroke="var(--ink)" stroke-opacity=".55" stroke-width="2.2"/>'
                      f'<circle class="lc lc{i}" cx="{ex * W / 100:.0f}" cy="{ey * H / 100:.0f}" r="9" fill="var(--acc)"/>')
            continue
        left = i % 2 == 0
        y = cy - oh * 0.32 + (oh * 0.64) * (i / max(1, n - 1) if n > 1 else 0.5)
        lx = 6 if left else 94
        ex = cx - ow * 0.18 if left else cx + ow * 0.18
        ey = y + (4 if i % 3 == 0 else -3)
        lab += (f'<div class="olb olb{i}" style="position:absolute;top:{y}%;{"left" if left else "right"}:{100 - lx if not left else lx}%;'
                f'transform:translateY(-120%);text-align:{"left" if left else "right"}">'
                f'<div class=mono style="font-size:{px(17)}">{i + 1:02d} //</div>'
                f'<div style="font-weight:700;font-size:{px(42 if V else 36)};letter-spacing:-.02em;margin-top:{px(4)}">{E(L.get("text", ""))}</div></div>')
        x0 = lx * W / 100 + (0 if left else 0)
        lines += (f'<path class="ll ll{i}" d="M{x0:.0f},{y * H / 100:.0f} L{(lx + (16 if left else -16)) * W / 100:.0f},{y * H / 100:.0f} '
                  f'L{ex * W / 100:.0f},{ey * H / 100:.0f}" fill=none stroke="var(--ink)" stroke-opacity=".55" stroke-width="2.2"/>'
                  f'<circle class="lc lc{i}" cx="{ex * W / 100:.0f}" cy="{ey * H / 100:.0f}" r="9" fill="var(--acc)"/>')
    svg = f'<svg class=ldr viewBox="0 0 {W} {H}" preserveAspectRatio="none">{lines}</svg>' if lines else ""
    html = grid + disc + obj + svg + lab + head
    t0 = _at(sc, 0, .2)
    body = (f"tl.from(q('.tg'),{{opacity:0,duration:.8}},0);"
            + ("SLAM(Q('.ow2 .w'),.15);WI(Q('.oh .lead .w'),.05,.1);if(q('.ow2 .u'))tl.from(q('.ow2 .u'),{scaleX:0,duration:.45,ease:'power3.inOut'},.5);" if head else "")
            + f"if(q('.od'))tl.from(q('.od'),{{scale:0,duration:.6,ease:'expo.out'}},{t0});"
            + (f"tl.fromTo(q('.ob'),{{scale:.82,opacity:0,filter:'blur(18px)'}},{{scale:1,opacity:1,filter:'blur(0px)',duration:.8,ease:'expo.out'}},{t0});tl.set(q('.ob'),{{filter:'none'}},{t0 + .81});"
               f"tl.to(q('.ob'),{{y:-14,rotation:1.2,duration:DD,ease:'sine.inOut'}},{t0 + .8});" if obj else ""))
    for i, L in enumerate(labels):
        t = float(L.get("at", t0 + 0.6 + i * 0.55))
        body += (f"{{const p=q('.ll{i}'),L=p.getTotalLength();p.style.strokeDasharray=L;tl.fromTo(p,{{strokeDashoffset:L}},{{strokeDashoffset:0,"
                 f"duration:.45,ease:'power3.inOut'}},{t:.3f});}}tl.from(q('.lc{i}'),{{attr:{{r:0}},duration:.3,ease:'back.out(3)'}},{t + .35:.3f});"
                 f"WI(q('.olb{i}').children,{t + .1:.3f},.08);")
    return _frame(sc, V, html), _js(body, D)


# ------------------------------------------------------------------ m_portrait — ảnh người thật trên mẩu giấy xé mép
def _torn(seed: str, jag=1.6, n=26) -> str:
    """clip-path đa giác mép giấy xé: 4 cạnh lởm chởm ngẫu nhiên (cố định theo seed), cạnh dưới xé sâu hơn."""
    r = random.Random(seed)
    pts = []
    for i in range(n):                                          # trên: trái → phải
        pts.append((i / (n - 1) * 100, r.uniform(0, jag)))
    for i in range(1, n // 2):                                  # phải: trên → dưới
        pts.append((100 - r.uniform(0, jag * .8), i / (n // 2) * 100))
    for i in range(n):                                          # dưới (xé sâu, răng cưa to): phải → trái
        pts.append((100 - i / (n - 1) * 100, 100 - r.uniform(0, jag * 2.6) - (r.random() < .25) * r.uniform(1, 3)))
    for i in range(1, n // 2):                                  # trái: dưới → trên
        pts.append((r.uniform(0, jag * .8), 100 - i / (n // 2) * 100))
    return "polygon(" + ",".join(f"{x:.2f}% {y:.2f}%" for x, y in pts) + ")"


CSS += """
.mz .tp{position:absolute;filter:drop-shadow(0 calc(22px*var(--s)) calc(30px*var(--s)) rgba(0,0,0,.5))}
.mz .tpp{position:absolute;inset:0;background:#EEEAE1;padding:calc(18px*var(--s)) calc(18px*var(--s)) calc(30px*var(--s))}
.mz .tpp::after{content:"";position:absolute;inset:0;background-image:var(--grn);background-size:calc(160px*var(--s));opacity:.16;mix-blend-mode:multiply}
.mz .tpi{position:relative;width:100%;height:100%;overflow:hidden;background:#222}
.mz .tpi>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 18%;filter:grayscale(1) contrast(1.18) brightness(1.02)}
.mz .tpi::after{content:"";position:absolute;inset:0;background-image:var(--grn);background-size:calc(120px*var(--s));opacity:.22;mix-blend-mode:overlay}
.mz .tape{position:absolute;left:50%;top:calc(-16px*var(--s));width:34%;height:calc(46px*var(--s));transform:translateX(-50%) rotate(-3deg);
 background:rgba(236,228,205,.78);box-shadow:0 2px 6px rgba(0,0,0,.18)}
.mz .tpn{position:absolute;white-space:nowrap;text-align:center}
.mz .tpn .mono{display:block}
.mz .w2{display:inline-block;white-space:pre}     /* tên / vai trò: không tính vào thời gian giữ đọc theo số chữ (.w) */
.mz .big .w2{background-image:var(--gr);-webkit-background-clip:text;background-clip:text;color:transparent;-webkit-text-fill-color:transparent;
 padding:.36em 0 .32em;margin-top:-.1em;margin-bottom:-.2em;line-height:1.04}
"""


def t_portrait(sc, V, D=None):
    """người thật được nhắc tên (nhà khoa học, nhân vật lịch sử, CEO…): ảnh chân dung THẬT đen trắng trên mẩu giấy xé mép, băng dính,
    tên Anton gradient + vai trò Playfair nghiêng sát trên tên. people [{image, name, role, year, at}] (1–3); lead / word = tiêu đề chung."""
    W, H = _geom(sc, V)
    ppl = [dict(p) for p in (sc.get("people") or []) if isinstance(p, dict)][:3]
    if not ppl and sc.get("image"):
        ppl = [{"image": sc.get("image"), "name": sc.get("name") or sc.get("word", ""), "role": sc.get("role") or sc.get("lead", "")}]
    n = max(1, len(ppl))
    grn = _grain()
    # bố cục: (tâm x %, tâm y %, rộng px, góc xoay) — dọc: 1 người to giữa, 2 người lệch so le chéo, 3 người quạt; ngang: xếp hàng
    if V:
        lay = {1: [(50, 38, 580, -2.5)], 2: [(30.5, 33, 356, -4.5), (69.5, 47, 356, 3.5)],       # chừa dải phụ đề (~72% trở xuống)
               3: [(26, 28.5, 280, -5), (50, 54.5, 280, 2), (74, 28.5, 280, 5)]}[n]
        so_le = not (n == 2 and sc.get("word") and sc.get("kk"))
        if not so_le:
            lay = [(28.5, 36, 380, -4), (71.5, 39, 380, 3.5)]
    else:
        so_le = True
        lay = {1: [(50, 39, 380, -2.5)], 2: [(38, 41.5, 330, -4), (62, 43, 330, 3.5)],      # ngang: tên + năm xong trước dải phụ đề (~82%)
               3: [(28, 41, 290, -4.5), (50, 43, 290, 2), (72, 41, 290, 4.5)]}[n]
    html = ""
    for i, (p, (cx, cy, w, rot)) in enumerate(zip(ppl, lay)):
        h = w * 1.28
        img = _img(p.get("image"))
        x0, y0 = cx * W / 100 - w / 2, cy * H / 100 - h / 2
        html += (f'<div class="tp tp{i}" data-khoi-cum="ảnh {E(str(p.get("name", "")))}" style="left:{px(x0)};top:{px(y0)};width:{px(w)};height:{px(h)};transform:rotate({rot}deg)">'
                 f'<div class=tpp style="clip-path:{_torn(str(p.get("name", "")) + str(i))}"><div class=tpi>'
                 + (f'<img src="{img}">' if img else "") + '</div></div><div class=tape></div></div>')
        name = str(p.get("name") or "")
        role = str(p.get("role") or "")
        yr = str(p.get("year") or "")
        ns = _fit(name, (100 if n == 1 else 78 if n == 2 else 58) if V else (80 if n == 1 else 62 if n == 2 else 50), max(w * 1.15, 300) if n > 1 else W * (SAFE if V else .6), weight=400, ls=.012)
        ny = y0 + h + 34 if not (V and n == 2 and i == 0 and so_le) else y0 - 30 - ns * 1.7 - (ns * .42 if role else 0)
        if V and n == 2 and i == 0 and so_le:      # người trên-trái: tên đặt TRÊN ảnh (dưới là ảnh người thứ hai), đáy khối cách mép ảnh
            ny = max(120, y0 - 48 - ns * (1.94 if role else 1.22) - (34 if yr else 0))   # đủ chỗ cho băng dính nhô lên
        bw = w * 1.3 if n > 1 else W * .9         # khối tên chỉ rộng theo thẻ — hai người cạnh nhau không chồng khối
        html += (f'<div class="tpn tpn{i}" style="left:{px(cx * W / 100 - bw / 2)};width:{px(bw)};top:{px(ny)}">'
                 + (f'<div class=lead style="font-size:{px(max(40, ns * .55))};position:relative;z-index:2">{_words(role, "w2")}</div>' if role else "")
                 + f'<div class="big" style="font-size:{px(ns)};margin-top:{px(-ns * .2)}">{_words(name, "w2 nw")}</div>'
                 + (f'<span class=mono style="font-size:{px(22)};margin-top:{px(6)}">{E(yr)}</span>' if yr else "") + '</div>')
    head = ""
    if sc.get("word") and ppl:
        size = _fit(str(sc["word"]), 120 if V else 96, W * (SAFE if V else .8), weight=400, ls=.012)
        lead = str(sc.get("lead") or "")
        head = (f'<div class=th0 style="position:absolute;left:0;right:0;top:{6 if V else 4}%;text-align:center">'
                + (f'<div class=lead style="font-size:{px(max(36, size * .34))};position:relative;z-index:2">{_words(lead)}</div>' if lead else "")
                + f'<div class="big" style="font-size:{px(size)};margin-top:{px(4 - size * .2)}">{_words(sc["word"], "w hw")}</div></div>')
    body = "SLAM(Q('.th0 .hw'),.1);WI(Q('.th0 .lead .w'),.05,.1);" if head else ""
    for i, p in enumerate(ppl):
        t = float(p.get("at", _at(sc, i, .15 + i * .7)))
        rot = lay[i][3]
        body += (f"tl.fromTo(q('.tp{i}'),{{y:{int(H)},rotation:{rot + (9 if i % 2 else -9)},opacity:0}},"     # chờ hẳn ngoài khung, chưa tới lượt không lộ
                 f"{{y:0,rotation:{rot},opacity:1,duration:.7,ease:'back.out(1.25)'}},{t:.3f});"
                 f"tl.from(q('.tp{i} .tape'),{{opacity:0,y:-30,duration:.25,ease:'power2.out'}},{t + .55:.3f});"
                 f"tl.to(q('.tp{i}'),{{y:-12,rotation:{rot + (.8 if i % 2 else -.8)},duration:DD,ease:'sine.inOut'}},{t + .7:.3f});"
                 f"WI(Q('.tpn{i} .lead .w2'),{t + .35:.3f},.07);SLAM(Q('.tpn{i} .nw'),{t + .5:.3f});"
                 f"if(q('.tpn{i} .mono'))tl.from(q('.tpn{i} .mono'),{{opacity:0,duration:.3}},{t + .8:.3f});")
    html = f'<div style="--grn:url({grn});position:absolute;inset:0">{head}{html}</div>'
    return _frame(sc, V, html), _js(body, D)


# ------------------------------------------------------------------ m_nodes — sơ đồ chấm / nét mảnh (kiểu Vanquish)
def _person(x, y, s, cls):
    return (f'<g class="{cls}" transform="translate({x:.0f},{y:.0f})"><circle cx="0" cy="{-s * 1.05:.0f}" r="{s * 0.42:.0f}"/>'
            f'<path d="M{-s * .78:.0f},0 Q{-s * .78:.0f},{-s * .62:.0f} 0,{-s * .62:.0f} Q{s * .78:.0f},{-s * .62:.0f} {s * .78:.0f},0 Z"/></g>')


def t_nodes(sc, V, D=None):
    W, H = _geom(sc, V)
    mode = sc.get("mode") or "fan"
    items = [str(x) for x in (sc.get("items") or [])]
    n = int(sc.get("n") or len(items) or (3 if mode == "venn" else 5))
    n = max(2, min(n, 3 if mode == "venn" else 8))
    hl = sc.get("hl")
    hl = int(hl) if hl is not None else (n // 2 if mode != "venn" else None)
    cx, cy = W / 2, H * (0.42 if V else 0.5)
    span = W * (0.6 if V else 0.5)                    # nhãn hai đầu vẫn trong vùng an toàn 120–960
    toan = _toan(sc) and mode != "venn"               # toàn khung: nút, nhãn to; chữ trên dưới đứng sát sơ đồ
    to = 1.55 if toan else 1
    if toan:
        span = W * (0.64 if V else 0.56)
    svg, js = "", ""
    ats = [float(x) for x in (sc.get("at") or [])]
    base = ats[0] if ats else 0.3
    if mode == "venn":
        r = W * (0.2 if V else 0.12)
        cs = [(cx - r * .62, cy - r * .35), (cx + r * .62, cy - r * .35), (cx, cy + r * .62)][:n]
        if n == 2:
            r = W * (0.25 if V else 0.15)
            cs = [(cx - r * .62, cy), (cx + r * .62, cy)]
        dep = n == 2 and bool(sc.get("kk"))                  # hai vòng: tô màu, tên to nằm TRONG vòng (vòng rỗng + chữ bé bên dưới nhìn trống)
        for i, (x, y) in enumerate(cs):
            if dep:
                mau_ = "var(--acc)" if i else "var(--ink)"
                svg += f'<circle class="vc vc{i}" cx="{x:.0f}" cy="{y:.0f}" r="{r:.0f}" fill="{mau_}" fill-opacity="{.22 if i else .1}" stroke="{mau_}" stroke-opacity=".95" stroke-width="4"/>'
                if i < len(items):
                    ls_ = [items[i]] if _tw(items[i], 800, 0) * 58 <= r * 1.12 else _split2(items[i]).split("\n")
                    fs_ = min(74 if V else 60, r * 1.12 / max(_tw(z, 800, 0) for z in ls_))
                    tx_ = x + (x - cx) * .42
                    svg += (f'<text class="vt{i}" x="{tx_:.0f}" y="{y - (len(ls_) - 1) * fs_ * .56 + fs_ * .34:.0f}" text-anchor="middle" font-size="{fs_:.0f}" font-weight="800" fill="{mau_}">'
                            + "".join(f'<tspan x="{tx_:.0f}" dy="{0 if z == 0 else fs_ * 1.12:.0f}">{E(l_)}</tspan>' for z, l_ in enumerate(ls_)) + "</text>")
                continue
            svg += f'<circle class="vc vc{i}" cx="{x:.0f}" cy="{y:.0f}" r="{r:.0f}" fill="var(--ink)" fill-opacity=".03" stroke="var(--ink)" stroke-opacity=".8" stroke-width="2.4"/>'
            if i < len(items) and n == 2:                   # 2 vòng: nhãn NGOÀI vòng, phía dưới (không đè vùng giao)
                svg += (f'<text class="vt{i}" x="{x + (x - cx) * 0.35:.0f}" y="{y + r + (64 if V else 50):.0f}" text-anchor="middle" '
                        f'font-size="{46 if V else 36}" font-weight="700" fill="var(--ink)">{E(items[i])}</text>')
            elif i < len(items):
                ox, oy = (x - cx) * 0.55, (y - cy) * 0.55
                svg += f'<text class="vt{i}" x="{x + ox:.0f}" y="{y + oy:.0f}" text-anchor="middle" dominant-baseline="middle" font-size="{44 if V else 34}" font-weight="700" fill="var(--ink)">{E(items[i])}</text>'
        svg += f'<circle class=vx cx="{cx:.0f}" cy="{(sum(c[1] for c in cs) / len(cs)):.0f}" r="16" fill="var(--acc)"/>'
        if sc.get("center"):                                # chữ ở vùng giao (vd tên thương hiệu nối hai bên)
            fs = 120 if V else 92                            # chữ chính Anton IN HOA gradient dọc + glow (cùng bộ chữ tiêu đề)
            svg += (f'<defs><linearGradient id=vxg x1=0 y1="{cy - r - (40 if V else 30) - fs * .75:.0f}" x2=0 y2="{cy - r - (40 if V else 30):.0f}" gradientUnits=userSpaceOnUse>'
                    '<stop offset=".06" style="stop-color:var(--g0)"/><stop offset=".42" style="stop-color:color-mix(in srgb,var(--acc) 42%,var(--g0))"/>'
                    '<stop offset=".78" style="stop-color:var(--acc)"/><stop offset="1" style="stop-color:color-mix(in srgb,var(--acc) 78%,#000)"/></linearGradient></defs>'
                    f'<text class=vxc x="{cx:.0f}" y="{cy - r - (40 if V else 30):.0f}" text-anchor="middle" font-size="{fs}" '
                    f'font-family="Anton" letter-spacing="1.5" fill="url(#vxg)" style="filter:drop-shadow(0 0 8px color-mix(in srgb,var(--acc) 55%,transparent)) '
                    f'drop-shadow(0 6px 22px var(--gk))">{E(str(sc["center"]).upper())}</text>'
                    f'<line class=vxl x1="{cx:.0f}" y1="{cy - r - (24 if V else 18):.0f}" x2="{cx:.0f}" y2="{cy - 22:.0f}" stroke="var(--acc)" stroke-width="2.4"/>')
        for i in range(n):
            t = ats[i] if i < len(ats) else base + i * 0.5
            js += (f"{{const c=q('.vc{i}'),L=2*Math.PI*{r:.0f};c.style.strokeDasharray=L;tl.fromTo(c,{{strokeDashoffset:L,opacity:0}},{{strokeDashoffset:0,opacity:1,"
                   f"duration:.7,ease:'expo.inOut'}},{t:.3f});}}" + (f"WI(Q('.vt{i}'),{t + .35:.3f},0);" if i < len(items) else ""))
        tx = ats[n] if len(ats) > n else base + n * 0.5 + .2
        js += (f"tl.from(q('.vx'),{{attr:{{r:0}},duration:.4,ease:'back.out(3)'}},{tx:.3f});"
               f"tl.to(q('.vx'),{{attr:{{r:24}},duration:.5,yoyo:true,repeat:-1,ease:'sine.inOut'}},{tx + .4:.3f});"
               + (f"tl.from(q('.vxl'),{{scaleY:0,transformOrigin:'50% 100%',duration:.4,ease:'expo.out'}},{tx + .1:.3f});"
                  f"tl.from(q('.vxc'),{{y:30,opacity:0,duration:.5,ease:'expo.out'}},{tx + .3:.3f});" if sc.get("center") else ""))
    else:
        xs = [cx - span / 2 + span * i / (n - 1) for i in range(n)]
        by = cy + H * (0.07 if V else 0.12)
        top = (cx, cy - H * (0.12 if V else 0.2))
        svg += f'<rect class=nt x="{top[0] - 15 * to:.0f}" y="{top[1] - 15 * to:.0f}" width="{30 * to:.0f}" height="{30 * to:.0f}" fill="var(--ink)"/>'
        the = None                                          # toàn khung, ít nhánh: mỗi nhánh là một thẻ to có chữ bên trong (chấm bé + nhãn rời nhìn trống)
        if toan and mode != "people" and len(items) == n and n <= (4 if V else 5):
            g_ = 26 if V else 34
            cw = min((W * (.87 if V else .78) - (n - 1) * g_) / n, 420 if V else 460)
            ds = []
            for it in items:
                ls_ = [str(it)]
                if _tw(ls_[0], 800, 0) * (60 if V else 52) > cw * .8 and " " in ls_[0].strip():
                    ls_ = _split2(ls_[0]).split("\n")
                ds.append(ls_)
            fc = min(68 if V else 60, cw * .82 / max(_tw(l_, 800, 0) for ls_ in ds for l_ in ls_))      # các thẻ chung một cỡ chữ
            if fc >= (34 if V else 30):
                nd_ = max(len(ls_) for ls_ in ds)
                the = {"w": cw, "h": nd_ * fc * 1.16 + (92 if V else 76), "fs": round(fc, 1), "ls": ds}
                xs = [cx + (i - (n - 1) / 2) * (cw + g_) for i in range(n)]
                top = (cx, H * (.355 if V else .4)); by = top[1] + H * (.1 if V else .13)
                svg = f'<rect class=nt x="{top[0] - 15 * to:.0f}" y="{top[1] - 15 * to:.0f}" width="{30 * to:.0f}" height="{30 * to:.0f}" fill="var(--ink)"/>'
        labs = []                                           # nhãn từng nút: (cỡ chữ, các dòng)
        for x, it in zip(xs, items):
            fs, ls_ = (38 if V else 30) * to, [str(it)]
            room = min(span / max(1, n - 1) * 0.94, 2 * min(x - W * 0.07, W * 0.93 - x))     # chỗ trống quanh nút: không tràn khung, không chạm nhãn bên
            if _tw(ls_[0], 800, 0) * fs > room:             # nhãn dài → xuống dòng, vẫn chật mới thu nhỏ
                ls_ = _split2(ls_[0]).split("\n")
                fs = max(22 * to if toan and n < 5 else 22, round(min(fs, room / max(_tw(l_, 800, 0) for l_ in ls_)), 1))
            labs.append((fs, ls_))
        if the:
            labs = [(the["fs"], ls_) for ls_ in the["ls"]]
        hop = sc.get("hop", True) and n >= 3               # sáng nhảy lần lượt trái → phải rồi dừng ở mục nhấn
        hl_end = hl
        if hop:
            hl = -1                                         # lúc đầu tất cả trung tính; điểm sáng chạy qua từng mục
        for i, x in enumerate(xs):
            on = i == hl
            col = "var(--acc)" if on else "var(--ink)"
            svg += (f'<line class="nl nl{i}" x1="{top[0]:.0f}" y1="{top[1]:.0f}" x2="{x:.0f}" y2="{by:.0f}" stroke="{col}" stroke-opacity="{1 if on else .5}" '
                    f'stroke-width="{3 if on else 2}" stroke-dasharray="{"0" if on else "6 7"}"/>')
            if mode == "people":
                s = min(78, span / n * 0.36) if V else min(60, span / n * 0.34)
                svg += _person(x, by + s * 1.6, s, f"np np{i}").replace("<g ", f'<g fill="{"var(--acc)" if on else "var(--ink)"}" fill-opacity="{1 if on else .42}" ', 1)
            elif the:
                svg += (f'<g class="nc nc{i}"><rect class="nk nk{i}" x="{x - the["w"] / 2:.0f}" y="{by:.0f}" width="{the["w"]:.0f}" height="{the["h"]:.0f}" rx="28" '
                        f'fill="{col}" fill-opacity="{.36 if on else .07}" stroke="{col}" stroke-opacity="{1 if on else .34}" stroke-width="3"/></g>')
            else:
                svg += f'<rect class="nd nd{i}" x="{x - 12 * to:.0f}" y="{by - 12 * to:.0f}" width="{24 * to:.0f}" height="{24 * to:.0f}" rx="{12 if on else 3}" fill="{col}"/>'
            if i < len(items):
                ly = by + (s * 2.3 if mode == "people" else 70) + (labs[i][0] * .35 if toan else 0)
                fs, ls_ = labs[i]
                if the:                                     # chữ giữa thẻ
                    ly = by + the["h"] / 2 - (len(ls_) - 1) * fs * .59 + fs * .34
                body = E(ls_[0]) if len(ls_) == 1 else "".join(f'<tspan x="{x:.0f}" dy="{0 if k == 0 else fs * 1.18:.0f}">{E(l_)}</tspan>' for k, l_ in enumerate(ls_))
                svg += f'<text class="nx nx{i}" x="{x:.0f}" y="{ly:.0f}" text-anchor="middle" font-size="{fs}" font-weight="{800 if on or the else 600}" fill="{"var(--ink)" if the else col}">{body}</text>'
        js += "tl.from(q('.nt'),{scale:0,transformOrigin:'50% 50%',duration:.4,ease:'back.out(3)'}," + f"{max(.1, base - .2):.3f});"
        moc_ = [f".nc{i}" if the else f".nd{i},.np{i}" for i in range(n)]
        for i in range(n):
            t = ats[i + 1] if len(ats) > i + 1 else base + 0.12 * i + 0.2
            js += (f"tl.fromTo(q('.nl{i}'),{{attr:{{x2:{top[0]:.0f},y2:{top[1]:.0f}}}}},{{attr:{{x2:{xs[i]:.0f},y2:{by:.0f}}},duration:.45,ease:'power3.out'}},{t:.3f});"
                   f"tl.from(Q('{moc_[i]}'),{{opacity:0,scale:{.86 if the else 0},transformOrigin:'50% 50%',duration:.35,ease:'back.out(2.4)'}},{t + .3:.3f});"
                   + (f"WI(Q('.nx{i}'),{t + .35:.3f},0);" if i < len(items) else ""))
        if hop:
            # MỘT con trỏ sáng duy nhất: vạch đỏ dưới nhãn trượt trái → phải hết dãy, quay ngược lại, chậm dần như vòng quay
            # sắp dừng rồi KHOÁ vào mục nhấn (nét gốc đỏ đậm, chấm nảy, vòng gợn, chữ đậm); mục đã đi qua tắt ngay — không bao giờ hai mục cùng sáng
            tr = (ats[n] if len(ats) > n else (ats[-1] if ats else base + 0.12 * (n - 1) + 0.2) + 0.75)
            tgt = hl_end if hl_end is not None and 0 <= hl_end < n else n - 1
            seq = list(range(n)) + list(range(n - 2, tgt - 1, -1))
            if tgt == n - 1:                                    # đích ở mép phải: quét đi về một lượt rồi mới dừng
                seq = list(range(n)) + list(range(n - 2, -1, -1)) + list(range(1, n))
            lys = [by + ((min(78, span / n * 0.36) if V else min(60, span / n * 0.34)) * 2.3 if mode == "people" else 70) for _ in range(n)]
            mws = [max(36.0, max(_tw(l_, 700, 0) for l_ in labs[k][1]) * labs[k][0]) if k < len(labs) else 36.0 for k in range(n)]
            my = lys[0] + 18 + max([(len(l_) - 1) * f_ * 1.18 for f_, l_ in labs], default=0)
            svg += (f'<rect class=nmk x="{xs[seq[0]] - mws[seq[0]] / 2:.0f}" y="{my:.0f}" width="{mws[seq[0]]:.0f}" height="5" fill="{"none" if toan else "var(--acc)"}" opacity="0"/>'
                    f'<circle class=nrp cx="{xs[tgt]:.0f}" cy="{by:.0f}" r="12" fill="none" stroke="{"none" if the else "var(--acc)"}" stroke-width="3" opacity="0"/>')
            js += ("{const RT=tl,SEQ=" + json.dumps(seq) + ",XS=" + json.dumps([round(x) for x in xs]) + ",MW=" + json.dumps([round(w) for w in mws])
                   + ",TG=" + str(tgt) + ",TR=" + f"{tr:.3f}" + ";"
                   "const m=SEQ.length,t0=Math.min(TR,LIM)+.12,avail=Math.max(.6,DD-.55-t0);"
                   "const wt=SEQ.map((_,k)=>k?1+1.6*Math.pow(k/(m-1),2.2):0),sw=wt.reduce((a,b)=>a+b,0),sc=Math.min(.17*(m-1)*1.5,avail*.78)/sw;"
                   "const ON={l:{stroke:'var(--acc)','stroke-opacity':1,'stroke-width':3.4,'stroke-dasharray':'0'},d:{fill:'var(--acc)',rx:12},"
                   "p:{fill:'var(--acc)','fill-opacity':1},x:{fill:'" + ("var(--ink)" if the else "var(--acc)") + "'},k:{fill:'var(--acc)','fill-opacity':.36,stroke:'var(--acc)','stroke-opacity':1}},"
                   "OFF={l:{stroke:'var(--ink)','stroke-opacity':.5,'stroke-width':2,'stroke-dasharray':'6 7'},d:{fill:'var(--ink)',rx:3},"
                   "p:{fill:'var(--ink)','fill-opacity':.42},x:{fill:'var(--ink)','font-weight':" + ("800" if the else "600") + "},k:{fill:'var(--ink)','fill-opacity':.07,stroke:'var(--ink)','stroke-opacity':.34}};"
                   "const S=(i,o,t,parts)=>{(parts||['d','p','x','k']).forEach(k=>{const e=q({l:'.nl',d:'.nd',p:'.np',x:'.nx',k:'.nk'}[k]+i);if(e)RT.set(e,{attr:o[k]},t)})};"
                   "for(let i=0;i<XS.length;i++)S(i,OFF,t0-.01,['l','d','p','x','k']);"
                   "const mk=q('.nmk');RT.fromTo(mk,{attr:{opacity:0}},{attr:{opacity:1},duration:.12},t0);"
                   "let t=t0,prev=-1;"
                   "for(let k=0;k<m;k++){const i=SEQ[k],d=wt[k]*sc;"
                   "let tl_=t;if(k){RT.to(mk,{attr:{x:XS[i]-MW[i]/2,width:MW[i]},duration:d,ease:k===m-1?'power3.out':'power1.inOut'},t);tl_=t+d*(k===m-1?.35:.5);t+=d}"
                   "if(prev>=0&&prev!==i)S(prev,OFF,tl_);S(i,ON,tl_);"
                   "const dn=q('.nd'+i)||q('.np'+i);if(dn)RT.fromTo(dn,{scale:1.35},{scale:1,transformOrigin:'50% 50%',duration:.18,ease:'power2.out',immediateRender:false},tl_);prev=i}"
                   # khoá: nét gốc đỏ, chấm nảy mạnh, vòng gợn, chữ đậm
                   "S(TG,ON,t,['l']);const ln=q('.nl'+TG);if(ln)RT.fromTo(ln,{attr:{'stroke-width':7}},{attr:{'stroke-width':3.4},duration:.45,ease:'power2.out',immediateRender:false},t);"
                   "const dn=q('.nd'+TG)||q('.np'+TG);if(dn)RT.fromTo(dn,{scale:1.9},{scale:1,transformOrigin:'50% 50%',duration:.5,ease:'elastic.out(1,.45)',immediateRender:false},t);"
                   "const tx=q('.nx'+TG);if(tx)RT.set(tx,{attr:{'font-weight':800}},t);"
                   "const rp=q('.nrp');RT.fromTo(rp,{attr:{r:12,opacity:.9}},{attr:{r:70,opacity:0},duration:.6,ease:'power2.out',immediateRender:false},t);}")
    tt, bt = str(sc.get("top") or ""), str(sc.get("bottom") or "")
    if sc.get("kk"):                                          # chữ nghiêng viết IN HOA thì dấu và nét móc dính nhau → viết thường, chỉ hoa chữ đầu
        tt, bt = (x[:1] + x[1:].lower() if x.isupper() and len(x.split()) > 1 else x for x in (tt, bt))
    fs = 62 if V else 46
    if toan:                                                # dòng trên sát nút gốc, dòng dưới sát nhãn (không để khoảng trống)
        day = by + (min(78, span / n * 0.36) * 2.3 if mode == "people" else 70) + max([f_ * (.35 + 1.18 * (len(l_) - 1) + .35) for f_, l_ in labs], default=0)
        if the:
            day = by + the["h"]
        fs = _fit(tt, 96 if V else 74, W * .8, weight=600, ls=-.01, serif=True) if tt else fs
        co_ = _fit(tt.upper(), 190 if V else 150, W * (.86 if V else .7), weight=400, ls=.012) if tt and the else 0
        if 0 < co_ < (104 if V else 84) and len(tt.split()) > 3:      # tiêu đề dài: hai dòng to thay vì một dòng bé
            tt2 = _split2(tt); c2 = _fit(max(tt2.upper().split("\n"), key=len), 150 if V else 110, W * (.86 if V else .7), weight=400, ls=.012)
            if "\n" in tt2 and c2 >= (84 if V else 70):
                tt, co_ = tt2, c2
        if co_ >= (84 if V else 70):                        # tiêu đề to đúng bộ chữ chung
            txt = f'<div class=ntop style="position:absolute;left:0;right:0;bottom:{(H - top[1] + 15 * to + 30) / H * 100:.2f}%;text-align:center"><div class=big style="font-size:{px(co_)}">{_dong(tt, hl=sc.get("hl_word"))}</div></div>'
        else:
            txt = "" if not tt else None
        txt = (txt if txt is not None else(f'<div class="ntop lead" style="position:absolute;left:0;right:0;bottom:{(H - top[1] + 15 * to + 26) / H * 100:.2f}%;text-align:center;font-weight:700;opacity:1;font-size:{px(fs)}">{_words(tt, hl=sc.get("hl_word"))}</div>')) + \
              ((f'<div class="nbot lead" style="position:absolute;left:0;right:0;top:{(day + 34) / H * 100:.2f}%;text-align:center;font-size:{px(_fit(bt, 62 if V else 50, W * .84, weight=600, ls=-.01, serif=True))};font-weight:700;opacity:1">{_words(bt, hl=sc.get("hl_word"))}</div>') if bt else "")
    txt = txt if toan else ((f'<div class=ntop style="position:absolute;left:{11 if V else 8}%;right:{11 if V else 8}%;top:{17 if V else 12}%;text-align:center;font-size:{px(fs)};font-weight:600;'
            f'letter-spacing:-.02em">{_words(tt, hl=sc.get("hl_word"))}</div>') if tt else "") + \
          ((f'<div class=nbot style="position:absolute;left:{11 if V else 8}%;right:{11 if V else 8}%;top:{63 if V else 84}%;text-align:center;font-size:{px(fs * 0.85)};'
            f'font-weight:500;color:var(--mute)">{_words(bt, hl=sc.get("hl_word"))}</div>') if bt else "")
    html = f'<svg class=ldr viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet">{svg}</svg>' + txt
    body = ("WI(Q('.ntop .w'),.08,.08);" if tt else "") + js + \
           (f"WI(Q('.nbot .w'),{(ats[-1] if ats else base + n * .15) + .6:.3f},.08);" if bt else "")
    return _frame(sc, V, html), _js(body, D)


# ------------------------------------------------------------------ m_compare — hai thẻ bo góc chồng lệch + nhãn viên thuốc
def _ve_so(it) -> dict:
    """một vế so sánh: nhận {label|title, value, sub, image, items}; không có số / ảnh / danh sách → tên vế thành chữ lớn, thẻ không bao giờ trống ruột."""
    it = dict(it) if isinstance(it, dict) else {"value": str(it or "")}
    it["label"] = it.get("label") or it.get("title") or ""
    if not (it.get("value") or it.get("image") or it.get("items")):
        it["value"], it["label"] = it.get("text") or it["label"], "" if not it.get("text") else it["label"]
    return it


def t_compare(sc, V, D=None):
    W, H = _geom(sc, V)
    a, b = _ve_so(sc.get("a") or sc.get("left")), _ve_so(sc.get("b") or sc.get("right"))
    if V:
        geo = [(11, 19, 44, 22, -3), (43, 43.5, 46, 25, 2)]       # trong vùng an toàn 120–960; hai thẻ so le, KHÔNG đè nhau (số thẻ trước luôn đọc trọn)
        if a.get("image") and b.get("image"):                     # thẻ ảnh: to hơn, ảnh là nội dung chính
            geo = [(10, 19, 54, 30, -3), (36, 43, 54, 30, 2.5)]
        elif _toan(sc) and not any(x.get("image") or x.get("items") for x in (a, b)):      # chỉ có một chữ / số: hai thẻ rộng so le, chữ to
            geo = [(8, 17.5, 66, 22, -2), (26, 43.8, 66, 24.2, 1.5)]
    else:
        geo = [(14, 22, 32, 58, -3), (50, 18, 36, 66, 2)]
        if _toan(sc) and not any(x.get("image") or x.get("items") for x in (a, b)):      # chỉ có một chữ / số: thẻ thấp lại, chữ to lên → không rỗng ruột
            geo = [(9, 25, 38, 48, -2), (51, 22, 40, 54, 1.5)]
    if sc.get('_vh'):                                              # nằm cạnh ô người nói: hai thẻ đứng ngang hàng cho to rõ
        geo = [(5, 23, 43, 38, -2), (52, 21, 43, 42, 1.5)]
    cards = ""
    for i, (it, (x, y, w, h, rot)) in enumerate(zip((a, b), geo)):
        img = _img(it.get("image"))
        val = str(it.get("value", ""))
        ds = [str(x.get("text", "")) if isinstance(x, dict) else str(x) for x in (it.get("items") or [])][:4]
        if img:
            body = f'<img src="{img}">'
        elif ds and not val:                                          # mỗi vế một danh sách ngắn
            fs = min(88 if V else 84, min(_fit(z, 200, w * W / 100 * .8, weight=700) for z in ds), (h * H / 100 - 110) / (len(ds) * 1.5))
            body = (f'<div style="position:absolute;inset:{px(98 if V else 90)} 0 {px(20)};display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center">'
                    + "".join(f'<div style="font-weight:700;font-size:{px(fs)};line-height:1.45;white-space:nowrap{";color:var(--acc)" if i else ""}">{E(z)}</div>' for z in ds) + '</div>')
        else:
            ph = (34 if V else 30) * 2 + 30                           # nhãn nằm gọn TRONG thẻ, trên số — không cưỡi lên mép thẻ
            to_ = _toan(sc)
            vs = min(_fit(val, (250 if V else 270) if to_ else 170 if V else 150, w * W / 100 * 0.82, weight=400, ls=.012), max(60, (h * H / 100 - ph - ((104 if to_ else 70) if it.get("sub") else 20)) / 1.25))
            ss = (min(52 if V else 50, _fit(str(it.get("sub") or "."), 52, w * W / 100 * .84, weight=600, ls=-.01, serif=True)) if to_ else 36 if V else 30)
            sm = 18 + (vs * .13 if to_ and re.search("[ẠẶẬẸỆỊỌỘỢỤỰỴ]", val.upper()) else 0)      # chữ có dấu nặng: dòng phụ lùi xuống, không chạm chấm
            body = (f'<div style="position:absolute;inset:{px(ph)} 0 {px(20)};display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:0 6%">'
                    f'<div class=big style="font-size:{px(vs)};{"color:var(--acc)" if i else ""}"><span class=dx>{E(val)}</span></div>'
                    + (f'<div class=lead style="font-size:{px(ss)};margin-top:{px(sm)}">{E(it.get("sub", ""))}</div>' if it.get("sub") else "")
                    + '</div>')
        lab = str(it.get("label") or ("Trước" if not i else "Sau"))
        cards += (f'<div class="card cc{i}" style="left:{x}%;top:{y}%;width:{w}%;height:{h}%;transform:rotate({rot}deg);z-index:{i + 1}">{body}</div>'
                  f'<div class="cp cp{i}" style="position:absolute;left:{x + (4 if not i else w - 4)}%;top:{y}%;transform:translate({"0" if not i else "-100%"},{px(30)}) rotate({rot}deg);z-index:5">'
                  f'<span class="pill{" on" if i else ""}" style="font-size:{px(34 if V else 30)}">{E(lab)}</span></div>')
    title = str(sc.get("title") or "")
    head = (f'<div class=chd style="position:absolute;left:{11 if V else 8}%;right:{11 if V else 8}%;top:{(8 if sc.get("_vh") else 11.5) if V else 6}%;text-align:center;font-size:{px(max(64 if V else 54, _fit(title, 88 if V else 78, W * (.78 if V else .8), weight=800, ls=-.04)) if _toan(sc) else 64 if V else 54)};'
            f'font-weight:800;letter-spacing:-.04em">{_words(title, hl=sc.get("hl"))}</div>') if title else ""
    verdict = str(sc.get("verdict") or "")
    vd = (f'<div class=cvd style="position:absolute;left:{11 if V else 8}%;right:{11 if V else 8}%;top:{70.5 if V else 88}%;text-align:center;font-size:{px(46 if V else 38)};font-weight:600">'
          f'{_words(verdict, hl=sc.get("verdict_hl"), hlcls="sf acc")}</div>') if verdict else ""
    html = head + cards + vd
    t0, t1 = _at(sc, 0, .25), _at(sc, 1, 1.0)
    t2 = _at(sc, 2, t1 + .7)
    body = (("WI(Q('.chd .w'),.05,.08);" if title else "")
            + f"tl.fromTo(q('.cc0'),{{xPercent:-120,opacity:0,filter:'blur(18px)'}},{{xPercent:0,opacity:1,filter:'blur(0px)',duration:.7,ease:'expo.out'}},{t0});tl.set(q('.cc0'),{{filter:'none'}},{t0 + .71});"
            f"tl.from(q('.cp0'),{{opacity:0,y:18,duration:.35,ease:'power2.out'}},{t0 + .35});"
            f"tl.fromTo(q('.cc1'),{{xPercent:120,opacity:0,filter:'blur(18px)'}},{{xPercent:0,opacity:1,filter:'blur(0px)',duration:.7,ease:'expo.out'}},{t1});tl.set(q('.cc1'),{{filter:'none'}},{t1 + .71});"
            f"tl.from(q('.cp1'),{{opacity:0,y:18,duration:.35,ease:'power2.out'}},{t1 + .35});"
            f"tl.to(q('.cc0'),{{opacity:.5,scale:.96,duration:.5,ease:'power2.out'}},{t1 + .4});"
            f"tl.to(q('.cc1'),{{scale:1.03,duration:.5,ease:'power2.out'}},{t1 + .4});"
            + (f"WI(Q('.cvd .w'),{t2},.09);" if verdict else ""))
    return _frame(sc, V, html), _js(body, D)


# ------------------------------------------------------------------ m_number — số khổng lồ đếm + vạch đỏ chạy
def _num_fmt(v: float, d: int, en=False) -> str:
    s = f"{v:,.{d}f}"
    return s if en else s.replace(",", "X").replace(".", ",").replace("X", ".")


def t_number(sc, V, D=None):
    W, H = _geom(sc, V)
    d = int(sc.get("decimals", 0) or 0)
    vt = float(sc.get("value_to", sc.get("value", 0)) or 0)
    en = sc.get("locale") == "en"
    pre, unit = str(sc.get("prefix") or ""), str(sc.get("unit") or "")
    s = _num_fmt(vt, d, en)
    toan = _toan(sc)
    if pre.strip() and (pre.endswith(" ") or pre.strip()[-1].isalpha()):      # "hơn 120": khoảng trắng cuối bị trình duyệt nuốt → chừa lề thật
        pre = pre.strip() + "\u00a0"
    size = _fit(pre + s + "x" * round(len(unit) * 0.45 + (0.3 if unit else 0)), (400 if toan else 330) if V else (320 if toan else 270), W * ((.9 if toan else SAFE) if V else (.66 if toan else 0.6)), weight=400, ls=.012)
    if toan:                                                 # đo bề rộng thật cả số lẫn đơn vị → cụm số đầy khung, không lọt thỏm giữa khoảng trống
        size = round(min(560 if V else 420, W * (.86 if V else .68) / (_tw(pre + s, 400, .012) + (.36 * _tw(unit, 600, -.01, True) + .14 if unit else 0))), 1)
    h = max(float(sc.get("hit_at", 1.6) or 1.6), 0.9)
    title, sub = str(sc.get("title") or ""), str(sc.get("sub") or "")
    lw = W * (0.8 if V else 0.56)
    tach = _tach(sc)
    if tach or (sc.get("khung") or {}).get("can"):           # chữ chính lấp đầy chỗ: vạch dài bằng con số
        lw = size * (_tw(pre + s, 400, .012) + (.36 * _tw(unit, 600, -.01, True) + .12 if unit else 0))
    html = (f'<div style="position:absolute;left:0;right:0;top:{34 if V else 28}%;display:flex;justify-content:center">'
            f'<div style="display:inline-flex;flex-direction:column;align-items:stretch">'
            + (f'<div class="nl1 lead" style="position:relative;z-index:2;font-size:{px(max(40, size * .2))};text-align:left">{_dong(_hai_dong(title)) if tach == "tren" else _words(title)}</div>' if title else "")
            + f'<div class=big style="font-size:{px(size)};white-space:nowrap;margin-top:{px(size * .06)}"><span class=npre>{E(pre)}</span><span class=nv data-v="{E(s)}">{_num_fmt(0, d, en)}</span>'
            + (f'<span class="sf nu" style="font-size:.36em;margin-left:.12em;letter-spacing:-.01em;color:var(--acc)">{E(unit)}</span>' if unit else "")
            + '</div>'
            + ("" if toan else f'<div class=nbar style="position:relative;height:{px(3)};width:{px(lw)};background:var(--line);margin-top:{px(34)}">'
            f'<div class=nfill style="position:absolute;left:0;top:0;bottom:0;width:100%;background:var(--acc);transform-origin:0 50%"></div>'
            f'<div class=ndot style="position:absolute;right:{px(-10)};top:{px(-8.5)};width:{px(20)};height:{px(20)};border-radius:50%;background:var(--acc)"></div></div>')
            + (f'<div class=nsub style="font-size:{px(max(44 if V else 36, size * .17) if toan else 44 if V else 36)};font-weight:600;margin-top:{px(30)};text-align:{"left" if tach == "tren" or toan else "right"}">{_dong(_hai_dong(sub, 10 if tach == "tren" else 7) if tach else sub, hl=sc.get("hl"))}</div>' if sub else "")
            + '</div></div>')
    js = (("WI(Q('.nl1 .w'),.1,.1);" if title else "")
          + ("" if toan else f"tl.from(q('.nfill'),{{scaleX:0,duration:{h - .2:.2f},ease:'power3.inOut'}},.25);"
             f"tl.from(q('.ndot'),{{x:-{lw:.0f}*K,duration:{h - .2:.2f},ease:'power3.inOut'}},.25);")
          + f"{{const o={{v:0}};tl.to(o,{{v:{vt},duration:{h - .25:.2f},ease:'power3.out',onUpdate:()=>{{q('.nv').textContent=o.v.toLocaleString('{'en-US' if en else 'vi-VN'}',"
          f"{{minimumFractionDigits:{d},maximumFractionDigits:{d}}})}}}},.25);}}"
          + ("" if toan else f"tl.fromTo(q('.ndot'),{{scale:1}},{{scale:1.9,duration:.2,yoyo:true,repeat:1,ease:'power2.out',immediateRender:false}},{h});")
          + (f"tl.from(q('.nu'),{{opacity:0,x:-20,filter:'blur(10px)',duration:.4,ease:'expo.out'}},{h - .15});" if unit else "")
          + (f"WI(Q('.nsub .w'),{h + .2:.2f},.08);" if sub else ""))
    return _frame(sc, V, html), _js(js, D)


# ------------------------------------------------------------------ m_steps — danh sách bước, chỉ số đơn cách, mục đang nói đỏ
def t_steps(sc, V, D=None):
    W, H = _geom(sc, V)
    items = [(x if isinstance(x, str) else x.get("text", "")) for x in (sc.get("items") or [])[:5]]
    title = str(sc.get("title") or "")
    n = len(items)
    anh = bool(sc.get("_onmedia")) and _toan(sc)            # danh sách nằm trên ảnh: đặt trong tấm tối mờ, chữ to
    fs = (100 if V else 76) if _toan(sc) and n <= 3 else 70 if V else 52
    fs = min(fs, min((_fit(t, fs, W * (0.68 if V else 0.5), weight=700, ls=-0.03) for t in items), default=fs))
    rows = "".join(
        f'<div class="sr sr{i}" style="display:flex;align-items:baseline;gap:{px(26)};padding:{px(26)} 0;border-bottom:1.5px solid var(--line)">'
        f'<span class="mono si" style="font-size:{px(24)};min-width:{px(84)}">{i + 1:02d} //</span>'
        f'<span class=st style="font-size:{px(fs)};font-weight:700;letter-spacing:-.03em">{E(t)}</span></div>' for i, t in enumerate(items))
    head = (f'<div class=sh style="margin-bottom:{px(30)}"><div class=mono style="font-size:{px(18)};margin-bottom:{px(14)}">01 — {n:02d}</div>'
            f'<div class=big style="font-size:{px(_fit(title, 110 if V else 90, W * (SAFE if V else 0.84), weight=400, ls=.012))}">{_dong(_ngat(title, 9) if _tach(sc) else title, hl=sc.get("hl"))}</div></div>') if title else ""
    html = (f'<div class=sbx style="position:absolute;left:{11 if V else 26}%;right:{11 if V else 26}%;top:{24 if V else 16}%">{head}'
            f'<div class=srs style="position:relative{f";background:rgba(10,12,18,.62);border-radius:{px(34)};padding:{px(14)} {px(40)}" if anh else ""}">{rows}</div></div>')
    js = "WI(Q('.sh .big .w'),.1,.08);tl.from(Q('.sh .mono'),{opacity:0,duration:.4},.05);" if title else ""
    for i in range(n):
        t = _at(sc, i, .45 + i * .55)
        if anh and i == 0:                                   # tấm nền hiện cùng dòng đầu tiên, không đứng trống chờ chữ
            js += f"tl.from(q('.srs'),{{opacity:0,duration:.3,ease:'power2.out'}},{max(0, t - .12):.3f});"
        js += (f"tl.fromTo(q('.sr{i}'),{{clipPath:'inset(-30% 0 100% 0)',y:20,filter:'blur(10px)'}},{{clipPath:'inset(-30% 0 -30% 0)',y:0,filter:'blur(0px)',"
               f"duration:.45,ease:'expo.out'}},{t});tl.set(q('.sr{i}'),{{filter:'none'}},{t + .46});tl.fromTo(q('.sr{i} .si'),{{color:'var(--mute)'}},{{color:'{'var(--acc)'}',duration:.2}},{t});")
        if i:
            js += (f"tl.to(q('.sr{i - 1} .st'),{{opacity:.38,duration:.3}},{t});tl.to(q('.sr{i - 1} .si'),{{color:'var(--mute)',duration:.3}},{t});")
    return _frame(sc, V, html), _js(js, D)


# ------------------------------------------------------------------ m_chart — đường mảnh tự vẽ, chấm đỏ cuối đường
def t_chart(sc, V, D=None):
    W, H = _geom(sc, V)
    vf, vt = float(sc.get("value_from", 0) or 0), float(sc.get("value_to", 0) or 0)
    sfx = str(sc.get("suffix", "%") if sc.get("suffix") is not None else "%")
    h = max(float(sc.get("hit_at", 2.0) or 2.0), 1.0)
    cw, ch = (W * 0.8, H * 0.24) if V else (W * 0.56, H * 0.4)
    x0, y0 = (W - cw) / 2, H * (0.46 if V else 0.42)
    up = vt >= vf
    ys = [0.86, 0.74, 0.79, 0.6, 0.64, 0.38, 0.12] if up else [0.14, 0.27, 0.22, 0.44, 0.4, 0.68, 0.88]
    pts = [(x0 + i * cw / (len(ys) - 1), y0 + y * ch) for i, y in enumerate(ys)]
    d = f"M{pts[0][0]:.0f},{pts[0][1]:.0f}" + "".join(
        f" C{(a[0] + b[0]) / 2:.0f},{a[1]:.0f} {(a[0] + b[0]) / 2:.0f},{b[1]:.0f} {b[0]:.0f},{b[1]:.0f}" for a, b in zip(pts, pts[1:]))
    grid = "".join(f'<line x1="{x0:.0f}" x2="{x0 + cw:.0f}" y1="{y0 + k * ch / 4:.0f}" y2="{y0 + k * ch / 4:.0f}" stroke="var(--ink)" stroke-opacity=".09" stroke-width="1.5"/>' for k in range(5))
    svg = (f'<svg class=ldr viewBox="0 0 {W} {H}" preserveAspectRatio="none"><g class=cg>{grid}</g>'
           f'<path class=cl d="{d}" fill=none stroke="var(--ink)" stroke-width="4" stroke-linecap=round />'
           f'<circle class=cr cx="{pts[0][0]:.0f}" cy="{pts[0][1]:.0f}" r="26" fill="none" stroke="var(--acc)" stroke-width="2.5" opacity=".0"/>'
           f'<circle class=cd cx="{pts[0][0]:.0f}" cy="{pts[0][1]:.0f}" r="13" fill="var(--acc)"/></svg>')
    title, label, sub = str(sc.get("title") or ""), str(sc.get("label") or ""), str(sc.get("sub") or "")
    vs = 200 if V else 170
    head = (f'<div class=chh style="position:absolute;left:{x0 / W * 100:.1f}%;top:{(y0 - H * (0.2 if V else 0.3)) / H * 100:.1f}%">'
            + (f'<div class="lead cht" style="font-size:{px(44 if V else 36)}">{_words(title)}</div>' if title else "")
            + f'<div class=big style="font-size:{px(vs)};margin-top:{px(8)}"><span class=cv>{_num_fmt(vf, 1 if vf != int(vf) or vt != int(vt) else 0)}</span><span class="sf acc" style="font-size:.5em">{E(sfx)}</span></div></div>')
    foot = ""
    if label or sub:
        foot = (f'<div class=chf style="position:absolute;left:{x0 / W * 100:.1f}%;right:{x0 / W * 100:.1f}%;top:{(y0 + ch) / H * 100 + 3:.1f}%;'
                f'display:flex;justify-content:space-between;align-items:baseline"><span class=mono style="font-size:{px(19)}">{E(label)}</span>'
                f'<span style="font-size:{px(40 if V else 32)};font-weight:600">{_words(sub)}</span></div>')
    html = svg + head + foot
    dec = 1 if (abs(vt) < 100 and vt != int(vt)) or (abs(vf) < 100 and vf != int(vf)) else 0
    js = ("tl.from(Q('.cg line'),{attr:{x2:" + f"{x0:.0f}" + "},duration:.7,ease:'expo.out',stagger:.05},0);"
          + ("WI(Q('.cht .w'),.05,.08);" if title else "") + "SLAM(Q('.chh .big>span'),.15);"
          f"{{const p=q('.cl'),L=p.getTotalLength(),c=q('.cd'),r=q('.cr');p.style.strokeDasharray=L;p.style.strokeDashoffset=L;"
          f"const o={{k:0}};tl.to(o,{{k:1,duration:{h - .3:.2f},ease:'power2.inOut',onUpdate:()=>{{p.style.strokeDashoffset=L*(1-o.k);"
          f"const pt=p.getPointAtLength(L*o.k);c.setAttribute('cx',pt.x);c.setAttribute('cy',pt.y);r.setAttribute('cx',pt.x);r.setAttribute('cy',pt.y);"
          f"q('.cv').textContent=({vf}+({vt}-{vf})*o.k).toLocaleString('vi-VN',{{minimumFractionDigits:{dec},maximumFractionDigits:{dec}}})}}}},.3);"
          f"tl.fromTo(r,{{attr:{{r:14}},opacity:.9}},{{attr:{{r:52}},opacity:0,duration:.8,ease:'power2.out',repeat:2}},{h});}}"
          + ("WI(Q('.chf > *'),.6,.1);" if foot else ""))
    return _frame(sc, V, html), _js(js, D)


T = {"m_title": t_title, "m_words": t_words, "m_object": t_object, "m_portrait": t_portrait, "m_nodes": t_nodes, "m_compare": t_compare,
     "m_number": t_number, "m_steps": t_steps, "m_chart": t_chart}


def fx_fn(kind):
    """bản cho thagent/fx.py: (sc, V, tone) → (html, js)."""
    def f(sc, V, tone):
        html, js = T[kind](sc, V, sc.get("_D"))
        return f"<style>{CSS}</style>" + html, js
    return f


def beats(sc: dict, D: float) -> list[float]:
    at = [float(x) for x in sc.get("at") or [] if x is not None]
    for key in ("lines", "labels", "items", "people"):
        at += [float(x.get("at")) for x in sc.get(key) or [] if isinstance(x, dict) and x.get("at") is not None]
    if sc.get("hit_at"):
        at.append(float(sc["hit_at"]))
    return sorted({round(x, 2) for x in [0.0, 0.3, 0.8] + at if x < D})


def sfx(sc: dict, D: float) -> list[tuple[float, str, float]]:
    """SFX tiết chế: một tiếng lướt lúc tăng tốc vào, tiếng chạm nhẹ đúng lúc chữ chính / mục / nhãn hiện."""
    k = sc.get("kind")
    out = [(0.0, "u_swish", -17.0)]
    if k == "m_title":
        out.append((_at(sc, 1, .55 if sc.get("lead") else .2), "hit_03", -15.0))
    elif k in ("m_words",):
        out += [(float((x if isinstance(x, dict) else {}).get("at", .15 + i * .8)), "pop_02", -19.0) for i, x in enumerate(sc.get("lines") or [])]
    elif k == "m_object":
        out += [(float((x if isinstance(x, dict) else {}).get("at", .8 + i * .55)), "pop_05", -18.0) for i, x in enumerate(sc.get("labels") or [])]
    elif k == "m_portrait":
        out += [(float((x if isinstance(x, dict) else {}).get("at", .15 + i * .7)) + .62, "hit_03" if i == 0 else "pop_05", -17.0)
                for i, x in enumerate(sc.get("people") or [])]
    elif k in ("m_steps", "m_nodes"):
        out += [(t, f"pop_0{(i * 3) % 10}", -18.0) for i, t in enumerate([float(x) for x in sc.get("at") or []])]
    elif k == "m_compare":
        out += [(_at(sc, 0, .25), "pop_02", -16.0), (_at(sc, 1, 1.0), "pop_05", -16.0)]
    elif k in ("m_number", "m_chart"):
        hh = max(float(sc.get("hit_at", 1.6) or 1.6), 0.9)
        out += [(.3, "tick_01", -18.0), (hh, "hit_03", -15.0)]
    return [(t, a, g) for t, a, g in out if t < D - 0.2]


def ne_mat_js(sc: dict) -> str:
    """tiêu đề trên ảnh nền có người: dời cả cụm chữ tới chỗ trống gần nhất, không đè lên mặt. sc["_mat"] = [[x0, y0, x1, y1] 0..1], sc["_day"] = mép trên phụ đề 0..1."""
    if not (sc.get("kk") and sc.get("_mat")):
        return ""
    # đo lúc chữ ĐÃ ĐỨNG YÊN (tua tới 72% cảnh rồi trả lại): đo ở giây 0 thì chữ còn nằm ngoài chỗ của nó (trượt, quét, che) → vẫn đè mặt
    return ("{const NE=()=>{const T0=tl.time();tl.seek(S+D*.72,true);try{NE1()}finally{tl.seek(T0,true)}};const NE1=()=>{const G=q('.mz'),M=" + json.dumps(sc["_mat"]) + f",W=innerWidth,H=innerHeight,DY={float(sc.get('_day') or .82)}*H;if(!G)return;G.style.translate='';G.style.scale='';"
            "const L=[...G.querySelectorAll('.cum')],K=L[0]&&L[0].parentElement;(G._tw||[]).forEach(t=>t.kill());G._tw=[];(G._goc||[]).forEach(([t,v])=>t.startTime(v));G._goc=[];if(K){K.style.display='flex';L.forEach(e=>{e.style.gridArea='';e.style.opacity='';e.style.visibility=''})}"
            "const thu=()=>{G.style.translate='';G.style.scale='';let a=1e9,b=1e9,c=-1e9,d=-1e9;G.querySelectorAll('.l1,.l2,.l3,.wl,.nl1,.nsub,.big,.sh,.srs').forEach(e=>{const g=document.createRange();g.selectNodeContents(e);const r=(e.classList.contains('srs')?e:g).getBoundingClientRect();"
            "if(r.width<2)return;a=Math.min(a,r.left);b=Math.min(b,r.top);c=Math.max(c,r.right);d=Math.max(d,r.bottom)});if(c<a)return true;"
            "const de=(x,y)=>M.reduce((s,m)=>s+Math.max(0,Math.min(c+x,m[2]*W)-Math.max(a+x,m[0]*W))*Math.max(0,Math.min(d+y,m[3]*H)-Math.max(b+y,m[1]*H)),0),"
            "dm=(x,y)=>M.reduce((s,m)=>Math.max(s,Math.max(0,Math.min(c+x,m[2]*W)-Math.max(a+x,m[0]*W))*Math.max(0,Math.min(d+y,m[3]*H)-Math.max(b+y,m[1]*H))),0);"
            "if(!de(0,0))return true;const g=G.getBoundingClientRect(),X=(a+c)/2,Y=(b+d)/2,w=c-a,h=d-b;let t,ok=false;"
            "for(const z of [1,.86,.74,.62,.54,.74]){a=X-w*z/2;c=X+w*z/2;b=Y-h*z/2;d=Y+h*z/2;t=[1e18,0,0];const x0=Math.min(0,.06*W-a),x1=Math.max(0,.94*W-c),y0=Math.min(0,.06*H-b),y1=Math.max(0,DY-d);"
            "for(let i=0;i<=24;i++)for(let j=0;j<=24;j++){const x=j==24?0:x0+(x1-x0)*j/23,y=i==24?0:y0+(y1-y0)*i/23,v=de(x,y)*50+Math.abs(x)+Math.abs(y);if(v<t[0])t=[v,x,y]}"
            "if(z<1||G.style.scale){G.style.transformOrigin=`${X-g.left}px ${Y-g.top}px`;G.style.scale=z}if(dm(t[1],t[2])<=(z<.6?.06:.002)*w*z*h*z){ok=true;break}}"          # không chỗ nào đủ rộng → thu cụm chữ lại; mặt chiếm gần hết khung thì thu vừa, đặt ở chỗ đè ít nhất
            "G.style.translate=`${t[1]}px ${t[2]}px`;return ok};if(!thu()&&K){K.style.display='grid';K.style.placeItems='center';K.style.alignContent='center';"
            "const N=L.length,CU=S+D-1.15,A=L.map(e=>Math.max(S+.05,S+(+e.dataset.t||0)));for(let i=1;i<N;i++)A[i]=Math.max(A[i],A[i-1]+.7);"
            "if(A[N-1]>CU){A[N-1]=Math.max(CU,S+.05);for(let i=N-2;i>=0;i--)A[i]=Math.min(A[i],A[i+1]-.7);if(A[0]<S+.05)A.forEach((_,i)=>{A[i]=S+.05+(A[N-1]-S-.05)*i/(N-1)})}"          # mỗi ý hiện đúng lúc giọng đọc tới, cách nhau ≥ 0,7 giây
            "L.forEach((e,i)=>{e.style.gridArea='1/1';const tw=tl.getTweensOf([...e.querySelectorAll('*')]),g=Math.min(...tw.map(t=>t.startTime()));tw.forEach(t=>{G._goc.push([t,t.startTime()]);t.startTime(t.startTime()-g+A[i])});"
            "if(i){const ra=gsap.fromTo(e,{autoAlpha:0},{autoAlpha:1,duration:.04,ease:'none',paused:true});ra.paused(false);tl.add(ra,A[i]);G._tw.push(ra)}"
            "if(i<N-1){const an=gsap.to(e,{autoAlpha:0,duration:.12,ease:'none',paused:true});an.paused(false);tl.add(an,A[i+1]-.12);G._tw.push(an)}});thu()}};NE();document.fonts.ready.then(NE);setTimeout(NE,60)}")


# ------------------------------------------------------------------ pack "minimal": lời gọi cũ → mẫu tối giản
def _pack(kind_fn, conv):
    def f(sc, V, P, panel=None):
        s2 = conv(dict(sc))
        s2.setdefault("theme", P.get("theme", "dark"))
        s2.setdefault("_acc", P.get("acc", ACC))
        s2.setdefault("label", P.get("label"))
        if sc.get("_onmedia") or P.get("over"):
            s2.setdefault("over", True)
        html, js = kind_fn(s2, V, sc.get("_Dk"))
        return html, js + ne_mat_js(sc), CSS
    return f


def _from_headline(sc):
    lines = [str(x) for x in (sc.get("lines") or ([sc.get("text")] if sc.get("text") else []))]
    mark = sc.get("mark") or "under"
    style = {"under": "underline", "marker": "box", "box": "box", "strike": "red"}.get(mark, "underline")
    lead, word = "", ""
    if len(lines) >= 2:
        lead, word = lines[0].replace("*", ""), " ".join(lines[1:])
    elif lines:
        m = re.search(r"\*([^*]+)\*", lines[0])
        if m:
            word, lead = m.group(1), (lines[0][:m.start()] + lines[0][m.end():]).replace("*", "").strip()
        else:
            ws = lines[0].split()
            lead, word = (" ".join(ws[:-2]), " ".join(ws[-2:])) if len(ws) > 3 else ("", lines[0])
    if sc.get("kk") and len(lines) >= 3:                       # ba ý trở lên: chữ chạy đủ từng dòng, không bỏ bớt lời
        t = [float(x) for x in sc.get("at") or []]
        ds = []
        for i, ln in enumerate(lines):
            m = re.search(r"\*([^*]+)\*", ln)
            ds.append({"text": ln.replace("*", ""), "at": t[i] if i < len(t) else (t[-1] if t else .15) + .5 * (i + 1 - len(t)), **({"hl": m[1]} if m else {})})
        return dict(sc, _as="words", lines=ds, size="big")
    m = re.search(r"\*([^*]+)\*", word)
    if m and sc.get("kk"):                                     # phần lời ngoài dấu * đi cùng chữ dẫn / dòng phụ, không bị rơi mất
        lead = f"{lead} {word[:m.start()].strip()}".strip()
        sc = dict(sc, sub=sc.get("sub") or word[m.end():].replace("*", "").strip() or None)
    word = (m.group(1) if m else word).replace("*", "")
    ats = [float(x) for x in sc.get("at") or []]
    return dict(sc, lead=lead, word=word, style=style, sub=sc.get("sub"), at=ats[:2] if ats else None)


def _from_kinetic(sc):
    lines = []
    for i, ln in enumerate(sc.get("lines") or []):
        ln = {"text": ln} if isinstance(ln, str) else dict(ln)
        lines.append(ln)
    if len(lines) == 2 and len(str(lines[-1]["text"])) <= 14:             # 2 cụm ngắn → tiêu đề hai tầng
        return dict(sc, _as="title", lead=lines[0]["text"], word=lines[1]["text"],
                    at=[lines[0].get("at", .15), lines[1].get("at", .7)], style="underline")
    return dict(sc, lines=lines, size="big")


def _kinetic_hl(sc, V, D=None):
    return t_words(sc, V, D) if sc.get("_as") == "words" else t_title(sc, V, D)


def _kinetic(sc, V, D=None):
    if sc.get("_as") == "title":
        return t_title(sc, V, D)
    return t_words(sc, V, D)


def _from_money(sc):
    return dict(sc, value_to=sc.get("value_to", 0))


def _from_compare(sc):
    a, b = dict(sc.get("a") or {}), dict(sc.get("b") or {})
    return dict(sc, a=a, b=b, verdict=sc.get("verdict") or "")


def _from_checklist(sc):
    return sc


def build_pack():
    from . import packs as PK
    T2 = {"headline": _pack(_kinetic_hl, _from_headline), "kinetic": _pack(_kinetic, _from_kinetic),
          "money": _pack(t_number, _from_money), "chart": _pack(t_chart, lambda s: s),
          "compare": _pack(t_compare, _from_compare), "checklist": _pack(t_steps, _from_checklist)}
    for k, fn in T.items():
        T2[k] = _pack(fn, lambda s: s)
    return PK._adapters(T2)
