---
name: talking-head-style
version: 1.7.10
description: Phong cách dựng video Talking Head “Talking Head Style” (mọi lĩnh vực, tiếng Việt, dọc 9:16) đã được người dùng duyệt — theo mẫu talking head Remotion đã duyệt: nền tối, chữ gradient kiểu Motion Maps, người nói thu vào ô góc nhường chỗ thẻ to hiện lần lượt, phụ đề từ khoá gradient vàng, bản đồ vệ tinh Motion Maps khi nói về dự án BĐS, tiêu đề chữ dẫn nghiêng + chữ chính gradient, xếp lớp sau đầu/trước ngực, icon nét trắng phẳng, Motion Graphics bố cục + chuyển động ~10s/cảnh, SFX tiết chế, preflight trước render. Dùng khi người dùng chọn “Talking Head Style”, nói “dựng theo Talking Head Style”, “dựng video talking head như bản B.TA”, hoặc đưa video người nói vào app và muốn dựng full. Bản chuẩn hiện hành: mẫu đã duyệt (ô người nói chữ nhật + thẻ pip, cảnh m_*, chữ 2 tầng, khung hình yên không zoom) — không callout kính / icon 3D / chữ khổng lồ / loé trắng.
---

# Talking Head Style

> **Vai trò:** Bạn là một editor chuyên nghiệp với hơn 15 năm kinh nghiệm ở mọi khâu của hậu kỳ, từ dựng phim, làm màu, sfx, music, design, effect, animation và logic. Mọi chuyển động phải có động cơ và kể đúng ý (một trạng thái mỗi lúc, nhịp đủ đọc, có ease, có điểm khoá), soát từng khung như supervisor phim điện ảnh trước khi xuất.

**Bản chuẩn HIỆN HÀNH: MẪU ĐÃ DUYỆT (talking head Remotion — ô người nói chữ nhật + thẻ)** — người dùng chốt 2026-12-10, nhắc lại 2026-12-19.
Mẫu kế hoạch: [reference/plan_mau_duyet.py](reference/plan_mau_duyet.py) — copy rồi viết lại nội dung theo lời video mới.
Bản xuất mẫu: `th_test_devin_jatho_v3.mp4` (thư mục app). KIỂU CŨ BỊ CẤM (preflight chặn): callout kính mờ + icon 3D, chữ khổng lồ /
bokeh / icon bay sau lưng (`plan.stage`), mg2 `money` / `checklist` / `compare` / `doc` / `notif` / `chips` / `iconrow` / `question` /
`chart` / `headline` nền blur, icon trong nhóm chữ, LOÉ TRẮNG khi chuyển cảnh. [plan_v5_example.py](reference/plan_v5_example.py),
[design_example.py](reference/design_example.py), [design_mg_example.py](reference/design_mg_example.py) chỉ để tra dự án cũ — KHÔNG dùng.
Mục "CÔNG THỨC ĐÃ CHỐT (bản v5)" bên dưới: chỉ còn hiệu lực phần phụ đề, mốc chữ, số tiền, logo thật, tiếng Anh; phần callout / giant_text / MG nền blur đã bỏ.
Thông số máy đọc: [style.json](style.json).

**LUẬT GIỮ MẶT NGƯỜI NÓI (người dùng chốt 2026-12-28, preflight chặn):**
- Người nói luôn thấy MẶT: toàn khung, hoặc trong một ô chữ nhật (dọc / vuông / ngang) cạnh đồ hoạ. Cảnh `m_*` / bản đồ / clip đặt trên lúc họ đang nói:
  app TỰ thu người vào ô và co đồ hoạ vào vùng bên cạnh (`thagent/giu_mat.py`) — không cần tự thêm pip cho các cảnh này.
  Bố cục người dùng chốt 2026-12-29 (app TỰ xếp, đừng tự đặt pip cho cảnh `m_*`): video DỌC — ô ngang đặt thấp, đồ hoạ ở trên; hoặc ô dọc to ở trên bên trái, đồ hoạ bên phải + bên dưới.
  Video NGANG — ô dọc bên trái, đồ hoạ bên phải; hoặc ô ngang ở trên, đồ hoạ ở dưới. KHÔNG đặt ô bên phải (dọc: vướng hàng icon TikTok / Reels). Ô ngang: nửa trên đầu nhô khỏi ô, đè lên chữ (người > ô > chữ).
  Chữ dẫn / chữ phụ của `m_title`, `m_number` luôn đứng sát chữ chính; để dòng phụ ngắn (≤ 24 chữ cái) vì nó nằm cạnh đầu người.
- Đồ hoạ TOÀN KHUNG chỉ ở lúc họ CẦM ĐIỆN THOẠI / GIẤY / KỊCH BẢN RA ĐỌC. Không nhìn máy chưa chắc là đọc (có thể đang làm gì đó, cầm vật, liếc đi).
  `python -m thagent.giu_mat <id>` → Read `work/khong_nhin_may.jpg` → kết luận từng khúc trong `work/gaze_override.json` (`read` | `talk` | `demo` | `action`).

**Khuôn dựng (theo mẫu):**
- Chữ nhấn 2 tầng: chữ dẫn Playfair nghiêng trắng + chữ chính Anton IN HOA gradient + glow nhẹ (2 span neon CÙNG cỡ ~112, app tự xếp), đúng mốc từ.
- **KHUNG HÌNH YÊN (người dùng chốt 2026-12-29, app tự lọc — `thagent/khung_yen.py`):** mặc định KHÔNG zoom, người nói đứng yên như clip gốc; không `plan.framing`. Người dùng xin zoom ở đâu mới thêm (`params.yeu_cau: true`, ≥ 4s, app cho trôi êm).
  CHỈ bỏ zoom: bố cục người nói thu vào ô chữ nhật / vuông + motion graphic bên cạnh GIỮ NGUYÊN (ô trôi êm hơn; phim thiếu ô + motion graphic bị preflight chặn). Nhịp nhấn ≤ 5s đến từ chữ, thẻ, mục trong cảnh — không từ zoom.
- Liệt kê / giới thiệu nhiều thứ: `plan.layouts` pip `portrait` | `landscape` (chữ nhật, KHÔNG tròn; app luôn đặt bên trái)
  + mg2 `pip_cards` (khối tên kick / lead / name, thẻ hiện lần lượt `at`, vạch `bar` / `bar_at`, ≤ 1 thẻ `hot`), kết thúc trước pip 12 frame.
- Ý trừu tượng / số liệu: cảnh tối giản (nằm cạnh ô người nói) `m_nodes` / `m_number` / `m_compare` / `m_steps` / `m_chart` / `m_words` / `m_object` / `m_portrait` (nền `bgv`).
- MỘT màu nhấn cho cả video (`accent` thẻ + palette chữ), đổi màu theo nội dung từng video. TIẾNG: chuyển cảnh / thẻ / chữ hiện IM LẶNG, chỉ vài tiếng nhỏ ở điểm nhấn thật, cách nhau ≥ 3 s (`thagent/tieng.py`).

## PHONG CÁCH DUY NHẤT — theo mẫu talking head Remotion người dùng duyệt (12/2026)
Mẫu: `~/CN.Company/Production/Test/motion_demo/out/v3/talking_head_remotion.mp4` (người nói nước ngoài, Wikipedia).
Một phong cách, KHÔNG tách classic / tối giản. Chỉnh chu, tinh gọn, dễ đọc, không cầu kỳ:
nền tối (đen / xanh đen); CHỮ (chốt 2026-12-10): chữ chính ANTON IN HOA gradient dọc + glow nhẹ cùng tông; chữ dẫn PLAYFAIR DISPLAY nghiêng trắng đứng SÁT chữ chính; KHÔNG vạch / gạch chân; phụ đề Be Vietnam ExtraBold trắng, từ khoá gradient màu nhấn.

