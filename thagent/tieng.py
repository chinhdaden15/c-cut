"""Luật tiếng hiệu ứng dùng chung cho MỌI skill (người dùng chốt 2026-12-28: "toàn tiếng chuyển cảnh, nghe điếc tai").

- Chuyển cảnh, thẻ trượt vào, máy quay bay, vẽ nét: IM LẶNG. Không whoosh / swoosh / swish / riser / glitch / flash / transition tự động.
- Chỉ kêu ở điểm nhấn THẬT: số chạm đích, chữ chính quan trọng, mục được liệt kê, dấu tích. Tiếng ngắn, trầm, nhỏ hơn giọng rõ.
- Thưa: hai tiếng cách nhau ≥ 3 s, cú đập ≥ 12 s, cả video ≤ 1 tiếng / 6 s; 2 s cuối để câu kết tự đứng.
- Người dùng tự đưa file âm của họ vào (đường dẫn / tên file cụ thể, "giu": true) thì giữ nguyên.
"""
from __future__ import annotations

QUET = {"whoosh", "swoosh", "swish", "riser", "glitch", "transition", "flash", "sweep", "air", "mgtrans", "card", "shimmer", "tick", "typing",
        "data", "write", "keystroke", "u_swish", "u_flash", "u_card", "u_tick", "whoosh_short", "shimmer_light", "sub_drop", "marker", "data_tick"}
NANG = {"boom", "impact", "hit", "stamp", "thud", "impact_soft", "u_money", "money", "end"}
GAP, GAP_NANG, MOI_GIAY, CUOI = 3.0, 12.0, 6.0, 2.0
GIAM = {"nang": -5.0, "nhe": -3.0}                       # dB cộng thêm vào mức sẵn có của kho
UU_TIEN = {"money": 0, "u_money": 0, "success": 1, "check": 1, "glass": 1, "end": 1, "impact": 2, "hit": 2, "boom": 2, "stamp": 2, "impact_soft": 2}


def ho(ten: str) -> str:
    """họ âm: "pop_03" → pop, "role:swoosh" → swoosh, "whoosh_1" → whoosh."""
    t = str(ten or "").lower().strip().removeprefix("role:")
    if t in QUET or t in NANG:
        return t
    t2 = t.rstrip("0123456789").rstrip("_")
    return t2 if t2 in QUET or t2 in NANG or "_" not in t2 else t2.split("_")[0] if t2.split("_")[0] in QUET | NANG else t2


def la_quet(ten: str) -> bool:
    return ho(ten) in QUET


def loc(evs: list, dur: float, t, ten, giu=lambda e: False) -> list:
    """lọc danh sách sự kiện bất kỳ theo luật chung. t(e) → giây, ten(e) → tên âm / vai trò, giu(e) → âm người dùng chỉ đích danh.
    Trả các sự kiện được giữ, đúng thứ tự thời gian."""
    vip = [e for e in evs if giu(e)]
    ung = [e for e in evs if not giu(e) and not la_quet(ten(e)) and (dur <= 0 or float(t(e)) <= dur - CUOI)]
    ung.sort(key=lambda e: (UU_TIEN.get(ho(ten(e)), 5), float(t(e))))
    keep = list(vip)
    tran = max(1, int(dur / MOI_GIAY)) if dur > 0 else 10 ** 6
    for e in ung:
        if len(keep) - len(vip) >= tran:
            break
        x, nang = float(t(e)), ho(ten(e)) in NANG
        if any(abs(x - float(t(o))) < GAP for o in keep):
            continue
        if nang and any(ho(ten(o)) in NANG and abs(x - float(t(o))) < GAP_NANG for o in keep):
            continue
        keep.append(e)
    return sorted(keep, key=lambda e: float(t(e)))


def giam(ten: str) -> float:
    """dB hạ thêm cho một âm."""
    return GIAM["nang" if ho(ten) in NANG else "nhe"]
