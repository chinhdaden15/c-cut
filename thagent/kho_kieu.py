"""Kho kiểu dùng chung cho mọi skill + luật tự đổi kiểu (người dùng yêu cầu 2026-12-29).

"Khách ghét lặp lại nhàm chán": một bộ kiểu dùng cho tối đa 3 video liền nhau rồi BẮT BUỘC sang bộ khác; người dùng gõ "style cũ" thì giữ bộ của video trước.
Kho có 11 nhóm (dem() đếm): màu, nền, chữ động, cách xếp chữ, thẻ, cách dàn thẻ, cách thẻ vào, sơ đồ, danh sách, cảnh vào, khung người nói. Một BỘ = mỗi nhóm một món.

GIỮ NGUYÊN, không nằm trong kho: phông Anton gradient + Playfair nghiêng, phụ đề, ô người nói chữ nhật + motion graphic bên cạnh, luôn thấy mặt,
không zoom, chuyển cảnh im lặng. Dự án đã có bộ (kieu.json) hay đã xuất bằng bản cũ thì không đổi khi dựng lại.

Gắn vào cảnh: scene["kk"] = bộ → mg2.layer() gọi ap() sau khi dựng xong html / css / js (Talking Head, Text to Video, Voice to Motion cùng đi qua đó).
"""
from __future__ import annotations

import base64
import json
import os
import random
import re
import time
from functools import lru_cache
from pathlib import Path

from . import kho_nen as N

MAU, NEN = N.MAU, N.NEN
LIEN = 3                                   # số video liền nhau nhiều nhất được chung một bộ

# ---------------------------------------------------------------- chữ động: trạng thái ĐẦU của từng mẩu chữ (i, n = thứ tự, tổng)
_CLIP = "'inset(-30% -12% -30% -12%)'"
DONG = {   # tên: (js trạng thái đầu, js trạng thái cuối thêm, ease, giây)
    "mo_net": ("opacity:0,filter:'blur(14px)',y:16", "filter:'blur(0px)'", "power3.out", .42),
    "hien_dan": ("opacity:0", "", "power1.inOut", .5),
    "troi_len": ("opacity:0,yPercent:70", "", "expo.out", .55),
    "roi_xuong": ("opacity:0,yPercent:-70", "", "expo.out", .55),
    "truot_trai": ("opacity:0,x:-70,filter:'blur(8px)'", "filter:'blur(0px)'", "expo.out", .55),
    "truot_phai": ("opacity:0,x:70,filter:'blur(8px)'", "filter:'blur(0px)'", "expo.out", .55),
    "mat_na_len": ("yPercent:95,clipPath:'inset(-30% -12% 125% -12%)'", "clipPath:" + _CLIP, "expo.out", .6),
    "mat_na_xuong": ("yPercent:-95,clipPath:'inset(125% -12% -30% -12%)'", "clipPath:" + _CLIP, "expo.out", .6),
    "quet_trai": ("clipPath:'inset(-30% 112% -30% -12%)'", "clipPath:" + _CLIP, "power3.inOut", .5),
    "quet_phai": ("clipPath:'inset(-30% -12% -30% 112%)'", "clipPath:" + _CLIP, "power3.inOut", .5),
    "mo_giua": ("clipPath:'inset(-30% 50% -30% 50%)'", "clipPath:" + _CLIP, "power3.inOut", .5),
    "mo_ngang": ("clipPath:'inset(50% -12% 50% -12%)'", "clipPath:" + _CLIP, "power3.inOut", .5),
    "lat_len": ("opacity:0,rotationX:-90,transformPerspective:700,transformOrigin:'50% 100%'", "", "power3.out", .55),
    "lat_ngang": ("opacity:0,rotationY:85,transformPerspective:700,transformOrigin:'0% 50%'", "", "power3.out", .55),
    "nghieng_len": ("opacity:0,rotation:10,yPercent:60,transformOrigin:'0% 100%'", "", "expo.out", .6),
    "xien": ("opacity:0,skewX:-24,x:-46", "", "expo.out", .5),
    "nhoe_ngang": ("opacity:0,x:-90,filter:'blur(20px)'", "filter:'blur(0px)'", "expo.out", .6),
    "xen_ke": ("opacity:0,yPercent:(i)=>i%2?70:-70", "", "expo.out", .6),
    "tu_giua_bung": ("opacity:0,x:(i,t,l)=>(l.length-1-2*i)*14", "", "expo.out", .65),
    "tu_ngoai_vao": ("opacity:0,x:(i,t,l)=>(2*i-l.length+1)*14", "", "expo.out", .65),
    "go_may": ("opacity:0", "", "none", .02),
    "dung_len": ("opacity:0,scaleY:0,transformOrigin:'50% 100%'", "", "expo.out", .5),
}
THU_TU = {"xuoi": "i", "nguoc": "n-1-i", "giua": "Math.abs(i-(n-1)/2)", "ngau": "((i*7+3)%n)"}
CHU = {}                                    # tên → (kiểu, tách theo, thứ tự)
for _k in DONG:
    CHU[f"{_k}.chu.xuoi"] = (_k, "chu", "xuoi")
    CHU[f"{_k}.tu.xuoi"] = (_k, "tu", "xuoi")
    if _k not in ("tu_giua_bung", "tu_ngoai_vao", "go_may"):
        CHU[f"{_k}.chu.giua"] = (_k, "chu", "giua")
        CHU[f"{_k}.chu.ngau"] = (_k, "chu", "ngau")
for _k in ("mat_na_len", "quet_trai", "mo_giua", "troi_len", "nhoe_ngang", "hien_dan", "mo_ngang", "quet_phai"):
    CHU[f"{_k}.dong"] = (_k, "dong", "xuoi")


def js_chu(ten: str) -> str:
    """WI / SLAM mới (cùng cách gọi như minimal._js): chữ hiện xong trước LIM, không phóng to thu nhỏ."""
    k, tach, tt = CHU[ten]
    a, b, ease, d = DONG[k]
    each = {"chu": .028, "tu": .09, "dong": 0}[tach]
    if k == "go_may":
        each = .045 if tach == "chu" else .16
    return ("const TACH=els=>{const o=[];els.forEach(e=>{if(" + ("false" if tach != "chu" else "e.matches('.cv,.nv')||e.children.length||!e.textContent.trim()||e.namespaceURI.endsWith('svg')") + "||" +
            ("true" if tach != "chu" else "false") + "){o.push(e);return}"
            "if(!e.dataset.tc){e.dataset.tc=1;const T=[...e.textContent.normalize('NFC')];e.textContent='';T.forEach(c=>{const s=document.createElement('span');"
            "s.className='kch';s.textContent=c===' '?'\\u00a0':c;e.appendChild(s)});e.classList.add('ktc');"
            # nền gradient của chữ cái bên cạnh bị bước kiểm trình duyệt coi là tấm che → chỉ miễn cho chữ gradient, chữ thường vẫn kiểm
            "[...e.children].forEach(s=>{if(getComputedStyle(s).backgroundImage!=='none')s.setAttribute('data-layout-allow-occlusion','')})}o.push(...e.children)});return o};"
            f"const CD=(els,t,st)=>{{if(!els)return;els=els.tagName?[els]:[...els];if(!els.length)return;const g=TACH(els),n=g.length,od=(i)=>{THU_TU[tt]};"
            f"let mx=0;for(let i=0;i<n;i++)mx=Math.max(mx,od(i));let e=st===0?0:{each};if(mx>0)e=Math.min(e,.75/mx,Math.max(.01,(LIM-.05-{d})/mx));"
            f"const D_={d}+e*mx;t=AT(t,D_);"
            f"tl.fromTo(g,{{{a}}},{{opacity:1,x:0,y:0,xPercent:0,yPercent:0,rotation:0,rotationX:0,rotationY:0,skewX:0,scaleY:1{(',' + b) if b else ''},duration:{d},ease:'{ease}',"
            "stagger:(i)=>od(i)*e},t);tl.set(g,{filter:'none',clipPath:'none'},t+D_+.02)};"
            "const WI=(els,t,st)=>CD(els,t,st);const SLAM=(els,t)=>CD(els,t);")