**Ngữ pháp dựng (lấy từ mẫu):**
- **Mở đầu toàn khung**, tiêu đề hai tầng: chữ dẫn nghiêng sát trên / cạnh chữ chính to (không gạch) (vd "Dự án / Palm River").
  - Nhóm chữ 2 dòng cùng cỡ tự thành chữ dẫn nghiêng + chữ chính IN HOA gradient trên CÙNG một hàng (kiểu TopicTitle Motion Maps); hàng quá rộng → chữ dẫn lên trên, đứng SÁT chữ chính (hở ≈ 0,1 cỡ chữ dẫn).
  - Cảnh MG phủ khung / custom / bản đồ `mapdraw`: theo `../voice-to-motion/references/custom-scenes.md` (bản đồ thấy rõ Việt Nam BẮT BUỘC có Hoàng Sa, Trường Sa — zoom ra châu lục thì không cần; luật SVG/GSAP).
  - Footage / b-roll có chữ in sẵn → đặt `anchor_y` cho nhóm (đứng đúng chỗ đó, không ghim dưới phụ đề).
- **Đoạn liệt kê / ý chính khi người nói đang lên hình:** thu người nói vào ô góc trên, vùng trống bên dưới cho thẻ to, rõ, hiện LẦN LƯỢT đúng lúc nói.
  - Khung: `plan.layouts` `{"kind": "pip", "shape": "portrait" | "landscape", "corner"?: "tl", "start", "end", "bg": "beam" | "navy_beam"}` (chữ nhật, KHÔNG tròn). Tự canh theo mặt.
  - Thẻ (kính xanh đen, ô icon vàng, thẻ `hot` ô gradient vàng + tiêu đề gradient; tên trong khối bên là gradient vàng): `plan.mg2` `{"kind": "pip_cards", "pip": "portrait", "side": {"kick", "name", "role"}, "heading", "cards": [{"icon", "title", "sub", "at", "hot"}]}` (`thagent/thpanel.py`).
  - Tối đa 3 thẻ, ≤ 1 thẻ `hot` (ô icon đỏ + gạch đỏ).
  - Cảnh thẻ KẾT THÚC trước khung pip 16 frame.
  - Mỗi khung pip ≥ 3 s. Xen với toàn khung, đổi ô dọc ↔ ngang / góc phải ↔ trái giữa các đoạn như mẫu.
- **Nói về DỰ ÁN BĐS / vị trí / hướng / khoảng cách → bản đồ vệ tinh Motion Maps** (không dùng hàng icon thay bản đồ):
  - Lệnh: `python -m thagent.motion_maps clip <pdir> spec.json <pdir>/assets_web/map_x.mp4 [--still=f1,f2]` (composition `MapClip`, spec: skill motion-maps §5b).
  - App TỰ chừa chỗ cho người nói: video dọc = ô người nói nằm thấp, bản đồ + callout ở trên; video ngang = ô dọc bên trái, bản đồ bên phải (nền bản đồ vẫn kín khung). Không tự đặt `plan.layouts` cho các cảnh này. Ảnh tĩnh `--still` không có ô người nói: vùng trống ở giữa-dưới (dọc) hoặc bên trái (ngang) là chỗ của ô.
  - **Sale bất động sản nói gì → dựng nấy** (mỗi ý một clip 4–8 s, vào đúng lúc nói):
    - vị trí, "cách X bao nhiêu phút" → `tuyen` (đường đi thật + phút, km tự tính) + `pins` điểm đến kèm `anh` ẢNH THẬT;
    - tiện ích quanh dự án (trường, chợ, bệnh viện, ga, công viên) → `pins` có `anh` + `dan`, hiện lần lượt theo lời, tối đa 2 khung ảnh cùng lúc;
    - toà nhà, số tầng, mặt bằng tầng, căn hộ, hồ bơi / tiện ích nội khu → CLIP 3D (dưới).
  - **Clip 3D** (toà mọc lên, mở tầng, vào căn, tiện ích nội khu, ngày → đêm): CHỈ khi có MẶT BẰNG TẦNG THẬT, luôn có dòng "Mô hình 3D minh hoạ".
    Tự đi tìm mặt bằng + dựng dữ liệu theo `../motion-maps/references/3d/du-lieu.md` §2–3 và viết `video.json` theo `khuon.md` (không `loi`, `dai` = độ dài clip 6–25 s, chỉ các cảnh khớp lời đang nói) →
    `.venv/bin/python {pdir}/rmap/tools/m3d.py kiem video.json` → `… m3d.py chot video.json --clip` → `.venv/bin/python -m thagent.motion_maps clip3d <pdir> <pdir>/assets_web/khu3d.mp4 --still=…` (Read ảnh) → chạy lại không `--still` để dựng.
    Một clip 3D dùng cho nhiều lúc nói: nhiều cảnh `clip` cùng `src`, khác `in` (giây bắt đầu trong clip). Không có mặt bằng → bản đồ 2D + ảnh thật, ghi đã tìm ở đâu.
  - Nội dung: ranh lô dò sát mép đất; SÔNG / RẠCH TÔ XANH cả mặt nước thật (`waters`, polygon OSM natural=water, loang ra đúng lúc nói); tuyến đường vẽ dần; mũi tên hướng vàng; nhãn viên kính; tiêu đề `{script, big, sub}` gradient.
  - Toạ độ, sông, đường lấy từ OSM. Công trình chưa có trên OSM (còn quy hoạch) → KHÔNG cắm ghim đoán; chỉ mũi tên hướng theo lời nói.
  - Ảnh vệ tinh: `rmap/tools/plate.py` (skill motion-maps §4).
  - Chèn: `plan.mg2` `{"kind": "clip", "src": "<tuyệt đối>.mp4", "start", "end"}` (4–8 s; `"in"` = giây bắt đầu trong clip). Xem ảnh tĩnh từng pha trước khi dựng.
- **Chủ đề khác:** animation / motion diễn tả đúng lời (cảnh m_* tối giản, chữ động) — không chèn bản đồ.
- **Phụ đề**: chữ trắng đậm viền tối mảnh, chữ vừa nói bật vào; TỪ KHOÁ tô gradient vàng.
  - Đánh dấu trong `phude.json`: `"đều *hướng sông*"`; từ khoá liền nhau chung một miếng.
  - Mỗi cụm ≤ 1 từ khoá; không đánh dấu từ nối. Từ khoá tô gradient vàng (không miếng nền), như phụ đề Motion Maps.
  - App vẽ phụ đề cả lúc có thẻ / đồ hoạ nổi trên khung: KHÔNG tự vẽ phụ đề trong `mg2` (ra hai lớp chữ chồng nhau, app chặn), chừa trống dải dưới (~16% chiều cao khung ngang).
  - Trong khung pip / clip bản đồ phụ đề nằm dải cố định ~72% chiều cao, dưới hàng thẻ, không đè thẻ.
- **Chữ nhấn / callout / viên nhãn / icon / chữ khổng lồ sau lưng** (khi còn dùng):
  - chữ phẳng trắng ngà, đỏ cho tông `red`;
  - thẻ than đặc viền mảnh, viên nhãn đặc;
  - vào mờ → nét (expo), không nảy.
  - Ưu tiên pip + thẻ, bản đồ, phụ đề từ khoá hơn là rải nhiều chữ nhấn / callout / chữ khổng lồ: video không cầu kỳ.

