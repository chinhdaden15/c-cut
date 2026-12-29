"""Thẻ thông tin cạnh người nói thu nhỏ (layout "pip") — theo mẫu talking head Remotion người dùng duyệt (12/2026),
màu tối giản: thẻ than đặc, chữ trắng ngà, MỘT màu nhấn đỏ; vào mờ → nét (expo), không nảy, không vệt sáng lướt.

plan.mg2 cảnh {"kind": "pip_cards", "start", "end", nền trong suốt (chồng lên khung pip):
  "pip":     "square" | "circle" — khung pip đang chạy cùng lúc (khối tên đặt cạnh ô người nói)
  "side":    {"kick": "PALM RIVER", "name": "Chủ nhân căn hộ", "role": "sở hữu lâu dài"}  (tuỳ chọn)
  "heading": "Sở hữu"  — dòng nhỏ trên hàng thẻ (tuỳ chọn)
  "cards":   [{"icon": "eye", "title": "Góc view rất đẹp", "sub": "…", "at": giây từ đầu cảnh, "hot": true}, …]  — tối đa 3,
             hiện LẦN LƯỢT đúng lúc nói; thẻ "hot" = ô icon đỏ + gạch đỏ dưới tiêu đề (mỗi cảnh ≤ 1 thẻ hot)
  "cols":    1 (mặc định: thẻ ngang cả hàng) | 2 (lưới 2 cột, thẻ ngắn)}
Cảnh nên KẾT THÚC trước khung pip ~16 frame (lúc khung bung lại toàn màn hình thẻ đã tắt, không đè người nói).
Vùng dùng (khung 1080×1920): khối tên cạnh ô pip (y 330–640), thẻ y 700–1290 — phụ đề chạy dải dưới, không đè thẻ.
"""
from __future__ import annotations

from . import minimal as MZ
from .kho_kieu import dan as kho_dan