# ---------------------------------------------------------------- cách xếp chữ tiêu đề (khối .ttl / .side của minimal, thpanel)
XEP = {}
_CANH = {"trai": "flex-start", "giua": "center", "phai": "flex-end", "so_le": "stretch"}
_TRI = {"tron": "",
        "goc": ".mz .ttl{padding:.6em 1em 1em;background:linear-gradient(var(--acc),var(--acc)) 0 0/1.4em .1em,linear-gradient(var(--acc),var(--acc)) 0 0/.1em 1.4em,"
               "linear-gradient(var(--acc),var(--acc)) 100% 100%/1.4em .1em,linear-gradient(var(--acc),var(--acc)) 100% 100%/.1em 1.4em;background-repeat:no-repeat;font-size:calc(34px*var(--s))}",
        "khung": ".mz .ttl{padding:.6em .9em .8em;border:calc(2px*var(--s)) solid var(--line);font-size:calc(34px*var(--s))}",
        "khoi": ".mz .ttl{padding:.6em 1em .8em;background:color-mix(in srgb,var(--acc) 12%,transparent);border-radius:calc(22px*var(--s));font-size:calc(34px*var(--s))}",
        "canh_day": ".mz .ttl{padding-left:1em;border-left:calc(9px*var(--s)) solid var(--acc);font-size:calc(34px*var(--s))}"}
for _c in _CANH:
    for _v in ("tren", "lech"):
        for _t in _TRI:
            XEP[f"{_c}.{_v}.{_t}"] = (_c, _v, _t)


def css_xep(ten: str) -> str:
    c, v, t = XEP.get(ten) or ("trai", "tren", "tron")
    s = f".mz .ttl{{align-items:{_CANH[c]}!important}}.mz .l2{{padding-right:.04em}}" + _TRI[t]
    if c == "so_le":
        s += ".mz .l1{text-align:left!important}.mz .l3{text-align:right!important}.mz .l2{text-align:right}"
    else:
        s += f".mz .l1,.mz .l2,.mz .l3{{text-align:{ {'trai': 'left', 'giua': 'center', 'phai': 'right'}[c]}!important}}"
    if v == "lech":                          # chữ dẫn canh NGƯỢC phía chữ chính (luôn đứng TRƯỚC: đặt xuống dưới là đảo thứ tự đọc, sai nghĩa câu)
        s += f".mz .l1{{text-align:{ {'trai': 'right', 'giua': 'left', 'phai': 'left', 'so_le': 'center'}[c]}!important}}"
    return s


# ---------------------------------------------------------------- thẻ: mặt thẻ × ô biểu tượng
_MAT = {
    "dac": "", "vien": "background:rgba(255,255,255,.015);border:calc(2px*var(--s)) solid rgba(255,255,255,.34);box-shadow:none",
    "vien_nhan": "background:rgba(10,11,14,.6);border:calc(2px*var(--s)) solid color-mix(in srgb,var(--acc) 75%,transparent);box-shadow:none",
    "ke_duoi": "background:none;border:0;border-bottom:calc(2px*var(--s)) solid rgba(255,255,255,.28);border-radius:0;box-shadow:none;padding-left:0",
    "ke_tren_duoi": "background:none;border:0;border-top:calc(2px*var(--s)) solid rgba(255,255,255,.2);border-bottom:calc(2px*var(--s)) solid rgba(255,255,255,.2);border-radius:0;box-shadow:none",
    "nhan_nhat": "background:color-mix(in srgb,var(--acc) 17%,#0d0e11);border:0;box-shadow:none",
    "giay": "background:#F4F1EA;border:0;color:#15161A;box-shadow:none",
    "vat_goc": "background:rgba(28,30,36,.96);border:0;border-radius:0;clip-path:polygon(0 0,calc(100% - 38px*var(--s)) 0,100% calc(38px*var(--s)),100% 100%,calc(38px*var(--s)) 100%,0 calc(100% - 38px*var(--s)))",
    "vien_thuoc": "border-radius:999px;padding-right:calc(48px*var(--s))",
    "vuong": "border-radius:0;background:rgba(22,24,29,.96)",
    "hai_lop": "background:#191B21;border-radius:calc(14px*var(--s));overflow:visible;box-shadow:calc(7px*var(--s)) calc(7px*var(--s)) 0 color-mix(in srgb,var(--acc) 50%,#0b0c0f)",
    "goc_ngoac": "border:0;border-radius:0;box-shadow:none;background:linear-gradient(var(--acc),var(--acc)) 0 0/calc(34px*var(--s)) calc(3px*var(--s)),linear-gradient(var(--acc),var(--acc)) 0 0/calc(3px*var(--s)) calc(34px*var(--s)),"
                 "linear-gradient(var(--acc),var(--acc)) 100% 100%/calc(34px*var(--s)) calc(3px*var(--s)),linear-gradient(var(--acc),var(--acc)) 100% 100%/calc(3px*var(--s)) calc(34px*var(--s)),rgba(255,255,255,.035);background-repeat:no-repeat",
    "net_dut": "background:rgba(255,255,255,.02);border:calc(2.5px*var(--s)) dashed rgba(255,255,255,.36);box-shadow:none",
    "la_cay": "border-radius:calc(56px*var(--s)) 0 calc(56px*var(--s)) 0",
    "mo_kinh": "background:rgba(255,255,255,.13);border:calc(1.5px*var(--s)) solid rgba(255,255,255,.26)",
    "dai_mo": "background:linear-gradient(90deg,color-mix(in srgb,var(--acc) 30%,transparent),transparent 85%);border:0;border-radius:0;box-shadow:none",
}
_O = {"o_vuong": "", "tron": "border-radius:50%", "vien_tron": "border-radius:50%;background:none!important;border:calc(3px*var(--s)) solid var(--acc)!important",
      "so": "background:none!important;border:0!important", "tran": "background:none!important;border:0!important", "khoi_nhan": "background:var(--acc)!important;border:0!important;border-radius:calc(10px*var(--s))"}
THE = {f"{m}.{o}": (m, o) for m in _MAT for o in _O}