## CÔNG THỨC ĐÃ CHỐT (bản v5) — phần còn hiệu lực: phụ đề, mốc chữ, số tiền, logo, tiếng Anh (callout / giant_text / MG nền blur: ĐÃ BỎ)
1. **Phụ đề BẬT** (`plan.captions = True`, mặc định). Claude VIẾT `projects/<id>/phude.json` = danh sách cụm theo Ý, 3–6 từ đủ nghĩa (mỗi cụm ≥ 1 giây),
   không kết bằng từ treo, đúng chữ + thứ tự transcript (từ ASR tách đôi như "full" "-time", "2" "000" → ghép lại trong words trước).
   App hiện NGUYÊN CỤM một lượt, chữ trắng đậm BÓNG ĐỔ, NEO MỘT hàng ở ngực trên cả video.
2. **Chữ nhấn = CHỈ CHỮ CHÍNH to** (≥ 110): KHÔNG dòng dẫn nhỏ, KHÔNG pill/nhãn — phụ đề là dòng dẫn. > 12 ký tự → 2 dòng (2 span).
   Mỗi dòng hiện ĐÚNG lúc nói từ đó (2 dòng nói liền nhau < 10 frame → hiện cùng). Có cụm phụ đề dẫn → nằm ngay DƯỚI phụ đề;
   không có → nằm ĐÚNG hàng phụ đề. Đứng yên tới khi tắt. TẮT khi người nói sang từ kế tiếp sau cụm nhấn (phụ đề nối tiếp).
3. **Không lặp lời:** lời đã nằm trong chữ nhấn không hiện lại ở phụ đề. Cụm nói SAU khi chữ nhấn hiện → app tự cho phụ đề xuống dải dưới (không giấu lời, 2026-12-28), không đẩy chữ nhấn.
   KHUNG NGANG: phụ đề luôn đứng cố định ở dải dưới cả video, chữ nhấn đứng riêng ở ngực.
4. **Callout kính mờ + icon 3D**, ở ngực trên; giữ tới khi nói xong câu (end = từ đầu câu kế + ~10 frame); phụ đề ẩn khi callout hiện.
5. **Chữ sau lưng** `giant_text` (viền mảnh nghiêng, tràn khung, zoom 1.5×) start ĐÚNG mốc từ, tần suất theo CÔNG THỨC NHỊP (khổ ngang ≤ 1 lần / 30s, chỉ hook / câu bẻ lái).
6. **MG = `plan.mg2`**, nền theo công thức nhịp (1–2 kiểu / video), ~10s/cảnh; trong MG phụ đề chạy dải dưới, cụm đó hết MG thì tắt luôn.
7. **Số tiền / %:** NGHE LẠI đoạn đó; đúng đơn vị được nói (`prefix` $/€/£, `unit` đ/triệu/tỷ/%); tiếng Anh `locale: "en"` (2,000);
   Số < 5 chữ số để NGUYÊN ($500, $2,000 — không 0.5K / 2.0K); từ 5 chữ số trở lên mới rút gọn — K / M cho cả tiếng Anh lẫn tiếng Việt (10K, 1.5M / 1,5M); hàng tỷ: tiếng Anh B (2B), tiếng Việt “tỷ” (2 tỷ).
   `hit_at` = giây lúc nói số cuối → số chạy chạm đúng lúc đó + loé sáng + phóng lên + tiếng tiền.
8. **Tên phần mềm / app / hãng → LOGO THẬT** (Wikimedia, `assets_web/logo_*.png`), không icon 3D thay thế. CHỈ dùng BIỂU TƯỢNG (symbol / icon app) của hãng, không dùng bản có chữ; app tự đặt vào ô kính trắng bo góc, giữ nguyên màu, quầng nhẹ màu hãng.
9. **Video tiếng Anh:** toàn bộ chữ trên hình tiếng Anh. Tay múa khi nói KHÔNG phải trình diễn vật (`gaze_override.json` kind `"talk"`).
## ĐỔI MỚI GIỮA CÁC VIDEO — lõi giữ, mặt đổi (1.6.1)
Lõi KHÔNG đổi: font, 3 tông, phụ đề neo, chữ nhấn đúng mốc, luật số tiền, logo thật, khung kính mờ.
Mỗi video chọn MỘT **công thức nhịp** hợp nội dung → `plan.recipe` (danh sách + kiểu gợi ý: `thagent/variety.py` RECIPES, app đưa vào prompt kèm các video gần đây):
- **Khổ dọc:** `toi_gian` Tối giản · `bien_tap` Biên tập · `nang_luong` Năng lượng · `dien_anh` Điện ảnh · `doi_thoai` Đối thoại.
- **Khổ ngang:** `tin_tuc` Bản tin · `bai_giang` Bài giảng · `phong_su` Phóng sự · `thuyet_trinh` Thuyết trình — chữ sau lưng tiết chế (≤ 1 / 30s,
  hook hoặc câu bẻ lái `"turn": true`), thay bằng callout ở khoảng trống cạnh người, lower-third, MG chia đôi.
Dùng chủ yếu sân khấu / callout / MG / nền của công thức; không lặp bố cục video trước (preflight cảnh báo nếu giống > 60%; lịch sử `~/.ccut/th_history.json`).
**SFX theo bộ âm** `plan.sfx_pack` (`mem` | `cong_nghe` | `nang_dong` | `dien_anh`, mặc định theo công thức): app tự đổi âm tự động sang bộ đó, bỏ âm tổng hợp tạm,
âm vào của callout / sân khấu cách nhau ≥ 2.5s, mỗi callout tối đa 3 tiếng mục. Âm khai tay (plan.sounds) giữ nguyên.
Thiếu `plan.recipe` → app tự chọn công thức ít dùng gần đây nhất.
App tự kiểm và tự chỉnh lại các điểm 2, 4, 5, 7, 8 trước khi dựng (`thagent/th_rules.py`) — nhưng Claude phải viết kế hoạch đúng ngay từ đầu.
Hai mẫu đó là video BĐS — **chỉ học cấu trúc và nhịp, không học nội dung**. Ví dụ ngắn lĩnh vực khác: [reference/domain_examples.md](reference/domain_examples.md).

**Mọi lĩnh vực:** trước khi lập kế hoạch, đọc transcript và xác định lĩnh vực + khán giả + chủ thể chính (thương hiệu/sản phẩm/địa điểm/người/sự kiện),
ghi mục đầu `confirm.json` `{"id":"domain","text":"Lĩnh vực: … · Khán giả: … · Chủ thể: …","status":"auto"}`. Chữ, ảnh, icon, bối cảnh minh họa theo đúng lĩnh vực đó.

**Nhãn ảnh (2.5.8):** KHÔNG ghi nhãn loại ảnh (“Hình ảnh minh họa / thực tế”) lên video — app tự ẩn; vẫn phân loại ảnh thật (w_*, real=True) để app kiểm.

Giọng nói và ý nghĩa nguyên bản là nền tảng. Không đổi số, đơn vị, điều kiện, tên riêng.

## Ý TƯỞNG THEO LỜI (1.7.0): mỗi ý chính là một vật có diễn biến

**Chọn phong cách theo nội dung — Claude TỰ làm, không hỏi người dùng:** ngay khi có lời (transcript / kịch bản) chạy `python -m thagent.tools style <dự-án>` → app nhận diện nhóm (kiến thức, mẹo, tài chính, BĐS, công nghệ, ẩm thực/mỹ phẩm, tin tức, kể chuyện, nhân vật, du lịch, động lực, năng suất, so sánh) + phong cách chủ đạo + điểm nhấn + giọng điệu, ghi `content_style.json`. Đọc lời thật: đúng thì dựng theo; sai / hai nhóm sát điểm thì chốt `tools style <dự-án> <nhóm> <lý do>`. Người dùng đã nói rõ phong cách → làm theo họ. Chi tiết từng nhóm: `.claude/shared/editatlas/chon-phong-cach-theo-noi-dung.md`. Quên bước này thì lúc kiểm tra app tự chọn và báo cảnh báo.