ICONS = {
    "eye": '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "infinity": '<path d="M7 8.5c-2 0-3.5 1.6-3.5 3.5S5 15.5 7 15.5c3.5 0 6.5-7 10-7 2 0 3.5 1.6 3.5 3.5S19 15.5 17 15.5c-3.5 0-6.5-7-10-7z"/>',
    "river": '<path d="M2 8c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2"/><path d="M2 13c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2"/><path d="M2 18c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2"/>',
    "stadium": '<ellipse cx="12" cy="9" rx="9" ry="3.5"/><path d="M3 9v6c0 1.9 4 3.5 9 3.5s9-1.6 9-3.5V9"/><path d="M12 12.5v6"/>',
    "home": '<path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/>',
    "key": '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3M15 8l2 2"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.8 2.8L16.5 9.5"/>',
    "pin": '<path d="M12 22s7-6.2 7-12a7 7 0 0 0-14 0c0 5.8 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/>',
    "chart": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "star": '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
    "tree": '<path d="M12 22v-6"/><path d="M12 3l6 8h-3l4 5H5l4-5H6z"/>',
    "road": '<path d="M5 22L9 2M19 22L15 2M12 4v3M12 10v3M12 16v3"/>',
    "money": '<rect x="2.5" y="6" width="19" height="12" rx="2"/><circle cx="12" cy="12" r="2.6"/>',
    "people": '<circle cx="9" cy="8" r="3.2"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><circle cx="17" cy="9" r="2.4"/><path d="M16 14.2c2.8.3 5 2.7 5 5.8"/>',
    "shield": '<path d="M12 3l8 3v6c0 4.6-3.4 8.3-8 9-4.6-.7-8-4.4-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
}
CSS = """
.pc{position:absolute;font-family:'Be Vietnam Pro',sans-serif;color:#F2F1EC}
.pc .card{position:absolute;display:flex;align-items:center;gap:calc(26px*var(--s));padding:0 calc(34px*var(--s));
  border-radius:calc(26px*var(--s));background:rgba(18,19,24,.94);border:calc(1.5px*var(--s)) solid rgba(255,255,255,.07);
  box-shadow:0 calc(26px*var(--s)) calc(60px*var(--s)) rgba(0,0,0,.5);box-sizing:border-box;overflow:hidden}
.pc .card .edge{position:absolute;left:0;top:0;bottom:0;width:calc(6px*var(--s));background:var(--acc);transform-origin:50% 0}
.pc .tile{flex:none;display:flex;align-items:center;justify-content:center;border-radius:calc(20px*var(--s));
  background:rgba(255,255,255,.05);border:calc(1.5px*var(--s)) solid rgba(255,255,255,.10);box-sizing:border-box}
.pc .tile svg{fill:none;stroke:#F2F1EC;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
.pc .card.hot .tile{background:var(--acc);border-color:var(--acc)}
.pc .tt{font-weight:800;letter-spacing:-.025em;white-space:nowrap;line-height:1.15;display:inline-block;padding-top:.16em;margin-top:-.16em}
.pc .tt .w{display:inline-block;margin-right:.26em}
.pc .card.hot .tt .w{background-image:linear-gradient(180deg,#FFFFFF .48em,var(--acc2) 1.59em);-webkit-background-clip:text;background-clip:text;color:transparent;padding:.36em 0 .3em;margin-top:-.36em;margin-bottom:-.22em}
.pc .sb{font-weight:500;white-space:nowrap;color:rgba(242,241,236,.62);margin-top:calc(4px*var(--s))}
.pc .bar{position:relative;height:calc(6px*var(--s));border-radius:9px;background:rgba(255,255,255,.08);margin-top:calc(12px*var(--s));overflow:hidden}
.pc .bar i{position:absolute;left:0;top:0;bottom:0;border-radius:9px;background:linear-gradient(90deg,var(--acc2),var(--acc));transform-origin:0 50%}
.pc .kick{font-weight:700;letter-spacing:.22em;color:var(--acc2);white-space:nowrap;
  display:flex;align-items:center;gap:calc(12px*var(--s));text-transform:uppercase}
.pc .kick i{display:block;width:calc(30px*var(--s));height:calc(2px*var(--s));background:var(--acc2)}
.pc .ld{font-family:'Playfair Display',Georgia,serif;font-style:italic;font-weight:600;color:rgba(242,241,236,.86);white-space:nowrap;letter-spacing:-.02em}
.pc .nm{font-family:Anton,'Be Vietnam Pro',sans-serif;font-weight:400;text-transform:uppercase;letter-spacing:.005em;white-space:nowrap;line-height:1.02;display:inline-block;padding-top:.2em;margin-top:-.2em;padding-bottom:.08em}
.pc .nm .w{display:inline-block;margin-right:.22em}
.pc .nm .w.a{padding:.36em 0 .32em;margin-top:-.36em;margin-bottom:-.32em;background-image:linear-gradient(180deg,#FFFFFF .12em,var(--acc2) .93em,var(--acc) 1.6em);-webkit-background-clip:text;background-clip:text;color:transparent;
  filter:drop-shadow(0 0 calc(14px*var(--s)) color-mix(in srgb,var(--acc) 55%,transparent))}
.pc .ul{display:none}
.pc.hd{font-weight:600;letter-spacing:.2em;text-transform:uppercase;white-space:nowrap;
  color:rgba(242,241,236,.55);display:flex;align-items:center;gap:calc(14px*var(--s))}
.pc.hd b{font-weight:800;color:var(--acc2)}
.pc .rule{position:absolute;width:calc(2px*var(--s));background:linear-gradient(180deg,rgba(255,255,255,.0),rgba(255,255,255,.18),rgba(255,255,255,0))}
"""


def _px(v: float) -> str:
    return f"calc({v:.1f}px*var(--s))"


def _words(t: str, acc_last: bool = False) -> str:
    ws = str(t).split()
    return "".join(f'<span class="w{" a" if acc_last and i == len(ws) - 1 else ""}">{MZ.E(w)}</span>' for i, w in enumerate(ws))


# vùng theo kiểu ô người nói (khung 1080 ngang): khối tên, dòng tiêu đề nhỏ, đỉnh thẻ, cao thẻ
GEOM = {"portrait": dict(side=(120, 300, 440), top=800, ch=168),
        "square": dict(side=(120, 352, 440), top=712, ch=150),
        "landscape": dict(side=(120, 740, 840), top=900, ch=160)}