def css_the(ten: str) -> str:
    m, o = THE[ten]
    s = f".pc .card{{{_MAT[m]}}}.pc .tile{{{_O[o]}}}"
    if o == "so":                             # số thứ tự lớn thay biểu tượng
        s += (".pc .tile svg{display:none}.pw{counter-reset:kst}.pc .card{counter-increment:kst}.pc .tile::before{content:counter(kst);font-family:Anton,sans-serif;"
              "font-size:calc(74px*var(--s));line-height:1;color:var(--acc)}")
    if o in ("tran", "vien_tron"):
        s += ".pc .tile svg{stroke:var(--acc)}.pc .card.hot .tile svg{stroke:var(--acc)}" + (".pc .tile svg{transform:scale(1.45)}" if o == "tran" else "")
    if o == "khoi_nhan":
        s += ".pc .tile svg{stroke:#0d0e11;stroke-width:2.1}"
    if m == "giay":
        s += (".pc .card .tt,.pc .card .tt .w,.pc .card .tt .kch{color:#15161A;text-shadow:none}.pc .card .sb{color:rgba(21,22,26,.7)}.pc .card.hot .tt .w{background-image:none;color:var(--accs)}.pc .card .bar{background:rgba(0,0,0,.12)}"
              + (".pc .tile svg{stroke:#15161A}.pc .tile{background:rgba(0,0,0,.05);border-color:rgba(0,0,0,.12)}" if o in ("o_vuong", "tron") else "")
              + (".pc .tile svg,.pc .card.hot .tile svg{stroke:var(--accs)}.pc .tile::before{color:var(--accs)!important}" if o in ("so", "tran", "vien_tron") else ""))
    if m not in ("dac", "vien_thuoc"):
        s += ".pc .card .edge{display:none}"
    # thẻ / viên trong cảnh so sánh (minimal .card, .pill) đi theo cùng dáng
    goc = {"vuong": "0", "vat_goc": "0", "goc_ngoac": "0", "ke_duoi": "0", "ke_tren_duoi": "0", "dai_mo": "0", "la_cay": "calc(64px*var(--s)) 0 calc(64px*var(--s)) 0", "vien_thuoc": "calc(70px*var(--s))"}.get(m)
    if goc:
        s += f".mz .card{{border-radius:{goc}}}" + ("" if m == "vien_thuoc" else ".mz .pill{border-radius:calc(4px*var(--s))}")
    if m in ("vien", "vien_nhan", "net_dut"):
        s += ".mz .card{box-shadow:none;border:calc(2px*var(--s)) " + ("dashed" if m == "net_dut" else "solid") + (" var(--acc)" if m == "vien_nhan" else " var(--mute)") + "}"
    if m == "hai_lop":
        s += ".mz .card{box-shadow:calc(16px*var(--s)) calc(16px*var(--s)) 0 color-mix(in srgb,var(--acc) 50%,transparent)}"
    if m == "nhan_nhat":
        s += ".mz .card{background:color-mix(in srgb,var(--acc) 15%,var(--card));border:0}"
    return s


VAO = {"troi": "y:60,opacity:0,filter:'blur(10px)'", "trai": "x:-110,opacity:0,filter:'blur(8px)'", "phai": "x:110,opacity:0,filter:'blur(8px)'", "roi": "y:-60,opacity:0,filter:'blur(8px)'",
       "mo_ngang": "clipPath:'inset(0 100% 0 0)'", "mo_doc": "clipPath:'inset(0 0 100% 0)'", "mo_giua": "clipPath:'inset(0 50% 0 50%)'", "lat": "rotationX:-75,opacity:0,transformPerspective:900,transformOrigin:'50% 0%'",
       "cua": "rotationY:70,opacity:0,transformPerspective:1100,transformOrigin:'0% 50%'", "mo": "opacity:0,filter:'blur(18px)'", "nghieng": "rotation:5,y:70,opacity:0,transformOrigin:'0% 100%'", "so_le": "SOLE"}


# ---------------------------------------------------------------- cách dàn các thẻ: (thụt vào px, bề rộng so với vùng) từng thẻ — thpanel.layer tự co chữ theo bề rộng
DAN = {"doc": [(0, 1)] * 3, "bac_thang": [(0, .84), (64, .84), (128, .84)], "bac_nguoc": [(128, .84), (64, .84), (0, .84)], "so_le": [(0, .82), (150, .82), (0, .82)],
       "rong_dan": [(0, .78), (0, .88), (0, 1)], "gon_dan": [(0, 1), (0, .88), (0, .78)], "sat": [(0, 1)] * 3, "moc": [(66, 1)] * 3}
_DAN_CSS = {"sat": ".pc .c1{margin-top:calc(-4px*var(--s))}.pc .c2{margin-top:calc(-8px*var(--s))}",
            "moc": ".pc .card{overflow:visible!important;clip-path:none}.pc .card::after{content:'';position:absolute;left:calc(-58px*var(--s));top:50%;width:calc(22px*var(--s));height:calc(22px*var(--s));"
                   "margin-top:calc(-11px*var(--s));border-radius:50%;background:var(--acc)}.pc .card .edge{display:none}.pc .c1::before,.pc .c2::before{content:'';position:absolute;left:calc(-49px*var(--s));bottom:calc(50% + 18px*var(--s));"
                   "width:calc(4px*var(--s));height:calc(100% - 18px*var(--s));background:color-mix(in srgb,var(--acc) 45%,transparent)}"}


def dan(sc: dict, i: int, cw: float) -> tuple[float, float]:
    """thẻ thứ i: (thụt vào, bề rộng) px — không có bộ kiểu thì như mẫu."""
    if not sc.get("kk"):
        return 0.0, cw
    dx, k = DAN[sc["kk"]["dan"]][min(i, 2)]
    dx = min(dx, cw * .16)
    return dx, min(cw * k, cw - dx)


NGHIENG = {"doc": (-3, 2), "bac_thang": (0, 0), "bac_nguoc": (2, -2), "so_le": (-5, 4), "rong_dan": (0, 0), "gon_dan": (0, 3), "sat": (-1, -1), "moc": (0, 0)}    # hai thẻ so sánh

# ---------------------------------------------------------------- sơ đồ nút, danh sách bước
SO_DO = {f"{n}.{l}": (n, l) for n in ("vuong", "tron", "rong", "bo") for l in ("cham", "lien", "dut_dai", "tron_nho")}
_NUT = {"vuong": ".mz .nd,.mz .nt{rx:0!important}", "tron": ".mz .nd,.mz .nt{rx:15px!important}", "rong": ".mz .nd,.mz .nt{rx:15px!important;fill-opacity:.12;stroke:var(--acc);stroke-width:5}",
        "bo": ".mz .nd,.mz .nt{rx:7px!important;stroke:color-mix(in srgb,var(--acc) 40%,transparent);stroke-width:14}"}
_DAY = {"cham": "", "lien": ".mz .nl{stroke-dasharray:none!important}", "dut_dai": ".mz .nl{stroke-dasharray:26 14!important}", "tron_nho": ".mz .nl{stroke-dasharray:0.1 13!important;stroke-linecap:round;stroke-width:5!important}"}
_HANG = {"ke": "", "khung": ".mz .sr{border:calc(2px*var(--s)) solid var(--line)!important;padding-left:calc(26px*var(--s))!important;margin-bottom:calc(14px*var(--s))}",
         "nen": ".mz .sr{border:0!important;background:color-mix(in srgb,var(--acc) 11%,transparent);border-radius:calc(18px*var(--s));padding-left:calc(26px*var(--s))!important;margin-bottom:calc(12px*var(--s))}",
         "canh": ".mz .sr{border:0!important;border-left:calc(7px*var(--s)) solid var(--acc)!important;padding-left:calc(28px*var(--s))!important;margin-bottom:calc(20px*var(--s))}",
         "tron": ".mz .sr{border:0!important}", "thut": ".mz .sr{border:0!important}" + "".join(f".mz .sr{i}{{margin-left:calc({i * 44}px*var(--s))}}" for i in range(5))}
