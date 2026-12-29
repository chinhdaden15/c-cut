"""Talking Head — KHUNG HÌNH YÊN (người dùng chốt 2026-12-29: "nói một câu là giật… clip gốc nhìn rất dễ chịu, đâu phải lúc nào cũng cần zoom").

Mặc định KHÔNG zoom. App tự đưa mọi kế hoạch về luật này trước khi dựng, dù kế hoạch đặt dày tới đâu:
- bỏ phóng to thu nhỏ xen kẽ ở chỗ cắt lặng (fx zoom mode "cut") và đổi cỡ cảnh giữa chừng (plan.framing);
- zoom nhấn chỉ còn vài lần cả phim: cách nhau ≥ 25 giây, phóng ≤ 6 %, trôi vào hơn một giây rồi trôi ra (mode "em"),
  chỉ khi người nói đang toàn khung đủ lâu để đi hết một nhịp — không đủ chỗ thì bỏ hẳn;
- người dùng nhắn xin zoom ở một chỗ: params "yeu_cau": true → giữ (≤ 15 %, vẫn trôi êm);
- CHỈ zoom bị bỏ. Bố cục đã duyệt GIỮ NGUYÊN: người nói thu vào ô chữ nhật / vuông, motion graphic nằm bên cạnh — chỉ trôi vào / ra êm hơn.
  (29/12 từng đặt luật ô ≥ 4 s, cách nhau ≥ 5 s, Claude bèn bỏ hết ô + motion graphic, người dùng mắng: "tôi đâu kêu sửa cái đó".)
  check() vì vậy bắt chiều ngược lại: phim không còn ô + motion graphic nào thì KHÔNG cho xuất.
Dự án đã xuất bằng bản cũ (giu_mat.luat_moi = False) giữ nguyên cách dựng cũ.
"""
from __future__ import annotations

VAO_S, RA_S = 1.4, 1.4          # thời gian trôi vào / trôi ra
DAI_S = 4.0                     # một lần zoom dài ít nhất chừng này (vào + đứng + ra)
CACH_S = 25.0                   # hai lần zoom cách nhau ít nhất
PHONG, PHONG_YC = 1.06, 1.15    # mức phóng tối đa: tự đặt / người dùng yêu cầu
O_EASE = 26                     # frame thu người vào ô / bung ra (cũ 16, đường cong gắt)
PHIM_S = 20.0                   # phim dài hơn chừng này phải có bố cục ô + motion graphic
BO_O = "bo_o_nguoi_noi"         # ghi vào plan.notes khi CHÍNH người dùng xin không thu vào ô


def _em(u: float) -> float:
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (6 * u - 15) + 10)


def muc(e, f: int, fps: int, het: int) -> float:
    """0..1: mức phóng của một lần zoom êm tại frame f; zoom chạy tới hết phim thì không trôi ra."""
    a, b = int(e.start), int(e.end)
    if not a <= f < b:
        return 0.0
    vao = _em((f - a + 1) / (VAO_S * fps))
    return vao if b >= het - 2 else min(vao, _em((b - f) / (RA_S * fps)))


def _o(plan) -> list[tuple[int, int]]:
    """các khoảng người nói KHÔNG ở toàn khung (trong ô / bị che), ô sát nhau gộp làm một."""
    from . import layouts as LY, mg2 as MG2
    xs = [(int(L["start"]), int(L["end"])) for L in plan.layouts or [] if L.get("enabled", True) and L.get("kind") in LY.KINDS]
    xs += [(int(a), int(b)) for a, b in MG2.covers(plan)]
    out: list[list[int]] = []
    for a, b in sorted(xs):
        if out and a - out[-1][1] <= LY.KE:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]


def apply(plan, pdir=None) -> list[str]:
    from . import giu_mat as GM, timeline as T
    if not GM.luat_moi(pdir):
        return []
    log: list[str] = []
    T.build_mapping(plan)
    fps, D = plan.fps, plan.duration_frames
    if plan.framing:
        plan.framing = None
        log.append("bỏ đổi cỡ cảnh giữa chừng — khung hình đứng yên")
    for L in plan.layouts or []:
        if L.get("kind") == "pip":
            L["ease_f"], L["em"] = O_EASE, True
    zs = [e for e in plan.fx if e.type == "zoom"]
    if not zs:
        return log
    o = _o(plan)
    giu, truoc = [], None
    for e in sorted((e for e in zs if e.enabled and e.params.get("mode") != "cut"), key=lambda e: (not e.params.get("yeu_cau"), int(e.start))):
        yc = bool(e.params.get("yeu_cau"))
        a = int(e.start)
        if any(x <= a < y for x, y in o):
            continue
        den = min([x for x, _ in o if x > a] + [D])                       # hết đoạn toàn khung
        b = min(den, max(int(e.end), a + int(DAI_S * fps)))
        if b - a < DAI_S * fps:                                           # không đủ chỗ trôi vào rồi trôi ra → vội, bỏ
            continue
        if any((abs(a - int(g.start)) < CACH_S * fps and not yc) or (a < int(g.end) and int(g.start) < b) for g in giu):
            continue
        e.start, e.end = a, b
        e.params = {**{k: v for k, v in e.params.items() if k in ("cx", "cy", "yeu_cau")}, "mode": "em",
                    "scale": round(min(float(e.params.get("scale", PHONG)), PHONG_YC if yc else PHONG), 3)}
        giu.append(e)
    if len(giu) != len(zs):
        log.append(f"zoom: {len(zs)} → {len(giu)} (khung hình yên, chỉ giữ chỗ đủ dài để trôi êm)")
    ids = {id(e) for e in giu}
    plan.fx = [e for e in plan.fx if e.type != "zoom" or id(e) in ids]
    return log


def check(plan, pdir=None) -> list[tuple[str, str]]:
    from . import giu_mat as GM
    if not GM.luat_moi(pdir) or plan.duration_frames < PHIM_S * plan.fps or BO_O in (plan.notes or []):
        return []
    mg = [(int(m["start"]), int(m["end"])) for m in plan.mg2 or [] if m.get("enabled", True)]
    o = [L for L in plan.layouts or [] if L.get("enabled", True) and L.get("kind") == "pip"
         and any(min(b, int(L["end"])) - max(a, int(L["start"])) > plan.fps for a, b in mg)]
    can = 1 if plan.duration_frames < 40 * plan.fps else 2
    if len(o) >= can:
        return []
    return [("error", f"mất bố cục đã duyệt: cả phim chỉ còn {len(o)} đoạn người nói thu vào ô chữ nhật có motion graphic bên cạnh (cần ≥ {can}). "
                      "Khung hình yên chỉ là BỎ ZOOM, không phải bỏ ô: dùng plan.layouts pip + mg2 (pip_cards / m_*), không thay bằng thẻ nổi trên khung. "
                      f"Chỉ khi chính người dùng xin không thu vào ô mới ghi plan.notes \"{BO_O}\"")]
