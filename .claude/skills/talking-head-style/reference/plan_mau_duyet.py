"""MẪU CHUẨN HIỆN HÀNH — Talking Head theo mẫu Remotion người dùng duyệt (bản Devin Jatho v3, 2026-12-10; chốt lại 2026-12-19).
Copy rồi thay nội dung theo lời của video mới (mốc lấy từ words — giây TIMELINE sau khi cắt). KHÔNG dùng plan_v5_example.py (kiểu cũ).

Ngữ pháp:
- Chữ nhấn 2 tầng: chữ dẫn (Playfair nghiêng trắng) + chữ chính (Anton IN HOA gradient + glow nhẹ) — 2 span CÙNG cỡ, app tự xếp.
- Zoom có động cơ đúng từ nhấn (plan.fx zoom punch / out) — không zoom ngẫu nhiên. Cứ ≤ 3s có một nhịp mới.
- Đoạn liệt kê / giới thiệu nhiều thứ: thu người vào ô CHỮ NHẬT (plan.layouts pip portrait | landscape, đổi góc corner "tl")
  + mg2 pip_cards (khối tên kick / lead / name + thẻ hiện lần lượt đúng lúc nói, ≤ 1 thẻ hot, vạch bar chạy theo số).
- NGƯỜI NÓI LUÔN THẤY MẶT: cảnh m_* / bản đồ đặt lúc họ đang nói → app tự thu họ vào ô, đồ hoạ nằm cạnh; phủ kín khung CHỈ lúc họ cầm
  điện thoại / kịch bản ra đọc (work/gaze_override.json kind "read", xem python -m thagent.giu_mat <id>).
- Ý trừu tượng / số liệu: cảnh tối giản m_nodes / m_number / m_compare / m_steps / m_chart / m_words / m_object / m_portrait.
- MỘT màu nhấn cho cả video (đổi theo nội dung từng video). KHÔNG callout kính, icon 3D, chữ khổng lồ sau lưng, mg2 money/checklist/compare
  nền blur, KHÔNG loé trắng — preflight chặn.
"""
from thagent import pipeline as P, timeline as T
from thagent.schema import EditSegment as E, Plan, TextGroup as G, TextSpan as S, VideoFxEvent as FX, SoundEvent

PID = "<id>"
ACC, PAL = "#3D7BFF", "blue"                  # màu nhấn của video này (thẻ) + tông chữ: blue | gold | red | teal …
c = P.Ctx(PID)
c.project.style["voice_preprocessed"] = True
dur = c.project.source.duration
pl = Plan()
c.project.plan = pl
c.fit_frame()
c.project.plan = pl
KEEP = [(0.0, 9.68), (13.55, 32.1), (35.1, 44.5), (50.05, 56.05), (59.0, round(dur - 0.02, 3))]   # take tốt nhất, bỏ câu nói lại
pl.segments = [E(id=f"s{i:02d}", source_in=a, source_out=b, reason="giữ take tốt nhất", order=i) for i, (a, b) in enumerate(KEEP)]
T.build_mapping(pl)
F = lambda t: int(round(t * 30))               # giây TIMELINE → frame
pl.captions = True                              # phụ đề theo ý: Claude viết phude.json
pl.recipe = "bien_tap"                          # chỉ để chọn bộ âm
pl.sfx_pack = "mem"


def grp(gid, lead, main, t_lead, t_main, end, size=112):
    """chữ dẫn hiện lúc nói t_lead, chữ chính đúng lúc nói t_main (giây timeline)."""
    st = max(0, F(t_lead) - 3)
    sp = [S(text=lead, style="neon", neon_role="display", size=size, palette=PAL, motion="pop", delay_frames=3),
          S(text=main, style="neon", neon_role="display", size=size, palette=PAL, motion="pop", dy=size * 1.02,
            delay_frames=max(4, F(t_main) - st))]
    g = G(id=gid, preset="staggered_phrase", zone="chest", layer="front_of_subject", anchor_x=0.5, spans=sp,
          start=st, end=F(end), enter_frames=9, exit_frames=7)
    g.hit = F(t_main) + 4
    pl.sounds.append(SoundEvent(id=f"sfx_{gid}", asset="soft_00", linked_event=gid, hit=g.hit, gain_db=-17, priority=2))
    g.sfx = f"sfx_{gid}"
    pl.text_groups.append(g)


def zoom(i, a, b, scale, mode="punch"):
    pl.fx.append(FX(id=f"z{i:02d}", type="zoom", start=F(a), end=F(b), params={"scale": scale, "mode": mode}))