_CSO = {"gach": "", "lon": ".mz .si{font-family:Anton,sans-serif!important;font-size:calc(58px*var(--s))!important;letter-spacing:0!important;width:1.15em;min-width:0!important;overflow:hidden;white-space:nowrap;text-overflow:clip}",
        "o": ".mz .si{background:var(--acc);color:#0d0e11!important;-webkit-text-fill-color:#0d0e11;width:2.1em;min-width:0!important;overflow:hidden;white-space:nowrap;text-align:left;text-indent:.35em;border-radius:.3em;padding:.3em 0;align-self:center}",
        "an": ".mz .si{display:none}"}
DANH_SACH = {f"{h}.{c}": (h, c) for h in _HANG for c in _CSO}

# ---------------------------------------------------------------- cảnh vào (thay cú phóng 1.14 → 1 cũ: không phóng to thu nhỏ)
CANH = {"mo_net": "opacity:0,filter:'blur(18px)'", "len": "opacity:0,y:90", "xuong": "opacity:0,y:-90", "trai": "opacity:0,x:-130", "phai": "opacity:0,x:130",
        "quet_trai": "clipPath:'inset(0 100% 0 0)'", "quet_phai": "clipPath:'inset(0 0 0 100%)'", "quet_len": "clipPath:'inset(100% 0 0 0)'", "mo_giua": "clipPath:'inset(0 50% 0 50%)'", "hien": "opacity:0"}

# ---------------------------------------------------------------- khung người nói: hoàn thiện mép × cỡ × thứ tự ô (hình + bên)
VIEN = ("manh", "khong", "nhan", "lech", "vuong", "ngoac", "bo_to")
CO = {"vua": (1.0, 1.0), "gon": (.9, .9), "cao": (.88, 1.04)}
THU_TU_O = {"doc_phai": ("portrait", "tr"), "vuong_trai": ("square", "tl"), "doc_trai": ("portrait", "tl"), "vuong_phai": ("square", "tr")}
KHUNG = {f"{v}.{c}.{o}": (v, c, o) for v in VIEN for c in CO for o in THU_TU_O}

NHOM = {"mau": MAU, "nen": NEN, "chu": CHU, "xep": XEP, "the": THE, "dan": DAN, "vao": VAO, "so_do": SO_DO, "ds": DANH_SACH, "canh": CANH, "khung": KHUNG}
TEN_NHOM = {"mau": "màu", "nen": "nền", "chu": "chữ động", "xep": "cách xếp chữ", "the": "kiểu thẻ", "dan": "cách dàn thẻ", "vao": "cách thẻ vào", "so_do": "sơ đồ", "ds": "danh sách", "canh": "cảnh vào", "khung": "khung người nói"}


# callout trên bản đồ (Motion Maps, clip bản đồ trong Talking Head): khung ảnh, viền, nhãn, ghim, cách vào, dải màu nhãn, mặt thẻ thông tin — số món khớp kit/src/kit/ghim.tsx
GHIM = {"khung": 8, "vien": 4, "nhan": 6, "huy": 5, "vao": 5, "bang": 8, "the": 8}


def dem() -> dict:
    d = dict({k: len(v) for k, v in NHOM.items()}, ghim=sum(GHIM.values()))
    return dict(d, tong=sum(d.values()))


# ================================================================ chọn bộ + sổ lịch sử
SO = lambda: Path(os.environ.get("CCUT_KIEU_HIST") or Path.home() / ".ccut" / "kieu_hist.json")
_CU = re.compile(r"(style|kiểu|phong cách|mẫu)\s*((như|của|giống)\s*)?((video|clip|bài|phim)\s*)?(cũ|trước|vừa rồi|lần trước)|giữ\s*(nguyên\s*)?(style|kiểu|phong cách)", re.I)


def xin_cu(loi: str) -> bool:
    """người dùng gõ xin giữ kiểu cũ ("style cũ", "kiểu như video trước", "giữ nguyên phong cách")."""
    loi = str(loi or "")
    m = _CU.search(loi)
    return bool(m) and not re.search(r"(không|đừng|bỏ|đổi|khác)[^.,;!?\n]{0,18}$", loi[:m.start()], re.I)


def lich_su() -> list[dict]:
    try:
        return json.loads(SO().read_text(encoding="utf-8"))
    except Exception:
        return []


def _ho(b: dict) -> set:
    """đặc điểm nhìn ra ngay của một bộ (so độ giống)."""
    return ({"mau:" + MAU[b["mau"]]["toi"], "mau:" + b["mau"]} | {"net:" + NEN[n]["net"] for n in b["nen"]} | {"chu:" + CHU[b["chu"]][0], "xep:" + XEP.get(b["xep"], ("trai", "tren", "tron"))[0], "tri:" + XEP.get(b["xep"], ("trai", "tren", "tron"))[2]}
            | {"the:" + THE[b["the"]][0], "o:" + THE[b["the"]][1], "ds:" + DANH_SACH[b["ds"]][0], "canh:" + b["canh"], "vien:" + KHUNG[b["khung"]][0], "vao:" + b["vao"], "dan:" + b["dan"]})


def giong(a: dict, b: dict) -> float:
    x, y = _ho(a), _ho(b)
    return len(x & y) / max(1, min(len(x), len(y)))


def _sac(h: str) -> float:
    import colorsys
    return colorsys.rgb_to_hsv(*[float(v) for v in N.rgb(h)])[0]