def layer(sc: dict, V: bool, tone: str = "") -> tuple[str, str]:
    """thẻ cạnh / dưới ô người nói — kiểu minimalism (người dùng 2026-12-10): MỘT màu nhấn (sc.accent), chữ tên ExtraBold khít +
    chữ dẫn serif nghiêng, tiêu đề thẻ hiện TỪNG TỪ mờ → nét, thanh mức dâng dần, thẻ đang nói sáng / thẻ cũ lùi tối,
    khung trôi nhẹ liên tục (không lúc nào đứng im)."""
    pip = sc.get("pip", "portrait")
    pip = "portrait" if pip == "circle" else pip if pip in GEOM else "portrait"
    G = GEOM[pip]
    side = sc.get("side") or {}
    if sc.get("can") and V and pip == "portrait" and not side and sc.get("heading"):      # cột bên phải ô đang trống → tiêu đề thẻ lên đó, không chèn vào khe hẹp dưới ô
        side, sc = {"name": sc["heading"]}, dict(sc, heading="")
    cards = (sc.get("cards") or [])[:3]
    ngang = not V
    if ngang:                                                      # khung 16:9: khối tên + thẻ nằm trọn trong vùng cạnh ô người nói
        from .layouts import vung
        hx0, hy0, hx1, hy1 = vung(pip, sc.get("corner"), True)
        hw = min(hx1 - hx0, 1000)
        nc = max(1, len(cards))
        ch_ = 146 if nc >= 3 else 160
        cao = (186 if side else 0) + (58 if sc.get("heading") else 0) + nc * ch_ + (nc - 1) * 18
        y0_ = hy0 + max(0, (hy1 - hy0 - cao) / 2)                  # cả khối canh giữa theo chiều cao ô người nói
        G = dict(side=(hx0, y0_, hw), top=y0_ + (186 if side else 0) + (58 if sc.get("heading") else 0), ch=ch_)
    acc = sc.get("accent") or "#3D7BFF"
    acc2 = sc.get("accent2") or f"color-mix(in srgb,{acc} 50%,#FFFFFF)"      # tông nhạt cùng màu nhấn của phim
    html = ""
    sx0, sy0, sw = G["side"]
    if not ngang and not side and pip == "landscape":               # không có khối tên: thẻ dâng lên sát ô, không hở một khoảng trống
        G = dict(G, top=800 if sc.get("heading") else 760)
    if not ngang and pip == "portrait" and sc.get("corner") == "tl":            # ô dọc góc trái → khối tên sang phải
        sx0, sy0, sw = (600, 290, 360) if sc.get("can") else (560, sy0, sw)        # ô to (bố cục 2026-12-29): khối tên trong cột còn lại
    if side:
        kick, lead, name = str(side.get("kick", "")), str(side.get("lead", side.get("role", ""))), str(side.get("name", ""))
        if pip == "landscape" and not ngang:                       # một hàng dưới khung ngang: chữ dẫn nghiêng + tên
            ls = MZ._fit(lead, 50, 380, weight=600, ls=-0.02) if lead else 0
            ns = MZ._fit(name.upper(), 96, sw - (ls * len(lead) * 0.5 if lead else 0) - 30, weight=800, ls=-0.04)
            html += (f'<div class="pc side" style="left:{_px(sx0)};top:{_px(sy0)};width:{_px(sw)};display:flex;align-items:baseline;gap:{_px(18)}">'
                     + (f'<div class="ld sl" style="font-size:{_px(ls)}">{MZ.E(lead)}</div>' if lead else "")
                     + f'<div class="nm" style="font-size:{_px(ns)}">{_words(name, True)}</div></div>')
        elif ngang:                                                # 16:9: nhãn nhỏ trên, chữ dẫn + tên chung MỘT hàng (đủ chỗ cho 3 thẻ bên dưới)
            ls = MZ._fit(lead, 54, sw * 0.42, weight=600, ls=-0.02) if lead else 0
            ns = MZ._fit(name.upper(), 96, sw - (ls * len(lead) * 0.52 + 22 if lead else 0), weight=900, ls=-0.02)
            html += (f'<div class="pc side" style="left:{_px(sx0)};top:{_px(sy0)};width:{_px(sw)}">'
                     + (f'<div class="kick sl" style="font-size:{_px(MZ._fit(kick, 26, sw - 50, weight=700, ls=0.22))}"><i></i>{MZ.E(kick)}</div>' if kick else "")
                     + f'<div style="display:flex;align-items:baseline;gap:{_px(22)};margin-top:{_px(8)}">'
                     + (f'<div class="ld sl" style="font-size:{_px(ls)};white-space:nowrap">{MZ.E(lead)}</div>' if lead else "")
                     + (f'<div class="nm" style="font-size:{_px(ns)};white-space:nowrap">{_words(name, True)}</div>' if name else "")
                     + '</div></div>')
        else:
            dg = MZ._ngat(name, 9).split("\n") if sc.get("can") else [name]
            if sc.get("can"):                                      # khối tên canh giữa theo chiều cao ô
                cao_ = len(dg) * min(MZ._fit(x.upper(), 150, sw, weight=400, ls=.012) for x in dg) * (1.36 if len(dg) > 1 else 1.1) + (90 if lead else 0) + (40 if kick else 0)
                sy0 = max(130, 420 - cao_ / 2)
            ns = min(MZ._fit(x.upper(), 150, sw, weight=400, ls=.012) for x in dg) if sc.get("can") else MZ._fit(name.upper(), 104, sw, weight=900, ls=-0.06)      # can: phông thật Anton hẹp → chữ lấp đủ cột
            html += (f'<div class="pc side" style="left:{_px(sx0)};top:{_px(sy0)};width:{_px(sw)}">'
                     + (f'<div class="kick sl" style="font-size:{_px(MZ._fit(kick, 26, sw - 50, weight=700, ls=0.22))}"><i></i>{MZ.E(kick)}</div>' if kick else "")
                     + (f'<div class="ld sl" style="font-size:{_px(MZ._fit(lead, 44, sw, weight=600, ls=-0.02))};margin-top:{_px(22)}">{MZ.E(lead)}</div>' if lead else "")
                     + (f'<div class="nm" style="font-size:{_px(ns)};margin-top:{_px(2)};{"line-height:1.36" if len(dg) > 1 else ""}">{"<br>".join(_words(x, i == len(dg) - 1) for i, x in enumerate(dg))}</div>' if name else "")
                     + '<div class="ul"></div></div>')
    top = G["top"]
    if sc.get("heading"):
        hd = str(sc["heading"])
        n = len(cards)
        html += (f'<div class="pc hd" style="left:{_px(hx0 if ngang else 120)};top:{_px(top - (58 if ngang or pip != "portrait" else 40))};font-size:{_px(MZ._fit(hd, 26, 700, weight=600, ls=0.2))}">'
                 f'<b>0{n}</b>{MZ.E(hd)}</div>')
    gap, ch, cw = 18, (G["ch"] if len(cards) < 3 else min(G["ch"], 146)), (hw if ngang else 840)     # 3 thẻ: thấp lại, chừa dải phụ đề
    for i, c in enumerate(cards):
        dx, cwi = kho_dan(sc, i, cw)                               # bộ kiểu của video: bậc thang / so le / rộng dần… (thagent/kho_kieu.py)
        x, y = (hx0 if ngang else 120) + dx, top + i * (ch + gap)
        tile = ch - 50
        inner = cwi - 68 - tile - 26
        title, sub = str(c.get("title", "")), str(c.get("sub", ""))
        ts = MZ._fit(title, 56, inner, weight=800, ls=-0.025)
        icon = ICONS.get(c.get("icon") or "", ICONS["check"])
        svg = f'<svg viewBox="0 0 24 24" style="width:{_px(tile * 0.5)};height:{_px(tile * 0.5)}">{icon}</svg>'
        bar = c.get("bar")
        body = (f'<div style="width:{_px(inner)}"><div class="tt" style="font-size:{_px(ts)}">{_words(title)}</div>'
                + (f'<div class="sb" style="font-size:{_px(MZ._fit(sub, 31, inner, weight=500, ls=0))}">{MZ.E(sub)}</div>' if sub else "")
                + (f'<div class="bar"><i style="width:{max(4.0, min(100.0, float(bar) * 100)):.1f}%"></i></div>' if bar is not None else "")
                + "</div>")
        html += (f'<div class="pc"><div class="card c{i}{" hot" if c.get("hot") else ""}" style="left:{_px(x)};top:{_px(y)};'
                 f'width:{_px(cwi)};height:{_px(ch)}"><div class="edge"></div><div class="tile" style="width:{_px(tile)};height:{_px(tile)}">{svg}</div>{body}</div></div>')
    if not ngang and pip == "portrait" and sc.get("corner") != "tl":            # thước mảnh dọc giữa khối tên và ô người nói (trang trí mép nhỏ)
        html += f'<div class="pc rule" style="left:{_px(565)};top:{_px(270)};height:{_px(460)}"></div>'
    html = f'<div class="pw" style="position:absolute;inset:0;--acc:{acc};--acc2:{acc2}">{html}</div>'
    D = float(sc.get("_D") or 6)
    js = ("const PW=s=>document.querySelectorAll(sel+' '+s);"
          "q('.side')&&tl.from(PW('.side .sl'),{x:-34,opacity:0,filter:'blur(8px)',duration:.5,ease:'expo.out',stagger:.08},.5);"
          "q('.side')&&tl.from(PW('.side .nm .w'),{y:34,opacity:0,filter:'blur(10px)',duration:.5,ease:'expo.out',stagger:.09},.62);"
          "q('.ul')&&tl.from(q('.ul'),{scaleX:0,duration:.6,ease:'expo.inOut'},.95);"
          "q('.rule')&&tl.from(q('.rule'),{scaleY:0,transformOrigin:'50% 0',duration:.9,ease:'expo.out'},.5);"
          "")
    js = js.replace("DD_", f"{D:.2f}")
    if sc.get("heading"):
        js += "tl.from(q('.hd'),{x:-20,opacity:0,duration:.45,ease:'expo.out'},.75);"
    ts_ = []
    for i, c in enumerate(cards):
        t = max(0.75, min(float(c.get("at", 0.8 + i * 0.6)), D - 1.0))
        ts_.append(t)
        js += (f"tl.from(q('.c{i}'),{{y:60,opacity:0,filter:'blur(10px)',duration:.55,ease:'expo.out'}},{t:.2f});"
               f"tl.from(q('.c{i} .tile'),{{scale:.5,rotation:-8,opacity:0,duration:.5,ease:'expo.out'}},{t + 0.08:.2f});"
               f"tl.from(q('.c{i} .edge'),{{scaleY:0,duration:.45,ease:'expo.out'}},{t + 0.15:.2f});"
               f"tl.from(PW('.c{i} .tt .w'),{{y:22,opacity:0,filter:'blur(8px)',duration:.42,ease:'expo.out',stagger:.09}},{t + 0.12:.2f});"
               f"q('.c{i} .sb')&&tl.from(q('.c{i} .sb'),{{opacity:0,x:-14,duration:.4,ease:'expo.out'}},{t + 0.4:.2f});")
        if c.get("bar") is not None:
            bt = max(t + 0.5, min(float(c.get("bar_at", t + 0.9)), D - 0.5))
            js += f"tl.from(q('.c{i} .bar i'),{{scaleX:0,duration:1.1,ease:'power3.inOut'}},{bt:.2f});"
        if i:                                                     # thẻ trước lùi tối khi thẻ mới vào (mắt theo thẻ đang nói)
            js += (f"tl.to(q('.c{i - 1}'),{{opacity:.5,scale:.985,duration:.45,ease:'power2.out'}},{t:.2f});"
                   f"tl.to(q('.c{i - 1} .edge'),{{opacity:0,duration:.3}},{t:.2f});")
    js += f"tl.fromTo(q('.pw'),{{y:0}},{{y:-14,duration:{max(1.0, D - 0.6):.2f},ease:'none',immediateRender:false}},0.6);"   # cả khối trôi nhẹ suốt cảnh (không tween chồng lên từng thẻ)
    return html, js