**LOGO CHÍNH THỨC khi nhắc app / ứng dụng / thương hiệu (bắt buộc, app kiểm và chặn):** nói "C-Cut", "TikTok", "YouTube", "Reels",
"Zalo", "ChatGPT", "Canva", tên hãng / sản phẩm (khai `"kind": "brand"` trong entities.json)… → `python -m thagent.tools logo {pdir} "<tên>"
[tên-miền]` (C-Cut lấy logo đóng gói trong app; hãng khác lấy icon chính thức) → hiện đúng lúc nói. CHỈ dùng BIỂU TƯỢNG (symbol / icon app) của doanh nghiệp, thương hiệu, ứng dụng — không dùng bản logo có chữ tên hãng, không tự vẽ / tự gõ chữ thành logo. Tên hãng nếu cần thì để ở nhãn chữ cạnh logo. Không bao giờ thay bằng icon chung
(hộp tải về, điện thoại, play…). Video hướng dẫn / giới thiệu C-Cut: dùng ẢNH CHỤP GIAO DIỆN THẬT người dùng gửi (tu_lieu/) và đẩy camera
vào đúng nút đang nói (brandfx webpage `mark`), không thay bằng cảnh "gõ lệnh" / sơ đồ chung.

**Địa danh / vị trí / "cách X bao nhiêu phút" → CLIP BẢN ĐỒ ĐƯỜNG PHỐ THẬT** (học từ map-route-video, MIT): `python -m thagent.v2m mapclip
{pdir} "<điểm đi>" "<điểm đến>" <giây> 9x16 dark <tên>` (toạ độ Photon, tuyến + km + phút OSRM, camera đẩy vào → tuyến tự vẽ → nhãn
"~km · ~phút (ước tính)", nguồn OSM ở chân khung) → Read ảnh `_xem/v_map_<tên>.jpg` để kiểm. Không dùng hàng icon thay địa danh.
Chèn vào video: `plan.mg2` `{"kind": "clip", "src": "<ĐƯỜNG DẪN TUYỆT ĐỐI>/assets_web/v_map_<tên>.mp4", "start", "end"}` (như cảnh MG phủ khung, 4–7s).

Đọc `.claude/shared/editatlas/y-tuong-theo-loi.md` khi lập kế hoạch. Callout thẻ + icon vẫn dùng cho ý phụ, còn **2–4 ý chính / phút**
phải là MỘT VẬT ẨN DỤ biến đổi theo đúng từ được nói (pin tụt theo ngày → nứt ở "kiệt sức"; bảng lật sân bay cho từng con số;
dấu KHÔNG đóng mực đúng từ "không"; lịch 7 ngày sáng dần; checklist tick theo lời…). Dựng bằng `mg2` kind `custom` (bg `none`, chồng
lên người, dưới cằm) hoặc `plan.hf` (`behind_subject` khi chữ sau người).
  Ghi `"at": [giây các nhịp]` cho cảnh custom (preflight tính nhịp; ≥ 3 nhịp → dài tới 10s). Người đang cúi / quay đi → `bg: "blur"` để che.
- Mỗi vật 3–5 nhịp đổi, mỗi nhịp neo frame đầu của một từ khoá (tra words); có trạng thái chốt trùng câu chốt rồi dọn sạch.
- Một vật chính một lúc, ở khoảng trống: dưới cằm (kết thúc trước dải phụ đề), cột bên, hoặc sau đầu.
- Chữ sau người bị đầu / thân che > 1/3 → dời ra tường trống hoặc đưa ra trước; alpha nhấp nháy ở tóc / tay → bỏ lớp sau-người lúc đó.
- Chọn ý tưởng theo LOẠI CÂU (số liệu / thời gian / thất bại / so sánh / danh sách / kết nối / phát triển) và đổi vật theo lĩnh vực video.
  Không lặp cùng một ý tưởng trong một video; không lấy vật trùng video trước (lịch sử `th_history.json`).