grp("g_open", "Alright,", "ladies & gentlemen", 0.0, 0.47, 1.5)   # hook: chữ hiện trong 1s đầu
grp("g_hook", "welcome to", "Nexus", 1.57, 2.50, 3.2)
grp("g_three", "we have", "3 programs", 6.97, 7.23, 9.5)
grp("g_least", "last but", "not least", 19.50, 20.53, 21.25)
grp("g_hire", "We're hiring", "video editors", 29.40, 30.16, 31.6)
grp("g_finish", "We own the", "finish line", 44.45, 45.10, 46.4)
grp("g_second", "Get used to", "second place", 49.60, 50.16, round(pl.duration_frames / 30 - 0.05, 2))
pl.text_groups[-1].exit_frames = 0

zoom(0, 0.0, 1.5, 1.14, "out")       # mở: lùi máy chậm
zoom(1, 2.50, 3.15, 1.12)            # "Nexus"
zoom(2, 7.23, 9.0, 1.15)             # "three"
zoom(3, 20.53, 21.2, 1.16)           # "not least"
zoom(4, 30.16, 31.3, 1.1)            # "video editors"
zoom(5, 45.10, 45.9, 1.15)           # "finish line"
zoom(6, 47.16, 48.2, 1.12)           # "exceeds"
zoom(7, 50.16, 50.9, 1.12)           # "second place"

L, M = [], []
# sơ đồ: Nexus = nối online business × creator economy
M.append({"id": "mg_venn", "kind": "m_nodes", "start": F(3.20), "end": F(6.92), "bgv": "navy_grid", "mode": "venn", "n": 2,
          "items": ["Online business", "Creator economy"], "accent": ACC, "label": "NEXUS", "at": [0.35, 1.3, 1.9]})
# ô dọc: hai chương trình đầu
a, b = 9.62, 18.95
L.append({"kind": "pip", "shape": "portrait", "start": F(a), "end": F(b), "bg": "beam"})
M.append({"id": "pip_programs", "kind": "pip_cards", "start": F(a), "end": F(b) - 12, "pip": "portrait", "accent": ACC,
          "side": {"kick": "NEXUS", "lead": "three", "name": "Programs"},
          "cards": [{"icon": "chart", "title": "Media Launchpad", "sub": "$0 – $10K / month", "at": round(10.76 - a, 2), "bar": 0.12, "bar_at": round(12.83 - a, 2)},
                    {"icon": "star", "title": "Media Pro", "sub": "$10K – $50K / month", "at": round(15.70 - a, 2), "bar": 0.4, "bar_at": round(17.76 - a, 2), "hot": True}]})
# số chạy: Media Mastery tới $10M
a, b = 21.30, 28.25
M.append({"id": "mg_mastery", "kind": "m_number", "start": F(a), "end": F(b), "bgv": "navy", "accent": ACC,
          "title": "Media Mastery", "value_to": 10, "prefix": "$", "unit": "M / month", "locale": "en",
          "sub": "from $50K a month", "hit_at": round(26.80 - a, 2), "label": "03 // MASTERY"})
# ô ngang: tiêu chuẩn tuyển
a, b = 32.30, 37.62
L.append({"kind": "pip", "shape": "landscape", "start": F(a), "end": F(b), "bg": "navy_beam"})
M.append({"id": "pip_best", "kind": "pip_cards", "start": F(a), "end": F(b) - 12, "pip": "landscape", "accent": ACC,
          "side": {"lead": "we look for", "name": "The best"},
          "cards": [{"icon": "star", "title": "Only the best", "sub": "the best and only the best", "at": round(34.40 - a, 2)},
                    {"icon": "money", "title": "We pay the best", "sub": "more than willing", "at": round(36.80 - a, 2), "hot": True}]})
# ô dọc góc trái: lời nhắn đối thủ
a, b = 38.85, 43.60
L.append({"kind": "pip", "shape": "portrait", "corner": "tl", "start": F(a), "end": F(b), "bg": "beam"})
M.append({"id": "pip_rivals", "kind": "pip_cards", "start": F(a), "end": F(b) - 12, "pip": "portrait", "accent": ACC,
          "side": {"kick": "ONE LAST THING", "lead": "to my", "name": "Rivals"},
          "cards": [{"icon": "people", "title": "Content coach", "at": round(40.30 - a, 2)},
                    {"icon": "shield", "title": "Agency owner", "at": round(41.86 - a, 2)},
                    {"icon": "eye", "title": "Watching right now", "at": round(42.76 - a, 2), "hot": True}]})
pl.layouts, pl.mg2 = L, M
pl.notes = ["Theo mẫu talking head đã duyệt: ô chữ nhật + thẻ pip, m_nodes / m_number, chữ 2 tầng, zoom theo từ nhấn.", "accent:blue"]
c.project.plan = pl
c.project.renders = []
c.save()
print("ok", pl.duration_frames / 30)
