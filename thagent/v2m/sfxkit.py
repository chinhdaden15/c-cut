"""Kho SFX của Voice to Motion — lấy từ thư viện SFX thật của người dùng (giống cách Talking Head dùng), chia theo VAI TRÒ.

- build(): nhập lại kho từ thư mục nguồn → assets/sfx_v2m/<vai_trò>_NN.wav (48 kHz mono, bỏ lặng đầu, cắt độ dài,
  fade đuôi, chuẩn đỉnh −3 dBFS) + manifest.json (nguồn, đỉnh peak_ms để đặt đỉnh âm đúng khung hành động).
- pick(role, k): chọn âm trong pool theo vòng, không lặp liền kề.
- auto_events(tl): sinh SFX từ CHÍNH chuyển động của timeline (mỗi tỷ lệ khung có SFX khớp hình của mình).
"""
from __future__ import annotations

import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np

from ..paths import ROOT

KIT_DIR = ROOT / "assets" / "sfx_v2m"
SRC_ROOT = Path.home() / "Documents" / "Chính Dùng" / "SFX"

# vai trò → (mô tả, gain mặc định dB, độ dài tối đa s, [file nguồn trong SRC_ROOT])
KIT = {
    "whoosh":     ("camera đi xa, chuyển vùng", -17, 1.0, ["Woosh/Short, Deep, Dry.mp3", "Woosh/Short, Low, Dry 02.mp3",
                                                         "Woosh/Short, Stove, Dry 01.mp3", "Swish/Short, Bandpass, Dry.mp3"]),
    "swish":      ("vật trượt vào, tuyến bắt đầu vẽ", -19, 0.7, ["Swish/Short, Wind Gusts, Dry.mp3", "Swish/Organic, Cloth.mp3",
                                                              "Swish/Sword Swing 02.mp3"]),
    "click":      ("pin, callout, điểm đến", -15, 0.45, ["Click/Neutral, Select Tone 03.mp3", "Best/Neutral, Select Tone 01.mp3",
                                                     "Click/Digital, Video Game, Select, Positive, Notification 03.mp3",
                                                     "User Interface/Button Press Click, Tap, Video Game, Main Menu, Select, Positive 04.mp3"]),
    "pop":        ("thẻ, nút, shape xuất hiện", -16, 0.6, ["User Interface/Notification, Message, Text.mp3",
                                                       "User Interface/Notification, Attention, Positive, Funny, Short 01.mp3",
                                                       "Click/Sci Fi Games, UI Menu, Very Short, Open 09.mp3",
                                                       "User Interface/Sci Fi Games, UI Menu, Very Short, Open 11.mp3"]),
    "tick":       ("liệt kê, từng mục, từng chữ nhấn", -14, 0.15, ["Best/Neutral, Select Tone 01.mp3", "Click/Neutral, Select Tone 03.mp3",
                                                              "Gõ phím/Keyboard, Small, Bluetooth, Type, Key Press, Spacebar 01.mp3"]),
    "impact":     ("thông điệp chính, câu kết", -13, 1.6, ["Impact/Impact, Final Hit.mp3", "Impact/Impact, Dark, Cinematic, Snappy Hit.mp3",
                                                       "Impact/Impact, Dark, Cinematic, Hard Hit 01.mp3"]),
    "flash":      ("tiêu đề lớn, đảo nền", -14, 1.2, ["Best/Flash, Modern, Design 03.mp3", "Chụp ảnh/Flash, Modern, Design 01.mp3",
                                                  "Chụp ảnh/Flash, Modern, Design 02.mp3", "Chụp ảnh/Flash, Modern, Design 04.mp3"]),
    "transition": ("đổi chương, chuyển cảnh phủ", -16, 1.1, ["User Interface/Glitch Transition 02.mp3",
                                                         "Impact/Sweep, Transition, Hard Hitting, Dark 02.mp3"]),
    "success":    ("hoàn tất, dấu ✓", -16, 1.1, ["User Interface/Notification, Checkpoint, Bling, Positive, Happy 06.mp3",
                                              "User Interface/Success, Reward, Bright, Happy Twinkle 01.mp3"]),
    "money":      ("tiền, giá, chi phí", -15, 1.0, ["Tiền rơi, giấy, viết/Money, Coins, Stack, Fast.mp3",
                                                  "Tiền rơi, giấy, viết/Coins, Box, Cardboard, Coins Dropping 01.mp3"]),
    "paper":      ("trích dẫn, tài liệu, lật trang", -15, 0.8, ["Tiền rơi, giấy, viết/Page Turn, Large Binder 03.mp3",
                                                            "Tiền rơi, giấy, viết/Directory, Telephone Book, Page Turn 04.mp3"]),
    "write":      ("gạch chân, marker, vẽ nét tay", -17, 1.0, ["Tiền rơi, giấy, viết/Marker Writing Sound, Drag.mp3"]),
    "camera":     ("ảnh xuất hiện, chụp", -15, 0.45, ["Chụp ảnh/Digital SLR, Sony Alpha, Take Photo, Shutter Click Only.mp3",
                                                    "Chụp ảnh/Olympus OM D E M10 Digital Camera, Focus.mp3"]),
    "typing":     ("chữ gõ ra", -18, 1.4, ["Gõ phím/Smartphone, Type, Sentence, Words, Clicks, Phone Filter.mp3"]),
    "data":       ("bản đồ, biểu đồ, dữ liệu hiện ra", -18, 1.2, ["User Interface/Digital Transmission, Loading, Moving, Panning.mp3"]),
}