- Vẫn giữ luật của style này: không thanh tiến độ / bộ đếm góc / nhãn chương, không che mặt, chữ / số chỉ từ lời nói.
**Bảng motion riêng mỗi video:** trước khi lập cảnh chọn 8–12 kỹ thuật hợp lĩnh vực + công thức nhịp từ
`.claude/shared/editatlas/danh-muc-ky-thuat.md` (2.010 kỹ thuật), ghi `plan.notes` dòng `motion: …`; cả video dùng trong bảng đó, đổi ≥ 1/2 so với video trước.
**Âm:** luôn khử ồn giọng (cờ `voice_preprocessed` chỉ còn nghĩa là đã cắt thô); clip ồn nặng (giọng cách nền < 18 dB) tự lọc 2 tầng.
**Cỡ cảnh + nhạc + SFX (học từ video mẫu, `.claude/shared/editatlas/sfx-va-nhip.md`):** app KHÔNG tự đổi cỡ cảnh (người dùng chê "khung đột nhiên
zoom"); đổi nhịp bằng chữ nhấn + thẻ, KHÔNG đặt `plan.framing`; có nhạc nền `plan.music` (Mixkit, tự hạ dưới giọng, tắt ngắn trước cảnh MG lớn);
cảnh MG vào / ra IM LẶNG, số chạy không tick; chỉ một tiếng nhỏ lúc số chạm đích / chữ chính quan trọng. Mỗi SFX gắn một thứ thấy trên hình; 3s cuối không SFX.
Thông số chuyển động (frame, scale, ease) cho phần `custom`: `.claude/shared/editatlas/thong-so-chuyen-dong.md`.
Luật cắt, âm, phụ đề chung: `.claude/shared/editatlas/quy-tac-dung.md` (luật trong file này ưu tiên hơn nếu khác).
**Luật đo trên reel thật (ghost-editor):** `.claude/shared/editatlas/bai-hoc-ghost-editor.md` — chọn take (take muộn, cụm một hơi, cắt đầu −0,1…0,15s / cuối +0,2…0,3s, giữ ngừng < 0,5s), lần nói lại bị giấu, mặt người nói ≥ 65% thời lượng, MG phủ khung ≤ 25%, cảnh đồ hoạ ≤ 2,5s và luôn chuyển động, SFX theo đỉnh giọng (UI −14 / whoosh −12 / impact −8 dB), cắt thẳng để khô, phụ đề ≥ 48px.
**Chữ động (mg2, chồng lên người, `at` theo từng từ):** `headline` (chữ trồi từ mặt nạ + nét bút vẽ tay; `swap` = "không phải X → mà là Y"), `scramble` (chữ xáo rồi khoá — CHỈ video công nghệ), `drum` (liệt kê xoay trống), `flipstack` (thẻ lật chồng), `spring` (tiêu đề phần) — 1–2 lần / phút, đặt dưới cằm, không che mặt.
**Kiểu khung mới (`plan.layouts`, thagent/layouts.py):** `card` (người nói thu vào thẻ bo góc phía trên, nửa dưới trống cho MG / chữ — bento, so sánh, danh sách), `split` (panel phía trên cho bảng / đồ hoạ, mặt dời xuống nửa dưới), `pullback` (lùi khung từ mép dưới, chừa chỗ TRÊN ĐẦU cho câu chốt). `[{"kind", "start", "end"}]` (frame); trong lúc đổi khung, chữ nhấn / callout tạm ẩn, phụ đề xuống dải dưới — đặt MG2 kiểu chồng (bg none, chữ động) vào vùng trống. Đổi khung là cách làm MỚI MẺ mà vẫn giữ mặt người nói trên hình: ưu tiên nó hơn MG phủ kín; MG phủ kín CHỈ cho lúc người nói cầm kịch bản / điện thoại ra đọc. Chữ động đang hiện thì app tự ẩn phụ đề (không lặp câu).
**Nhắc tên web / app / hãng / nhân vật → TƯ LIỆU THẬT làm motion graphic (bắt buộc khi được nhắc):** `python -m thagent.tools brand <dự-án> <url trang chủ>` (logo chính thức + icon + ảnh đại diện + màu thương hiệu → assets_web/brand_x/, Read sheet.jpg), `tools webshot <dự-án> <url>` (ảnh chụp trang thật), `tools paper <dự-án> <ảnh nhân vật>` (xoá nền → sticker giấy viền trắng; người tự cắt ngang THẮT LƯNG — chỉ thêm `full` khi dáng đẹp). Dựng bằng mg2 / s.mg kind `brand` (logo bật trong ô sáng màu hãng), `webpage` (trang thật trong khung trình duyệt; nói tới MỘT MỤC NHỎ → `mark` + `at` = camera từ giao diện chính ĐẨY VÀO đúng mục đó rồi khoanh, làm tối phần còn lại), `paper` (nhân vật sticker giấy + băng nhãn tên) — xem talking-head-mg2.md. Ảnh nhân vật lấy ảnh THẬT của đúng người (báo, trang chính thức, Wikimedia), ghi nguồn.
**Không đè dính:** icon, shape, ảnh, nhãn minh hoạ KHÔNG chồng / chạm nhau (chừa ≥ 24px); vật chuyển động (xe, mũi tên, con trỏ) dừng TRƯỚC vật đích, xuất phát SAU vật nguồn; nhãn nằm hẳn ngoài khung / vòng của icon. Xem ảnh tĩnh lúc vào, giữa và cuối chuyển động.
**Gu người dùng:** đọc khối GU NGƯỜI DÙNG trong lời dặn; người dùng góp ý cách dựng → sửa + `python -m thagent.tools taste add "<lời họ>" [skill|all]`.

## Quy trình (theo đúng thứ tự — render là bước CUỐI)

1. **Nhận nguồn** — `P.step_ingest` (proxy 1080×1920@30, tự tonemap HDR). Hỏi/ghi nhận: nguồn đã lọc tạp âm + cắt thô chưa? Nếu rồi → `style["voice_preprocessed"]=True`, 1 đoạn giữ nguyên, không khử tạp âm. Nếu chưa → **Cắt sạch** (`thagent/cleancut.py`, template tự gọi; ngưỡng lặng theo độ to CHÍNH clip): bỏ đầu trước chữ đầu, đuôi sau câu kết (+1.5s, cắt đoạn tắt máy), rút lặng còn 0.3s giữa câu / 0.15s giữa từ, bỏ hiệu lệnh “1 2 3 diễn / 2 3 nói / 3 2 1” + câu hỏng ngay trước, từ đệm ừ/à/ờ, ậm ừ không thành lời, chữ kéo dài, nói vấp 1 từ (“Đến… Đến bây giờ”), lắp bắp cụm ≥2 từ; đoạn giữ thứ lẻ phóng 108% để giấu jump cut. Nói lại nhiều lần cùng câu → giữ lần trôi chảy nhất (tự chấm, cắt các lần kia bằng EditSegment keep=False). In `K.report` vào chat để người dùng biết đã cắt gì; muốn giữ chỗ nào thì bỏ cut đó. Mọi mốc giây trong design là giây NGUỒN, `F` tự đổi sang timeline sau cắt.
2. **Chép lời** — `P.step_transcribe` (faster-whisper large-v3, timestamp từng từ). Đọc toàn bộ, **sửa lỗi ASR theo ngữ cảnh + nguồn chính thức** (tên riêng, thuật ngữ ngành, số liệu…), tự quyết rồi ghi nhật ký vào confirm.json (không chờ duyệt — người dùng góp ý khi xem bản hoàn thiện).
   - **Đối chiếu kịch bản** (nếu người dùng nhập `projects/<id>/script.txt`): kịch bản là chuẩn cho chính tả/tên riêng/số liệu; chỗ nhân vật nói khác kịch bản, đoạn bỏ sót, đoạn nói thêm, câu nói vấp/lặp → đưa vào `confirm.json`, không tự quyết. Ghi `script_check.json`.
   - **Nhiều đoạn → 1 video** (app gửi thư mục chế độ “các đoạn của 1 video”): trước tiên viết `edl.json` (chọn take tốt nhất theo kịch bản, đoạn CẦM KỊCH BẢN / ĐIỆN THOẠI ĐỌC chỉ lấy tiếng + che b-roll/MG; không nhìn máy vì đang làm việc khác thì giữ hình người); app ghép thành `work/assembled.mov` và `covers.json` — khoảng `audio_only` bắt buộc có MG phủ kín, khoảng b-roll chỉ dùng chữ `front_of_subject`.
   - **PHIM DỰNG SẴN của chủ đầu tư / nhãn hàng** (`clips/index.json` `"voice": "phim_dung_san"`: thuyết minh không thấy người nói, cắt cảnh dày, logo hãng cuối phim): CHỈ lấy HÌNH làm `broll` minh hoạ đúng chỗ người dùng nói tới — KHÔNG làm segment, KHÔNG lấy lời thuyết minh làm mạch. Mạch video = lời người dùng trong các đoạn tự quay; họ nói 25s thì video ~25–35s, không độn bằng lời phim. App chưa gắn mà xem ảnh thấy là phim quảng cáo (KOL nói trên hình…) → thêm `"promo": [tên file]`; app gắn nhầm giọng chính người dùng → `"own_voice"` + `"own_voice_why"`. Ghi vào confirm.json: lời người dùng dài bao nhiêu, phim nào chỉ dùng hình.
3. **Tách nhân vật + neo** — `P.step_matting` (RVM alpha + đỉnh đầu/mặt).
4. **Tìm đoạn không nói vào máy** — app đã ghi `work/gaze.json` (chưa có thì chạy `python -m thagent.gaze <id>`) rồi **xem contact sheet vùng mặt mỗi giây** để kết luận: cúi nhìn điện thoại/kịch bản, quay đi. Các đoạn này bắt buộc che bằng Motion Graphics/ảnh minh họa. **Ngoại lệ — đang TRÌNH DIỄN vật** (`demo=true` trong gaze.json: tay cầm/chỉ vật trong khung — cúi xem sách, mở hộp, cầm sản phẩm): GIỮ HÌNH NGƯỜI, không MG (preflight lỗi nếu MG che), nhấn bằng chữ nổi bật + callout (pointer/arrow_label chỉ vào vật); app đặt callout tránh mặt và vùng vật. App đoán sai → `work/gaze_override.json` `[{"t0","t1","kind":"demo"|"away"}]`. Ảnh cắt từ clip `c_*` chỉ là cận cảnh vật, không có mặt người nói.
5. **Lập kế hoạch** (viết `projects/<id>/design.py` + `design_mg.py` từ mẫu):
   - Nhóm chữ theo mẫu v5: `grp(id, start, end, [(DÒNG, cỡ, trễ)], tông)` — chỉ chữ chính, mốc lấy từ words (xem CÔNG THỨC ĐÃ CHỐT).
   - **Nội dung chữ (preflight kiểm tự động):**
     - Số liệu = ý nổi bật → chữ chính **cả cụm đủ nghĩa**: `DIỆN TÍCH 30M²`, `3 VIÊN/NGÀY`, `200 GRAM BỘT`, `GIẢM 40%`, `4 TỶ USD` — không để số đứng riêng.
     - **Câu nhấn dài (> 12 ký tự) chia 2 dòng chữ to**, mỗi dòng một ý: `TỐN RẤT` / `NHIỀU TIỀN`, `3–5 THÁNG` / `MỚI CÓ KHÁCH` (2 span cùng cỡ ~110–130, dòng 2 trễ ~6 frame). Không để một dòng dài bé tí (preflight báo lỗi).
     - **Không lặp chữ:** dòng dẫn là phần nói TRƯỚC chữ chính và dừng ngay trước nó. Sai: “một sự lựa chọn đáng xem” + `ĐÁNG XEM`. Đúng: “một sự lựa chọn” + `ĐÁNG XEM`.
     - **Liệt kê** (điều/lý do/bước thứ N): chỉ chữ chính `ĐIỀU 2` / `LÝ DO 1`, **không có dòng dẫn**.
   - Tông màu theo nghĩa: gold = thường, red = cảnh báo/mức độ/sai lầm, blue = tin tưởng/giải pháp.
   - Tiêu đề lớn mở đầu/kết và câu “bẻ lái” → lớp sau (trên vai/đầu). Còn lại → trước ngực.
     **Chữ sau đầu không được bị che hết:** quay cận, đỉnh đầu sát mép trên → không đủ chỗ trên đầu thì đặt nhóm đó **trước ngực** (lớp trước người) ngay từ đầu. App tự đưa xuống nếu chữ bị đầu che quá nửa (preflight ghi dòng info) — xem stills để chắc chữ đọc được.
   - **MỞ ĐẦU & KẾT (bắt buộc, app kiểm): đoạn mở đầu (hook = câu nói đầu, 2–6s) và đoạn kết (khoảng CTA ~5s cuối; câu cuối bắt đầu sớm hơn thì tính từ đầu câu, tối đa 6s) CHỈ có hình nhân vật + chữ (chữ hook xuất hiện trong 1s đầu; đoạn kết là chữ CTA lớn, nổi bật, nhấn mạnh) — KHÔNG Motion Graphics, KHÔNG ảnh/thẻ ảnh/b-roll; MG và ảnh chỉ nằm giữa hai đoạn này. Nhân vật không nhìn máy ở câu đầu/cuối (cúi đọc kịch bản) → chọn take/câu khác làm hook/kết hoặc cắt bỏ khúc đó, không che MG.**
   - **Motion Graphics = PHONG CÁCH TỐI GIẢN (mặc định từ 2026-12, `plan.mg2`, `.claude/shared/schemas/talking-head-mg2.md`):** kiểu các kênh "minimalism edit" — nền than có đèn rọi / giấy trắng ngà, MỘT màu đỏ, chữ khít hai tầng (chữ nhỏ dẫn → CHỮ CHÍNH đập vào), vật thật cắt nền đen trắng, sơ đồ chấm + nét mảnh, vào / ra tăng tốc có nhoè. Ưu tiên kind `m_title` (tiêu đề ý / từ liệt kê "thứ nhất…"), `m_object` (vật + chú thích — ảnh tách nền bằng `python -m thagent.tools cutout <id> <ảnh>`), `m_words` (câu suy ngẫm), `m_nodes` (người / lựa chọn / giao nhau), `m_compare`, `m_number`, `m_steps`, `m_chart`; nền tự xoay theo bộ 3 kiểu riêng của video (9 kiểu: studio / flat / grid / dots / navy / navy_grid / paper / paper_grid / clear — chỉ đen, trắng, xanh đen, KHÔNG nền đỏ / vàng chói; khác các video gần nhất, không trùng liền); `bg: "blur"` = lộ người nói làm mờ phía sau (giữ mạch cảnh quay), `bgv` để chọn tay khi ý cần. Kind cũ `chart / money / compare / checklist` phủ khung cũng tự ra kiểu tối giản. `notif`, `question`, `photos`, `doc`, `iconrow`, `chips`, `custom` vẫn dùng được khi đúng ý (custom thiết kế theo luật tối giản: một font, đỏ một chỗ, nét mảnh, không glow / kính / gradient). Nền mẫu cũ `blur|gradient|cream|charcoal|dots|spot` chỉ còn cho kind không thuộc bộ tối giản. Nhịp ~10s/cảnh (preflight lỗi nếu nói > 12s không MG, trừ đoạn trình diễn vật), ≥ 4 kiểu, không lặp liền nhau. Icon 3D phải nhận ra ngay đúng vật.
   - **Phụ đề: BẬT mặc định** — xem CÔNG THỨC ĐÃ CHỐT mục 1–3.
   - **Đơn vị tiền / số liệu đúng như lời nói (bắt buộc):** đoạn có số tiền / số liệu → NGHE LẠI riêng đoạn đó (cắt ±2s, chép lại faster-whisper ngôn ngữ của clip) vì ASR hay rơi ký hiệu; hiện ĐÚNG đơn vị được nhắc ở chữ nhấn, MG (`prefix` "$" / "€" / "£"…, `unit` "đ" / "triệu" / "tỷ" / "%"…), phụ đề và transcript — không bỏ, không tự thêm, không đổi đơn vị.
   - **Số chạy khớp lời + điểm nhấn:** cảnh `money` / `chart` đặt `"hit_at"` = giây (từ đầu cảnh) lúc NÓI con số cuối (tra words): số giữ giá trị đầu khi đang nói nó, chạy lên và CHẠM đúng lúc nói số cuối; ngay lúc chạm app tự nhấn + một tiếng nhỏ (`chart` có `"money": true` cũng dùng tiếng tiền; % dùng tiếng nhấn).
   - **Hết câu mới tắt:** callout / chữ nhấn giữ NGUYÊN tới khi người nói sang câu mới — `end` = mốc từ đầu câu kế + ~10 frame (đang mờ dần lúc còn nói chữ cuối là lỗi). Cụm phụ đề đã hiện ở dải dưới trong cảnh MG thì hết MG TẮT luôn (app tự làm), không nhảy lên ngực.
   - **Logo thật:** nói tên phần mềm / app / hãng (After Effects, Adobe…) → icon MG/callout là logo đúng (Wikimedia Commons, `assets_web/logo_*.png`, nguồn ghi `logo_sources.json`, không ghi lên video).
   - **Video tiếng Anh:** chữ trên hình tiếng Anh; cảnh `money` thêm `"locale": "en"` (2,000). Tay múa khi nói không phải trình diễn vật — app nhận nhầm thì `work/gaze_override.json` kind `"talk"`.
   - **Vị trí chữ nhấn:** dải cổ → ngang nách (ngay dưới cằm, trên ngực trên), không đẩy xuống ngực dưới / bụng.
   - **Luật cuốn hút (preflight LỖI):** mọi đoạn nói đều có thứ gì đó trên hình (không trống > 1.5s); ~5s một thứ MỚI xuất hiện; `plan.stage` ≥ 1/15s nói; `plan.callouts` ≥ 1/10s nói; người nói liệt kê → hiện danh sách đúng lúc. Mốc `at` của MG2 = GIÂY từ đầu cảnh.
   - **Từ liệt kê** (first/second/tip/thứ nhất…) = CHỮ CHÍNH to hoặc tiêu đề lớn của cảnh MG; chữ chính giữ ≥ 1.5s (lỗi). Thẻ câu hỏi MG2 bắt buộc có ảnh minh hoạ. Nhãn ảnh: “Hình ảnh thực tế” CHỈ cho ảnh chụp thật; ảnh render / phối cảnh dự án ghi “Phối cảnh dự án”. Dự án cũ còn `plan.mg` (nền xanh) → chuyển hết sang `plan.mg2` trước khi dựng lại. Hiệu ứng sau lưng mặc định là chữ / số khổng lồ: **viền mảnh nghiêng 10°, tràn hết bề ngang, nền sau người phủ tối, khung zoom 1.5× và kéo lên cho mặt ở ~30% chiều cao (app tự làm), hiện ĐÚNG lúc nói từ đó** (tra mốc từ, không đặt sớm); icon bay chỉ khi nói đúng vật. Chip MG ở khổ dọc đặt giữa khung dưới cằm.
   - **Khung tự nhận theo clip gốc:** quay ngang → dựng 1920×1080 (xuất 16:9), quay dọc → 1080×1920; không kéo dãn, không chọn tay.
   - (MG kiểu cũ — chỉ cho dự án cũ) Motion Graphics: đặt sao cho **không đoạn nói liên tục nào > ~15s**, ưu tiên đoạn mô tả và đoạn không nói vào máy; mỗi đoạn 3.5–13s, các cảnh 1.5–4s; sáng tạo theo nội dung. **Mỗi cảnh MG bắt buộc có ẢNH (PH)**: CLIP chỉ khi clip quay ĐÚNG vật/cảnh đang nói → cắt khung c_*; thứ clip không có (khái niệm, cảnh chung) → ảnh minh họa i_* (Unsplash/Pexels qua Bing, ĐÚNG BỐI CẢNH CHỦ ĐỀ và khán giả — vd y tế: phòng khám/bác sĩ, ẩm thực: món/bếp, công nghệ: thiết bị, BĐS văn phòng: không gian văn phòng chứ không kiểu ở nhà), app tự ghi nhãn “Hình ảnh minh họa”, nguồn lưu assets_web/illus_sources.json; ảnh ĐÚNG CHỦ THỂ w_* (thương hiệu, sản phẩm, địa điểm, dự án, người, sự kiện có thật — nguồn thật có URL, nhãn tên chủ thể) khi nói tới chính chủ thể đó. Không cố cắt clip cho vừa ý.; icon chỉ là phụ trang trí, icon đứng một mình là vô nghĩa.
     **ẢNH CHỦ THỂ CÓ TÊN (bắt buộc, app kiểm): ghi entities.json — mọi dự án/khu đô thị/toà nhà/thương hiệu/địa danh có tên được nói (name + aka đúng cách người nói gọi, photos = ảnh THẬT w_* của chính chủ thể tải từ web chủ đầu tư/trang dự án/báo, nguồn là URL trang; Read từng ảnh để chắc đúng nơi đó). Cảnh MG lúc đang nói tên chủ thể phải có ảnh trong photos của nó; ảnh minh hoạ i_* KHÔNG được gắn nhãn tên chủ thể. Tìm kỹ không có ảnh thật → "no_photo": "lý do", dùng bản đồ/chữ tên, không lấy ảnh nơi khác, ghi confirm.json. Nội thất/tiện ích/khái niệm nói chung chung (không gọi tên chủ thể) vẫn dùng ảnh minh hoạ i_*. Không có chủ thể nào → entities.json = [].** (định dạng: `.claude/shared/schemas/entities.md`)
     **TÌM ẢNH ĐÚNG NGUỒN (app kiểm):** `tools imgsearch <pid> "<tên đúng>"` hoặc WebSearch tìm bài báo/trang chủ đầu tư rồi `tools imgpage <pid> <link>` → Read ảnh ghép đánh số → `tools img <pid> #số w_ten.jpg` (nguồn tự ghi). Tên riêng nghe thấy quanh cảnh có ảnh mà chưa khai là LỖI (không phải chủ thể → `not_entity`); người thật được nhắc tên KHÔNG được ghi `not_entity` — tìm ảnh chân dung thật (Wikimedia CC/PD, ghi URL nguồn), khai `kind: person` + `photos`; tên chép lời nghe sai → sửa chép lời + khai cả cách nghe sai trong `aka`. Mọi ảnh web: Read rồi ghi THẬT nội dung vào `assets_web/illus_check.json`; lời/chữ nói vật cụ thể (sân bay, sông, biển, hồ bơi, công viên, metro, cầu, trường, bệnh viện, cao tốc) → ảnh phải có đúng vật đó. Mỗi ảnh chỉ dùng một lần trong video.
     **Xấp ảnh theo lời** (`PHS`, type `photos`): mỗi ảnh có `kw` = từ đang nói khi ảnh vào (preflight kiểm ±4s); **không dùng lại cùng ảnh trong 30s**. **Nhịp:** Mỗi ảnh hiện ≥1.8s (preflight báo lỗi), cảnh ngắn chỉ 1 ảnh; cảnh MG ≥2.5s, gộp cảnh vụn.
     **Chuyển cảnh MG = tấm trượt ngang đè lên video** (vào từ phải, ra sang trái); đoạn MG liền nhau tự nối, không lộ cảnh cầm điện thoại ở giữa.
   - **Highlight vật được chỉ tay** — CHỈ khi nhân vật thật sự chỉ vào một vật NHÌN THẤY RÕ và lời nói gọi đúng vật đó (giơ/khua tay khi nói KHÔNG phải chỉ vật; không chắc → không khoanh; nhãn = tên vật nhìn thấy, không lấy tên dự án/thương hiệu đang nói). `work/pointing.json` (`python -m thagent.pointing <id>`) chỉ là GỢI Ý cử chỉ tay + box; xem ảnh tĩnh, chỉ khi đúng là chỉ vật mới chỉnh box cho trúng vật rồi thêm `VideoFxEvent(type="highlight", params={"box":[x,y,w,h], "label":"THANG MÁY", "tone":"gold", "shape":"rect"})`: viền sáng vẽ dần + làm tối xung quanh. Box theo toạ độ khung gốc (trước zoom).
   - **Số bị ASR nghe nhầm** (“Chín máy lạnh” → “Chính máy lạnh”, “Ba viên” → “Bà viên”): `fix_numbers` tự đổi thành số và đưa vào confirm; số liệu luôn làm chữ chính cả cụm.
     **Mỗi cảnh bắt buộc có ≥1 minh họa** (ảnh/icon lớn/mũi tên/sơ đồ/checklist) — không cảnh chỉ có chữ. Thẻ nhấn ý `TAG` cỡ 64, bỏ trống `y` để tự nằm sát dưới chữ lớn. Dòng dẫn dài tự cắt từng đoạn 1 dòng trong vùng an toàn.
   - Ảnh: đúng chủ thể (thương hiệu/sản phẩm/địa điểm/dự án/người/sự kiện) → nguồn thật có URL, nhãn tên chủ thể; minh họa chung → Unsplash/Pexels/Pinterest qua Bing Images, nhãn “Ảnh minh họa”. Google Images/Flaticon web chặn bot → không vượt CAPTCHA/bộ lọc; icon dùng Uicons đã có trong `assets/uicons` (~3.400 icon, mọi chủ đề): ghi đúng tên Uicons solid-rounded như `heart`, `syringe`, `pills`, `dumbbell-fitness` (tra trong `assets/uicons/solid.css`, bỏ tiền tố `fi-sr-`); preflight báo lỗi nếu tên không có.
   - **Chữ nổi bật dày ~4s/lần (preflight lỗi nếu khoảng nào > 5s)** — tính cả nhóm chữ, callout, cảnh MG. Video chủ yếu nói, ít ví dụ → `plan.callouts` (định dạng + 25 mẫu: `.claude/shared/schemas/talking-head-callouts.md`):
     chữ + icon (`icon_keyword`, `two_tier`, `step`, `quote`, `warning`, `trio`, `checklist`, `before_after`, `stat_pair`, `big_number`, `card`, `dos_donts`, `circle_word`, `icon_badge`), chỉ vật (`pointer`, `arrow_label`), kẹp ảnh (`photo_card`, `photo_circle`, `polaroid`, `photo_split`, `photo_strip`, `photo_compare`, `photo_behind`, `thought`, `phone`).
     Gợi ý theo lĩnh vực: BĐS `before_after` giá / `photo_card` căn hộ; sức khoẻ `warning` + `checklist`; tài chính `big_number` / `stat_pair`; mỹ phẩm `photo_compare` / `step`; ẩm thực `polaroid` / `trio` nguyên liệu; công nghệ `phone` / `icon_badge`; giáo dục `step` / `quote`; kinh doanh `stat_pair` / `dos_donts`; du lịch `photo_strip` / `photo_circle`.
     **App tự đặt vị trí: luôn trong khung an toàn (trên 150, dưới 330, hai bên 70 px) và KHÔNG BAO GIỜ trước mặt nhân vật** (khung mặt từ anchors + lề); không vừa → tự thu nhỏ; vẫn không vừa → preflight lỗi, rút chữ/bớt mục/đổi mẫu. Không lặp một mẫu 3 lần liền. Callout ảnh theo đúng luật ảnh ở trên và không nằm trong đoạn mở đầu/kết. SFX khi callout / cảnh MG vào: app tự thêm (khai tay linked_event = id thì dùng âm khai tay). **Sân khấu quanh / sau lưng** (`plan.stage`, `.claude/shared/schemas/talking-head-stage.md`): `giant_text`, `big_number` (số khổng lồ nằm xéo), `marquee` (chữ sau lưng — chỉ LOÉ 1.5s đúng lúc nói rồi mất), `orbit_icons` (icon 3D bay quanh, có độ sâu), `bokeh`, `spotlight` (hook / bẻ lái) — mỗi đoạn ý chính 1 kiểu, ~6–10s đổi; app tự zoom + loé sáng + SFX lúc vào; không dùng khung góc / nhãn chương / thanh tiến độ / vòng hào quang; sau lưng thì nhân vật luôn đè lên, phía trước chỉ ở mép. Callout chữ + icon mặc định đặt trong **khung kính mờ** `"glass": true` (nền video sau khung mờ thật, khung nở + vệt sáng quét mặt kính khi vào) với **icon 3D** từ kho chung `"icon": "3d:<id>"` (tra `python -m thagent.tools icon3d <từ khoá>`; 3D CHỈ cho icon — khung, chữ luôn phẳng). Chữ nhấn có **vệt sáng lướt qua** (kiểu CC Light Sweep) lúc vào, thêm lần bằng `"sweep_at"`. Callout vào bằng pop từng phần (app tự diễn hoạt); mục liệt kê đặt `"at"` đúng lúc nói.
   - Không zoom nhấn (xem KHUNG HÌNH YÊN ở đầu file).
   - SFX: chỉ âm nhẹ cho vài chữ chính / số quan trọng, tiền tối đa 1 lần. Không tick chữ rơi, không flash / whoosh chuyển cảnh (app bỏ khi trộn).
6. **Preflight** — `python -m thagent.preflight <id>` phải **0 lỗi, 0 cảnh báo** (hoặc cảnh báo đã giải thích được với người dùng). Kiểm: âm bị loại/đè tiếng chữ rơi, mật độ âm, số frame nguồn, tràn khung, element đè chữ (theo nét thật), chồng nhóm cùng lớp, giữ chữ chính ≥1.5s, quy tắc 15s, lặp chữ dẫn/chính, liệt kê có dòng dẫn, số liệu chưa nổi bật, cảnh MG chưa có ảnh, ảnh không khớp lời (kw), ảnh lặp trong 30s, ảnh hiện <1.8s, cảnh MG <2.5s, lặp chữ dẫn/chính (≥60% từ), cuối video cắt khi còn đang nói, cúi nhìn trong lúc MG đang trượt, đoạn nói không nhìn máy chưa được che (gaze.json), thẻ MG ra ngoài vùng an toàn.
7. **Xem ảnh tĩnh** tại các điểm nhấn và mọi chỗ vừa sửa (script still: đọc frame proxy + alpha, vẽ nhóm/thẻ/MG đúng như renderer). Sửa đến khi sạch.
8. **Render một lần** — `P.step_render(c, None, "<label>")`. Kiểm `qa.json`: số frame = timeline, AV lệch < 2 frame, ~-16 LUFS, TP ≤ -1 dBTP.
9. **Báo cáo** — đường dẫn MP4, các chỗ sửa ASR cần xác nhận, nguồn ảnh (bản quyền), ghi nguồn “Uicons by Flaticon”, những gì chưa nghe/nhìn được. Trạng thái là bản xem trước cho tới khi người dùng duyệt.

**Tốc độ:** người dùng nói “tăng tốc 1.1” → `python -m thagent.tools speed <id> 1.1` (0.8–1.5), app tăng cả hình + tiếng lúc xuất, giọng giữ cao độ; không đổi timing chữ/MG.

Sửa theo góp ý: chỉnh plan → preflight → stills → render. Chỉ sửa tiếng (SFX, lọc nhiễu) thì **trộn lại audio và ghép vào hình cũ**, không render lại hình.

## Quy tắc không được vi phạm

- Một họ font (Montserrat); không chữ viết tay/cách điệu; chữ dẫn SemiBold (Light biến mất trên nền sáng).
- Tiếng chữ rơi (tick) nhỏ ≤ -17 dB và chỉ kêu ~1/2 số chữ (renderer tự áp) — dùng nhiều nghe nhức đầu.
- Chỉ 3 tông gold/red/blue. Trên nền MG xanh: thẻ/icon dùng gold (red cho cảnh báo).
- Dòng dẫn → CHỮ CHÍNH → nhãn, khoảng cách tính theo nét chữ thật (16px / 44px) — không rời rạc.
- Không chồng câu trong cùng lớp; nhóm mới vào thì nhóm cũ rời; mỗi nhóm giữ ≥1s sau khi hiện đủ.
- Element chỉ ở chỗ trống, không bao giờ đè chữ; cụm lớp sau có nhãn thì không thêm element.
- Cụm lớp sau có nhãn: đặt cả cụm trên đỉnh đầu cao nhất trong thời gian hiển thị (pc10), tự thu nhỏ nếu thiếu chỗ.
- Không âm nào đè tiếng chữ rơi; âm nhẹ cách nhau ≥10 frame; SFX tiết chế, dịu tai.
- Không sinh ảnh chủ thể có thật (sản phẩm, địa điểm, dự án, người, bản đồ) bằng AI; không dùng ảnh chủ thể khác thay thế; thiếu tư liệu → báo người dùng.
- Không dùng `-shortest` khi mux; luôn để hình và tiếng dài đúng timeline.

## Vị trí code

| Việc | File |
|---|---|
| Pipeline/checkpoint | `thagent/pipeline.py` |
| Chữ neon, words, pill, icon Uicons | `thagent/neon.py`, `thagent/typography.py` |
| Bố cục, xếp lớp, zoom, mix âm, mux | `thagent/render.py` |
| Motion Graphics | `thagent/mg.py` |
| Lọc tiếng máy tần cao | `thagent/declean.py` |
| Preflight | `thagent/preflight.py` |
| Thư viện/nhóm SFX (+ norm_db) | `assets/sfx/manifest.json`, `thagent/sfx.py` |