def sac_clip(pdir) -> list[float]:
    """các sắc chủ đạo (0–1) ở vùng đặt chữ của clip quay: phòng tông be / nâu, cây xanh… Chữ nhấn đè lên hình phải khác các sắc này. [] = clip trung tính."""
    f = next((x for x in sorted((Path(pdir) / "proxy").glob("proxy.*")) if x.suffix in (".mov", ".mp4")), None)
    if not f:
        return []
    try:
        import cv2
        import numpy as np
        c = cv2.VideoCapture(str(f))
        n, xs = int(c.get(cv2.CAP_PROP_FRAME_COUNT)), []
        for i in range(8):
            c.set(cv2.CAP_PROP_POS_FRAMES, int(n * (i + .5) / 8))
            ok, im = c.read()
            if ok:
                xs.append(cv2.cvtColor(cv2.resize(im[int(im.shape[0] * .35):int(im.shape[0] * .9)], (64, 64), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2HSV).reshape(-1, 3).astype(np.float32))
        c.release()
        a = np.concatenate(xs)
        w = a[:, 1] / 255 * (a[:, 2] / 255)
        if w.mean() < .04:
            return []
        h = np.histogram(a[:, 0] / 180, bins=36, range=(0, 1), weights=w)[0] / w.sum()
        g = sum(np.roll(h, k) for k in (-2, -1, 0, 1, 2))          # phần màu nằm trong ±25° quanh mỗi sắc
        out: list[float] = []
        for i in np.argsort(-g):
            s = (i + .5) / 36
            if g[i] >= (.38 if out else .28) and all(min(abs(s - x), 1 - abs(s - x)) > .14 for x in out):
                out.append(round(float(s), 3))
        return out[:2]
    except Exception:
        return []


def _chim(mau: str, sac) -> bool:
    """màu nhấn trùng tông với clip → chữ chìm vào hình."""
    m = _sac(MAU[mau]["acc"])
    return any(min(abs(m - s), 1 - abs(m - s)) < .1 for s in sac or [])


def _tao(rnd: random.Random, cu: list[dict], sac: list | None = None) -> dict:
    """một bộ mới: mỗi nhóm lấy món LÂU chưa dùng nhất, rồi trong nhiều bộ thử chọn bộ khác các bộ gần đây nhất."""
    dung = {k: [x for b in cu[-60:] for x in (b[k] if k == "nen" else [b[k]])] for k in NHOM}

    def rut(k, loc=None):
        xs = [x for x in NHOM[k] if loc is None or loc(x)]
        moi = [x for x in xs if x not in dung[k]]
        return rnd.choice(moi or xs)
    best = None
    for _ in range(40):
        toi = rut("nen", lambda x: NEN[x]["tong"] == "toi")
        toi2 = rut("nen", lambda x: NEN[x]["tong"] == "toi" and NEN[x]["net"] != NEN[toi]["net"])
        b = {k: rut(k, (lambda x: not _chim(x, sac)) if k == "mau" else None) for k in NHOM if k != "nen"}
        b["nen"] = [toi, toi2, rut("nen", lambda x: NEN[x]["tong"] == "sang")]
        d = max([giong(b, x) * (1 if i == 0 else .8) for i, x in enumerate(reversed(cu[-4:]))] or [0])
        for x in cu[-3:]:                     # màu nhấn phải khác hẳn sắc với 3 bộ gần nhất
            s = abs(_sac(MAU[b["mau"]]["acc"]) - _sac(MAU[x["mau"]]["acc"]))
            d += .25 if min(s, 1 - s) < .08 else 0
        if best is None or d < best[0]:
            best = (d, b)
    g = [ghim_cua(x) for x in cu[-8:]]         # callout bản đồ: từng phần lấy món lâu chưa dùng nhất; chưa có lịch sử → mẫu gốc (số 0)
    best[1]["ghim"] = {k: rnd.choice([i for i in range(n) if i not in [x[k] for x in g][-(n - 1):]]) if g else 0 for k, n in GHIM.items()}
    return best[1]


def ghim_cua(b: dict) -> dict:
    """bộ callout bản đồ của một bộ kiểu; bộ chọn từ trước khi có nhóm này → suy ra cố định từ chính bộ đó (dựng lại không đổi)."""
    g = b.get("ghim") if isinstance(b.get("ghim"), dict) else {}
    r = random.Random(json.dumps({k: b.get(k) for k in NHOM}, sort_keys=True, ensure_ascii=False))
    d = {k: r.randrange(n) for k, n in GHIM.items()}
    return {k: g[k] if isinstance(g.get(k), int) and 0 <= g[k] < GHIM[k] else d[k] for k in GHIM}


def ban_cu(pdir) -> bool:
    """dự án đã xuất phim trước khi có bộ callout + cụm chữ mới (3.1.6) → giữ nguyên diện mạo đã chốt."""
    b = _doc(pdir).get("bo")
    return not hop_le(b) or ("ghim" not in b and _da_xuat(Path(pdir)))


def hop_le(b) -> bool:
    try:
        return all((all(n in NEN for n in b["nen"]) and len(b["nen"]) == 3) if k == "nen" else b[k] in NHOM[k] for k in NHOM)
    except Exception:
        return False


def _da_xuat(pdir: Path) -> bool:
    """dự án đã xuất phim mà chưa có bộ kiểu = làm bằng bản app cũ → giữ nguyên diện mạo đã chốt."""
    return any((pdir / d).exists() and any((pdir / d).rglob("*.mp4")) for d in ("renders", "exports", "output", "out", "versions", "review/versions"))      # versions = Text to Video / Voice to Motion, review/versions = Review


def du_an_moi(pdir) -> bool:
    """dự án làm bằng bản app có kho kiểu (đã có bộ kiểu, hoặc chưa xuất phim nào)."""
    return bool(_doc(Path(pdir))) or not _da_xuat(Path(pdir))


def _ghi(p: Path, d) -> None:
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        t = p.with_suffix(".tmp")
        t.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        t.replace(p)
    except OSError:
        pass


def _doc(pdir) -> dict:
    try:
        v = json.loads((Path(pdir) / "kieu.json").read_text(encoding="utf-8"))
        return v if hop_le(v.get("bo")) or v.get("cho") else {}
    except Exception:
        return {}


def bo_cua(pdir) -> dict | None:
    """bộ kiểu đã chọn của dự án (None = chưa có)."""
    b = _doc(pdir).get("bo")
    return b if hop_le(b) else None


def mau_cua(pdir) -> str:
    """màu nhấn của bộ kiểu ĐÃ chọn cho dự án ("" = dự án cũ, chưa có bộ kiểu)."""
    b = _doc(pdir).get("bo")
    return MAU[b["mau"]]["acc"] if hop_le(b) else ""


def ghi_mau_map(pdir, ra) -> None:
    """màu chữ tiêu đề cho bản đồ (Motion Maps, clip bản đồ của Talking Head): mau.json cho kit/src/lib.tsx. Dự án bản cũ → giữ vàng + cách xếp cũ."""
    b = _doc(pdir).get("bo")
    d = {"cu": True}
    if not ban_cu(pdir):
        a = MAU[b["mau"]]["acc"]
        r, g, u = (int(a[i:i + 2], 16) for i in (1, 3, 5))
        d = {"acc": a, "grad": "linear-gradient(180deg, " + ", ".join(f"{c} {max(6, round(p * 100))}%" for p, c in N.grad(b["mau"])) + ")", "glow": f"rgba({r},{g},{u},0.5)", "ghim": ghim_cua(b)}
    Path(ra).parent.mkdir(parents=True, exist_ok=True)
    Path(ra).write_text(json.dumps(d), encoding="utf-8")


def chon(pdir, loi: str = "", skill: str = "") -> dict | None:
    """bộ kiểu của dự án: đã chọn thì giữ (kieu.json, dựng lại không đổi). Mới: dùng tiếp bộ hiện tại nếu chưa hết lượt (1–3 video), hết lượt → bộ khác.
    None = dự án làm bằng bản app cũ, không khoác kiểu mới."""
    pdir = Path(pdir)
    v = _doc(pdir)
    if hop_le(v.get("bo")):
        return v["bo"]
    if _da_xuat(pdir) and not v:
        return None
    h, me = lich_su(), str(pdir.resolve())
    h = [x for x in h if x.get("pid") != me and hop_le(x.get("bo"))]
    rnd = random.Random(f"{me}|{len(h)}|{h[-1].get('t') if h else 0}")
    giu, moi = v.get("cho") == "cu" or xin_cu(loi), v.get("cho") == "moi"
    luot = h[-1].get("luot", 1) if h else 0
    lien = next((i for i, x in enumerate(reversed(h)) if x["bo"] != h[-1]["bo"]), len(h)) if h else 0
    sac = sac_clip(pdir) if skill == "talking-head-style" else None
    if h and not moi and (giu or lien < min(luot, LIEN)):
        bo, sl = h[-1]["bo"], luot
        if not giu and _chim(bo["mau"], sac):      # giữ kiểu, chỉ đổi màu nhấn cho nổi khỏi clip này
            bo = dict(bo, mau=_tao(rnd, [h[-1]["bo"]], sac)["mau"])
    else:
        ds = []
        for x in h:
            if not ds or ds[-1] != x["bo"]:
                ds.append(x["bo"])
        bo, sl = _tao(rnd, ds, sac), rnd.choice((1, 1, 2, 2, 3))
    h.append({"pid": me, "t": round(time.time()), "skill": skill, "luot": sl, "giu": giu, "bo": bo})
    _ghi(pdir / "kieu.json", {"bo": bo, "giu": giu})
    _ghi(SO(), h[-200:])
    return bo


_MOI = re.compile(r"(đổi|thay|chọn|lấy|làm)\s*(sang\s*)?(style|kiểu|phong cách)\s*(dáng\s*)?(khác|mới)|(style|kiểu|phong cách)\s*(khác|mới)\s*(đi|nhé|giúp|cho)", re.I)


def nghe(pdir, loi: str) -> str:
    """lời NGƯỜI DÙNG gõ (lời dặn lúc thêm video, khung chat): xin "style cũ" → lấy bộ của video trước; xin "đổi kiểu khác" → bộ mới. → "cu" | "moi" | ""."""
    pdir, loi = Path(pdir), str(loi or "")
    y = "cu" if xin_cu(loi) else "moi" if _MOI.search(loi) else ""
    if not y or not pdir.exists():
        return ""
    v, me = _doc(pdir), str(pdir.resolve())
    if v.get("bo") or not _da_xuat(pdir):
        h = [x for x in lich_su() if x.get("pid") != me]
        if y == "moi" and v.get("bo"):        # bộ đang dùng cũng tính là "vừa dùng" để bộ mới khác hẳn
            h.append({"pid": me + "#bo", "t": round(time.time()), "luot": 1, "bo": v["bo"]})
        _ghi(SO(), h[-200:])
        _ghi(pdir / "kieu.json", {"cho": y})
    return y


def o_dau(bo: dict | None) -> tuple | None:
    return THU_TU_O[KHUNG[bo["khung"]][2]] if bo else None


def khoac_th(plan, bo: dict | None) -> list[str]:
    """Talking Head: khoác bộ kiểu lên mọi ô người nói, cảnh đồ hoạ, chữ nhấn. KHÔNG thêm / bớt ô hay cảnh, không đổi lời, không đổi mốc. Idempotent."""
    if not bo:
        return []
    giu_mau = "mau_nguoi_dung" in (plan.notes or [])        # người dùng xin màu cụ thể → giữ màu đó
    acc = next((str(n)[7:].strip() for n in plan.notes if str(n).startswith("accent:")), "")
    plan.notes = [n for n in plan.notes if not str(n).startswith("chu:") and (giu_mau or not str(n).startswith("accent:"))] + ["chu:" + CHU[bo["chu"]][0]]
    if not giu_mau:
        plan.notes.append("accent:" + bo["mau"])
        for g in plan.text_groups:
            for sp in g.spans:
                if sp.palette in ("gold", "blue", "teal", "orange", "cyan") or sp.palette in MAU:   # đỏ (cảnh báo), trắng giữ nguyên ý
                    sp.palette = bo["mau"]
    toi = [n for n in bo["nen"] if NEN[n]["tong"] == "toi"]
    o = sorted([L for L in plan.layouts or [] if L.get("kind") == "pip"], key=lambda L: int(L["start"]))
    for i, L in enumerate(o):
        L["kk"] = dict({k: v for k, v in bo.items() if k != "nen"}, nen=toi[i % len(toi)])
    k = 0
    for m in sorted([m for m in plan.mg2 or [] if m.get("enabled", True)], key=lambda m: int(m["start"])):
        L = next((L for L in o if int(L["start"]) <= int(m["start"]) + 2 < int(L["end"])), None)
        cu = m.get("accent")
        m.update({x: y for x, y in gan(m, bo, k).items() if x in ("kk", "bgv", "accent")})
        if L and not L.get("noi"):
            m["kk"]["nen"] = L["kk"]["nen"]
        else:                                               # phủ kín khung: phụ đề Talking Head chữ trắng → chỉ dùng nền tối
            m["kk"]["nen"] = toi[k % len(toi)]
            k += 1
        if m.get("bgv") == "paper":
            m["bgv"] = "studio"
        m["accent"] = MAU[bo["mau"]]["acc"]
        if m.get("kind") == "brand" or giu_mau:             # logo thật giữ màu thương hiệu
            m.pop("accent", None)
            if cu:
                m["accent"] = cu
        elif m.get("kind") == "pip_cards":
            m.pop("accent2", None)
    return [ke(bo)]


def prompt_block(style: str, pdir) -> str:
    """khối "bộ kiểu của video này" trong lời giao việc cho Claude — mọi skill trừ Cartoon (người dùng tự chọn 1 trong 132 mẫu)."""
    try:
        bo = chon(pdir, skill=style)
    except Exception:
        return ""
    if not bo:
        return ""
    m, t = MAU[bo["mau"]], ke(bo)
    s = (f"\n\n## BỘ KIỂU CỦA VIDEO NÀY (app chọn từ kho {dem()['tong']} kiểu, tự đổi sau 1–3 video vì khách ghét lặp lại)\n{t}.\n"
         f"Màu nhấn {m['acc']}, nền tối {m['toi']}, nền sáng {m['sang']}. "
         + ("" if style in ("motion-maps", "review-editor") else "App TỰ khoác nền, màu, chữ động, kiểu thẻ, khung lên cảnh; Claude lo nội dung và chọn loại cảnh hợp lời.") + "\n"
         "Cảnh custom tự viết: dùng đúng màu nhấn + nền trên, không tự đặt bảng màu khác. Người dùng xin màu cụ thể → làm theo người dùng"
         + (" (đổi \"accent:<màu>\" trong plan.notes và thêm note \"mau_nguoi_dung\")" if style == "talking-head-style" else "") + ".\n"
         "Người dùng gõ \"style cũ\" / \"kiểu như video trước\": app tự lấy lại bộ của video trước, không cần Claude đoán.\n")
    if style == "motion-maps":
        try:                                               # hai nền vẽ sẵn cho cảnh motion graphic toàn màn
            import cv2
            (Path(pdir) / "kho").mkdir(parents=True, exist_ok=True)
            for i, n in enumerate(bo["nen"][:2], 1):
                f = Path(pdir) / "kho" / f"nen_{i}.jpg"
                if not f.exists():
                    ok, b = cv2.imencode(".jpg", (N.ve(n, bo["mau"], 1080, 1920)[..., ::-1] * 255).astype("uint8"), [cv2.IMWRITE_JPEG_QUALITY, 93])
                    f.write_bytes(b.tobytes())
            ghi_mau_map(pdir, Path(pdir) / "kho" / "mau.json")          # new_project.py chép vào src/ của bộ dựng
        except Exception:
            pass
        s += (f"Motion Maps: bộ này CHỈ áp cho chữ tiêu đề / số nhấn (app ĐÃ ghi sẵn vào src/mau.json: để grad gold / mặc định là ra đúng màu của video; muốn vàng thật thì grad vang; KHÔNG tự sửa GRADS) và nền các cảnh motion graphic "
              "toàn màn (ảnh vẽ sẵn kho/nen_1.jpg, kho/nen_2.jpg trong thư mục dự án → chép vào rmap/public, đổi nhau giữa các cảnh). Callout + thẻ thông tin cũng đã có kiểu và màu sẵn cho video này (src/mau.json, bộ ghim kit/ghim.tsx tự đọc; không tự vẽ callout khác). GIỮ NGUYÊN luật đã duyệt: viền khoanh dự án theo màu chủ đầu tư, "
              "tuyến đường màu vàng, ảnh vệ tinh, nước, cây và ban ngày của kiểu 3D giữ màu thật.\n")
    if style == "review-editor":
        s += f"Review: ghi \"accent\": \"{m['acc']}\" vào edit.json.\n"
    return s


def ke(b: dict) -> str:
    """một dòng tiếng Việt cho nhật ký."""
    t = lambda s: s.replace("_", " ").replace(".", " · ")
    return f"kiểu của video: màu {t(b['mau'])}, nền {t(b['nen'][0])}, chữ {t(b['chu'])}, thẻ {t(b['the'])}, khung người nói {t(b['khung'])}"


# ================================================================ áp vào cảnh
@lru_cache(maxsize=24)
def _uri(nen: str, mau: str, W: int, H: int) -> str:
    import cv2
    import numpy as np
    im = N.ve(nen, mau, W, H)
    r = np.random.RandomState(5).randn(H, W, 1).astype(np.float32) * .006          # hạt rất nhẹ: hết vằn bậc màu ở nền tối
    ok, b = cv2.imencode(".jpg", (np.clip(im + r, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
    return "data:image/jpeg;base64," + base64.b64encode(b.tobytes()).decode()


def gan(sc: dict, bo: dict, i: int) -> dict:
    """cảnh thứ i nhận bộ kiểu: nền xoay tối A / tối B / tối A / sáng… (không hai cảnh liền nhau trùng). Cảnh người dùng / Claude đặt nền riêng thì giữ."""
    n = bo["nen"][[0, 1, 0, 2, 1, 0, 1, 2][i % 8]]
    s = dict(sc, kk=dict({k: v for k, v in bo.items() if k != "nen"}, nen=n))
    if not (sc.get("bgv") == "clear" or sc.get("bg") == "blur" or sc.get("over")):
        s["bgv"] = "paper" if NEN[n]["tong"] == "sang" else "studio"
    s["accent"] = N.dam(bo["mau"]) if s.get("bgv") == "paper" else MAU[bo["mau"]]["acc"]
    return s


_WISLAM = re.compile(r"const WI=\(els,t,st\)=>\{.*?\};const SLAM=\(els,t\)=>\{.*?\+\.02\)\};", re.S)
_STG = re.compile(r"tl\.fromTo\(q\('\.stg'\),\{scale:1\.14,opacity:0,filter:'blur\(18px\)'\},\{scale:1,opacity:1,filter:'blur\(0px\)',duration:\.55,ease:'expo\.out'\},0\);")
_PCW = re.compile(r"tl\.from\(PW\('([^']+ \.w)'\),\{y:\d+,opacity:0,filter:'blur\(\d+px\)',duration:[\d.]+,ease:'expo\.out',stagger:\.09\},([\d.]+)\);")
_PCC = re.compile(r"tl\.from\(q\('\.c(\d)'\),\{y:60,opacity:0,filter:'blur\(10px\)',duration:\.55,ease:'expo\.out'\},([\d.]+)\);")


def _vao_js(ten: str, i: int) -> str:
    v = VAO[ten]
    return ("x:-120,opacity:0" if i % 2 == 0 else "x:120,opacity:0") if v == "SOLE" else v


def _den(v: str) -> str:
    """trạng thái cuối ứng với một trạng thái đầu."""
    d = {"opacity": "1", "filter": "'blur(0px)'", "clipPath": "'inset(0% 0% 0% 0%)'", "x": "0", "y": "0", "rotation": "0", "rotationX": "0", "rotationY": "0"}
    return ",".join(f"{k}:{d[k]}" for k in re.findall(r"(\w+):", v) if k in d)


# chữ tô chuyển sắc có hộp nền rộng hơn mực (chừa chỗ cho dấu) → bộ kiểm HyperFrames tưởng hộp đó che dòng bên cạnh rồi chặn xuất.
# Đánh dấu đúng những chữ chỉ chạm HỘP của chữ chuyển sắc khác; mực đè mực thật đã có do_khoi.js ("chữ đè chữ") bắt.
_CHONG_HOP = ("{const CH=()=>{const S=document.querySelector(sel);if(!S)return;const E=[...S.querySelectorAll('*')].filter(e=>!e.closest('svg')),"
              "G=E.filter(e=>{const c=getComputedStyle(e);return (c.webkitBackgroundClip||c.backgroundClip)=='text'&&c.backgroundImage!='none'}).map(e=>[e,e.getBoundingClientRect()]);if(!G.length)return;"
              "for(const e of E){if(![...e.childNodes].some(n=>n.nodeType==3&&n.data.trim())&&!e.matches('.w,.ktc,.kch'))continue;const r=e.getBoundingClientRect();"
              "if(G.some(([g,b])=>g!==e&&!g.contains(e)&&!e.contains(g)&&r.left<b.right+24&&r.right>b.left-24&&r.top<b.bottom+40&&r.bottom>b.top-40))"
              "for(let p=e;p&&p!==S;p=p.parentElement){p.setAttribute('data-layout-allow-occlusion','');if(p.parentElement&&p.parentElement.textContent!==p.textContent)break}}};"
              "CH();document.fonts.ready.then(CH);setTimeout(CH,80)}")


def ap(L: dict, sc: dict, W: int, H: int, D: float) -> dict:
    """lớp html của một cảnh (mg2.layer) → cùng cảnh đó theo bộ kiểu sc["kk"]. Cảnh không thuộc bộ tối giản / thẻ pip thì chỉ đổi màu nhấn."""
    kk = sc.get("kk")
    if not kk or L.get("type") != "html":
        return L
    html, css, js = L.get("html", ""), L.get("css", ""), L.get("js", "")
    mz, pc = 'class="mz ' in html, 'class="pw"' in html
    if not (mz or pc):
        return L
    add = ".ktc{white-space:nowrap}.kch{display:inline-block;white-space:pre}.mz .big .ktc,.mz .big.ktc,.mz .big:has(span),.mz .big span:has(span){background-image:none!important}"
    d = N.dam(kk["mau"])
    # NỔI: màu nhấn đậm cho chữ trên thẻ giấy; chân chữ không tô tối; nền sáng thì chữ chính đi từ đậm tới màu nhấn; chữ phụ và dòng đã qua vẫn phải đọc được
    add += (f".mz,.pw{{--accs:{d}}}.mz.dark{{--gr:linear-gradient(180deg,#fff .185em,color-mix(in srgb,var(--acc) 48%,#fff) .67em,var(--acc) 1.15em);--mute:rgba(244,244,241,.72)}}"
            f".mz.paper{{--g0:{MAU[kk['mau']]['ruc1']};--gr:linear-gradient(176deg,{MAU[kk['mau']]['ruc1']} .3em,{MAU[kk['mau']]['ruc2']} 1.35em);--mute:rgba(17,17,17,.66)}}.mz.paper .bx{{filter:none!important}}.mz.paper .big{{filter:drop-shadow(0 .03em .03em rgba(20,22,40,.14)) drop-shadow(0 .1em .14em color-mix(in srgb,{MAU[kk['mau']]['ruc2']} 15%,transparent))!important}}")
    js = re.sub(r"\{opacity:\.(35|38|5),(?=duration|scale)", "{opacity:.66,", js)
    sang = "linear-gradient(180deg,#FFFFFF .51em,var(--acc2) 1.07em,var(--acc) 1.59em)"
    add += (".mz.dark .pill.on{color:#0d0e11}"                                       # nhãn trên màu nhấn sáng: chữ đen mới đọc được
            f".pc .card.hot .tt,.pc .card.hot .tt .w,.pc .card.hot .tt .kch{{text-shadow:none}}.pc .card.hot .tt .w{{background-image:{sang}}}")      # bóng chữ đè lên gradient làm thẻ đang nói xỉn hơn thẻ khác
    if THE[kk["the"]][1] in ("o_vuong", "tron"):
        add += ".pc .card.hot .tile svg{stroke:#0d0e11}"
    add += css_the(kk["the"])
    if pc:                                   # chữ tô gradient tách từng chữ cái: gradient phải nằm ở từng chữ, chừa chỗ cho dấu
        add += (".pc .w.ktc{background-image:none!important;filter:none}.pc .kch{line-height:1.02}.pc .nm .w.a .kch,.pc .card.hot .tt .w .kch{padding:.4em 0 .34em;margin:-.4em 0 -.34em;"
                "background-image:linear-gradient(180deg,#FFFFFF .16em,var(--acc2) .97em,var(--acc) 1.64em);-webkit-background-clip:text;background-clip:text;color:transparent}"
                ".pc .nm .w.a .kch{filter:drop-shadow(0 0 calc(14px*var(--s)) color-mix(in srgb,var(--acc) 45%,transparent))}")
        if THE[kk["the"]][0] == "giay":
            add += ".pc .card.hot .tt .w .kch{background-image:none;color:var(--accs)}"
        add += _DAN_CSS.get(kk["dan"], "")
    else:
        a, b = NGHIENG[kk["dan"]]
        html = re.sub(r'(class="c[cp] c[cp]0"[^>]*?)rotate\(-?[\d.]+deg\)', rf"\g<1>rotate({a}deg)", html)
        html = re.sub(r'(class="c[cp] c[cp]1"[^>]*?)rotate\(-?[\d.]+deg\)', rf"\g<1>rotate({b}deg)", html)
        html = re.sub(r'(class="card cc0"[^>]*?)rotate\(-?[\d.]+deg\)', rf"\g<1>rotate({a}deg)", html)
        html = re.sub(r'(class="card cc1"[^>]*?)rotate\(-?[\d.]+deg\)', rf"\g<1>rotate({b}deg)", html)
    if mz:
        xep = kk["xep"]
        if (sc.get("khung") or {}).get("can"):                # cạnh ô người nói (bố cục chốt 2026-12-29): video dọc canh giữa cùng trục; chữ tách riêng quanh đầu người thì không đóng khung
            from .minimal import _tach
            t = "tron" if _tach(sc) else xep.split(".")[-1]
            if H > W or _tach(sc):
                xep = f"{'trai' if t == 'canh_day' else 'giua'}.tren.{t}"
        add += css_xep(xep) + _NUT[SO_DO[kk["so_do"]][0]] + _DAY[SO_DO[kk["so_do"]][1]] + _HANG[DANH_SACH[kk["ds"]][0]] + _CSO[DANH_SACH[kk["ds"]][1]]
        if "mbg b-" in html:
            add += f".mz .mbg{{background:url({_uri(kk['nen'], kk['mau'], W, H)}) 50% 50%/cover no-repeat!important;inset:-3%!important}}.mz .mfr{{display:none}}"
            js += f"tl.fromTo(q('.mbg'),{{x:-14,y:8}},{{x:14,y:-8,duration:{D:.2f},ease:'none'}},0);"
        js, n = _WISLAM.subn(lambda m: js_chu(kk["chu"]), js)
        if 'class="mz paper' in html and kk["xep"].endswith(".khoi"):      # nền sáng: khối sau chữ là thẻ trắng nổi, không phủ màu nhạt (chữ đỏ trên hồng = bệt)
            add += ".mz .ttl{background:#fff!important;box-shadow:0 0 0 calc(24px*var(--s)) #fff,0 calc(30px*var(--s)) calc(64px*var(--s)) calc(20px*var(--s)) rgba(24,28,50,.15)}"
        if W > H and not sc.get("khung") and not sc.get("_onmedia") and "class=l3" in html.replace('"', "") and "class=tbx" in html.replace('"', ""):
            add += ".mz .tbx{margin-top:-11%}"                  # khung ngang toàn màn: tiêu đề 3 dòng từng lấn xuống dải phụ đề
        from .minimal import do_js, sat_js
        for q_ in () if sc.get("khung") or not sat_js(sc) else ("const q=s=>{const n=document.querySelectorAll(sel+' '+s);return n.length>1?n:n[0]};", "const q=s=>document.querySelector(sel+' '+s);"):
            if js.startswith(q_):                          # toàn khung: hai dòng nhỏ đứng sát chữ chính (đo mực thật); cảnh cạnh ô người nói: packs.layer lo
                js = q_ + do_js(sat_js(sc)) + js[len(q_):]
                break
        add += ".mz .lgrid{display:none}"                  # mảng lưới nhỏ của mẫu cũ chồng lên nền mới
        v = CANH[kk["canh"]]
        js = _STG.sub(lambda m: f"tl.fromTo(q('.stg'),{{{v}}},{{{_den(v)},duration:.6,ease:'expo.out'}},0);tl.set(q('.stg'),{{clipPath:'none'}},.62);", js)
        js = js.replace("tl.fromTo(q('.cam'),{scale:1},{scale:1.04,duration:DD,ease:'none'},0);", "tl.fromTo(q('.cam'),{y:8},{y:-8,duration:DD,ease:'none'},0);")     # trôi nhẹ thay vì phóng dần
        js = js.replace("tl.to(q('.stg'),{scale:.92,y:-60,opacity:0,", "tl.to(q('.stg'),{y:-40,opacity:0,")
    if pc:
        js = f"const LIM={max(1.0, D - 1.1):.2f};const AT=(t,d)=>Math.max(.05,Math.min(t,Math.max(.05,{D:.2f}-.5-(d||0))));" + js_chu(kk["chu"]) + js
        js = _PCW.sub(lambda m: f"CD(PW('{m.group(1)}'),{m.group(2)});", js)
        js = _PCC.sub(lambda m: (lambda v: f"tl.fromTo(q('.c{m.group(1)}'),{{{v}}},{{{_den(v)},duration:.6,ease:'expo.out'}},{m.group(2)});"
                                           f"tl.set(q('.c{m.group(1)}'),{{clipPath:'none',filter:'none'}},{float(m.group(2)) + .61:.2f});")(_vao_js(kk["vao"], int(m.group(1)))), js)
        if THE[kk["the"]][0] == "vat_goc":    # mặt vát góc dùng clip-path riêng → không xoá sau khi vào
            js = js.replace("{clipPath:'none',filter:'none'}", "{filter:'none'}")
            if "clipPath" in VAO[kk["vao"]]:
                js = js.replace(VAO[kk["vao"]], VAO["troi"]).replace(_den(VAO[kk["vao"]]), _den(VAO["troi"]))
    return dict(L, html=html, css=css + add, js=js + _CHONG_HOP)