def _peak_ms(path: Path) -> float:
    with wave.open(str(path)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float)
        sr = w.getframerate()
    win = max(int(sr * 0.005), 1)
    e = np.convolve(x ** 2, np.ones(win) / win, "same")
    return round(float(np.argmax(e)) / sr * 1000, 1)


def build(src_root: Path = SRC_ROOT, log=print) -> dict:
    KIT_DIR.mkdir(parents=True, exist_ok=True)
    man = {}
    for role, (desc, gain, maxlen, files) in KIT.items():
        items = []
        for i, rel in enumerate(files):
            src = src_root / rel
            if not src.exists():
                log(f"  thiếu nguồn: {rel}")
                continue
            out = KIT_DIR / f"{role}_{i:02d}.wav"
            af = (f"silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.005,"
                  f"atrim=0:{maxlen},afade=t=out:st={max(maxlen - min(0.25, maxlen * 0.3), 0):.3f}:d={min(0.25, maxlen * 0.3):.3f},"
                  f"loudnorm=I=-16:TP=-1.5:LRA=11")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ac", "1", "-ar", "48000", "-af", af, str(out)], check=True)
            # chuẩn đỉnh −3 dBFS (cùng chuẩn Talking Head) rồi mới áp gain theo vai trò
            with wave.open(str(out)) as w:
                x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
            x = x / (np.abs(x).max() + 1e-9) * (10 ** (-3 / 20))
            with wave.open(str(out), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
                w.writeframes((x * 32767).astype(np.int16).tobytes())
            items.append({"file": out.name, "source": f"Chính Dùng/SFX/{rel}", "peak_ms": _peak_ms(out),
                          "dur_s": round(len(x) / 48000, 3)})
        man[role] = {"desc": desc, "gain_db": gain, "items": items,
                     "license": "thư viện SFX của người dùng (cùng nguồn với Talking Head)"}
        log(f"{role:<11} {len(items)} âm · {desc}")
    (KIT_DIR / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    return man


def manifest() -> dict:
    p = KIT_DIR / "manifest.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def roles() -> list[str]:
    return list(manifest())


def pick(role: str, k: int) -> dict | None:
    """âm thứ k của vai trò (xoay vòng, không lặp liền kề) → {path, peak_ms, gain_db}."""
    m = manifest().get(role)
    if not m or not m["items"]:
        return None
    import math as _m
    n = len(m["items"])
    step = next((s for s in range(n - 1, 0, -1) if _m.gcd(s, n) == 1 and s != 1), 1) if n > 2 else 1
    it = m["items"][(k * step) % n]          # nhảy bước nguyên tố cùng nhau: đi hết kho, không hai lần liền cùng âm, không lên/xuống đều
    return {"path": str(KIT_DIR / it["file"]), "peak_ms": it["peak_ms"], "gain_db": m["gain_db"]}


# ---------------- SFX tự động theo chuyển động thật của timeline ----------------
def auto_events(tl) -> list[dict]:
    """SFX hiện đại sinh từ chính chuyển động của timeline (đỉnh âm = thời điểm hành động), ÍT mà có lực:
    chuyển cảnh → swoosh · chữ lớn mở đầu / câu kết / chữ lớn giữa cảnh → boom (+ riser dâng trước nếu có chỗ) ·
    thẻ, nhãn, mục, icon → blip (thưa) · số liệu → data · ảnh/clip khung nhỏ, tuyến vẽ, camera đi xa → swoosh.
    Không thay SFX khai báo tay (bỏ sự kiện tự động trong ±0,3s quanh SFX tay). Mật độ ≤ 0,45/giây, swoosh chuyển cảnh cách nhau ≥ 2,5s."""
    from .render import camera_at
    have = set(manifest())
    R = lambda modern, old: modern if modern in have else old          # kho chưa có bộ hiện đại → vai trò cũ
    ev = []
    for k in tl.camera:
        dur = float(k.get("dur", 0.6))
        if dur < 0.35:
            continue
        a, b = camera_at(tl, float(k["t"]) - dur), camera_at(tl, float(k["t"]))
        dz = abs(math.log(max(b[2], 1e-6) / max(a[2], 1e-6)))
        dmov = math.hypot(b[0] - a[0], b[1] - a[1]) * max(a[2], b[2]) / tl.W
        if dz > 0.45 or dmov > 0.45:
            ev.append({"t": float(k["t"]) - dur * 0.5, "role": R("swoosh", "whoosh"), "why": "camera chuyển vùng"})
    # chuyển cảnh: mỗi lần đổi cảnh một swoosh (đỉnh ngay điểm cắt)
    for j, sc in enumerate(tl.scenes):
        if j > 0:
            tr = (sc.get("transition_in") or {}).get("type")
            ev.append({"t": float(sc["start_s"]), "role": R("glitch", "transition") if tr in ("glitch",) else R("swoosh", "whoosh"),
                       "why": f"chuyển cảnh {sc['id']}"})
    big_done = set()
    last_id = tl.scenes[-1]["id"] if tl.scenes else None
    first_id = tl.scenes[0]["id"] if tl.scenes else None
    for oid, o in tl.objs.items():
        rev = [e for e in tl.events.get(oid, []) if e["action"] == "reveal"]
        if not rev:
            continue
        t = float(rev[0]["start_s"]) + 0.06
        typ = o["type"]
        if o.get("role") in ("caption", "backdrop", "source"):
            continue
        kids = [c for c in tl.objs.values() if c.get("parent") == oid]
        if typ == "icon" and "check" in str(o.get("name", "")):
            ev.append({"t": t, "role": "success", "why": f"dấu tích {oid}"}); continue
        if typ == "counter":
            ev.append({"t": t, "role": R("data", "data"), "why": f"số liệu {oid}"}); continue
        if typ == "rect" and any(c["type"] == "text" for c in kids) and float(o.get("h", 0)) <= 200:
            ev.append({"t": t, "role": R("blip", "click"), "why": f"nhãn/từ khóa {oid}"}); continue
        if typ in ("callout", "routelabel"):
            ev.append({"t": t + 0.15, "role": R("blip", "click"), "why": f"callout {oid}"})
        elif typ == "text" and float(o.get("size", 0)) >= 80 and o.get("space") == "screen":
            sc = o.get("_scene")
            if sc in big_done:
                continue
            big_done.add(sc)
            sc_start = next((float(x["start_s"]) for x in tl.scenes if x["id"] == sc), 0.0)
            if sc in (first_id, last_id) or t - sc_start > 0.5:   # mở đầu, câu kết, hoặc chữ lớn bật giữa cảnh (không trùng chuyển cảnh)
                ev.append({"t": t + 0.05, "role": R("boom", "impact"), "why": f"chữ lớn {oid}", "riser": True})
        elif typ in ("rect", "icon", "circle", "stack", "image") and not o.get("parent") and float(o.get("r", 0) or 0) < 300:
            ev.append({"t": t, "role": R("blip", "pop"), "why": f"{typ} {oid}"})
        elif typ in ("video", "quote"):
            ev.append({"t": t, "role": R("swoosh", "camera"), "why": f"{typ} {oid}"})
        if typ == "list":
            for it in o.get("items", []):
                if isinstance(it, dict) and it.get("t") is not None:
                    ev.append({"t": float(it["t"]), "role": R("blip", "tick"), "why": f"mục {it.get('text', '')[:12]}"})
    for oid, evs in tl.events.items():
        o = tl.objs[oid]
        for e in evs:
            if e["action"] == "draw" and o["type"] in ("geoline", "line") and float(e.get("end_s", e["start_s"])) - float(e["start_s"]) >= 0.5:
                ev.append({"t": float(e["start_s"]) + 0.1, "role": R("swoosh", "swish"), "why": f"vẽ {oid}"})
    for oid, o in tl.objs.items():
        if o["type"] == "text" and (o.get("marker") or {}).get("t") is not None:
            ev.append({"t": float(o["marker"]["t"]), "role": "write", "why": f"marker {oid}"})
    manual = sorted(float(e["t"]) for sc in tl.scenes for e in sc.get("audio_events", []))
    prio = {"boom": 0, "impact": 0, "glitch": 1, "transition": 1, "swoosh": 2, "whoosh": 2, "data": 3, "success": 3, "write": 3,
            "blip": 5, "click": 5, "pop": 5, "camera": 5, "tick": 6, "swish": 6}
    ev = [e for e in ev if 0 <= e["t"] < tl.duration and not any(abs(e["t"] - m) < 0.3 for m in manual)]
    ev.sort(key=lambda e: (prio.get(e["role"], 9), e["t"]))
    out = []
    for e in ev:
        p = prio.get(e["role"], 9)
        if any(abs(e["t"] - o["t"]) < (0.35 if p < 5 else 0.6) for o in out):
            continue
        if p >= 5 and len([o for o in out if abs(o["t"] - e["t"]) < 1.5]) >= 1:   # âm nhẹ thưa: ≤ 1 trong 1,5s quanh đó
            continue
        if e["role"] in ("boom", "impact") and any(o["role"] in ("boom", "impact") and abs(o["t"] - e["t"]) < 4.0 for o in out):
            e = dict(e, role=R("swoosh", "whoosh"), riser=False)       # boom dày quá thì mất lực → swoosh
        out.append(e)
    # riser dâng lên trước boom (đỉnh riser = lúc đập) nếu 1,2s trước đó trống
    for e in list(out):
        if e.get("riser") and e["role"] == "boom" and e["t"] > 1.3 and "riser" in have and \
                not any(o is not e and e["t"] - 1.2 < o["t"] < e["t"] - 0.05 and prio.get(o["role"], 9) < 5 for o in out):
            out.append({"t": e["t"] - 0.02, "role": "riser", "why": f"dâng trước {e['why']}"})
    out.sort(key=lambda e: e["t"])                                      # chuyển cảnh dồn dập: swoosh cách nhau ≥ 2,5s (cảnh ngắn cắt im)
    keep, last_sw = [], -9.0
    for e in out:
        if e["role"] in ("swoosh", "whoosh") and e["t"] - last_sw < 2.5:
            continue
        if e["role"] in ("swoosh", "whoosh"):
            last_sw = e["t"]
        keep.append(e)
    out = keep
    if tl.duration > 0:                                                  # trần mật độ 0,45/giây: bỏ bớt âm nhẹ nhất (nghe dễ chịu, không dồn)
        cap = max(1, int(tl.duration * 0.45))
        if len(out) > cap:
            out.sort(key=lambda e: (prio.get(e["role"], 9), e["t"]))
            out = out[:cap]
    out.sort(key=lambda e: e["t"])
    counters: dict = {}
    for e in out:
        k = counters.get(e["role"], 0)
        e["k"] = k
        counters[e["role"]] = k + 1
        e.pop("riser", None)
    return out


LIGHT = {"blip", "pop", "click", "tick", "data", "camera", "typing", "swish"}
SWEEP = {"swoosh", "whoosh", "glitch", "transition"}
HEAVY = {"boom", "impact", "flash"}


def events(tl) -> list[dict]:
    """MỌI SFX của bản dựng (khai báo trong cảnh + tự động theo chuyển động) sau khi lọc thưa — nghe dễ chịu, không dồn:
    âm nhẹ (thẻ / mục / số) cách nhau ≥ 1,2s · gió chuyển cảnh ≥ 4s · cú đập ≥ 5s · tổng ≤ 0,4/giây (bỏ âm nhẹ trước).
    SFX chỉ đích danh file (sfx: "...") của người dùng / Claude giữ nguyên."""
    ev = [dict(e) for sc in tl.scenes for e in sc.get("audio_events", [])]
    if tl.theme.get("sfx_auto", True):
        ev += auto_events(tl)
    ev.sort(key=lambda e: float(e["t"]))

    def role(e):
        return e.get("role") or (e["sfx"][5:] if str(e.get("sfx", "")).startswith("role:") else None)
    keep, last = [], {}
    for e in ev:
        r, t = role(e), float(e["t"])
        if r is None or r == "riser":
            keep.append(e); continue
        g = "light" if r in LIGHT else "sweep" if r in SWEEP else "heavy" if r in HEAVY else r
        gap = {"light": 1.2, "sweep": 4.0, "heavy": 5.0}.get(g, 1.0)
        if t - last.get(g, -99) < gap or any(abs(t - float(o["t"])) < 0.25 for o in keep):
            continue
        last[g] = t
        keep.append(e)
    cap = max(2, int(tl.duration * 0.4))
    if len(keep) > cap:
        order = sorted(keep, key=lambda e: (role(e) in LIGHT, role(e) in SWEEP, float(e["t"])))
        drop = {id(e) for e in order[cap:]}
        keep = [e for e in keep if id(e) not in drop]
    for e in keep:
        e.pop("k", None)
    return keep
