# Changelog — voice-to-motion

## 1.9.2 — 2026-12-18
- Cảnh mới `m_portrait`: người thật được nhắc tên → ảnh chân dung THẬT đen trắng trên mẩu giấy xé mép + băng dính, bay lên đúng lúc nói tên; vai trò Playfair nghiêng sát trên tên Anton gradient; 1–3 người, bố cục riêng cho 9:16 và 16:9 (tên không chạm phụ đề).
- Kiểm `entities.json`: người thật (kind person hoặc lý do kiểu “nhà khoa học”, “không dùng ảnh người”) KHÔNG được ghi `not_entity` → LỖI, phải tìm ảnh chân dung (Wikimedia CC/PD, URL nguồn). Ảnh trong `m_portrait` được tính là ảnh thật của người đó; phụ đề không còn bị tính là chữ trên hình.

## 1.9.1 — 2026-12-11
- Bản đồ `mapdraw`: Hoàng Sa, Trường Sa hiện THEO TỶ LỆ (Việt Nam cao ≥ 25% vùng vẽ → chấm đảo, ≥ 40% → thêm nhãn; châu lục / thế giới → không vẽ; `islands=` để ép). Trước đây đảo KHÔNG hiện (thuộc tính SVG `stroke-linejoin=round/>` thiếu ngoặc kép làm thẻ viền không đóng, chấm đảo bị lồng vào trong) — đã sửa cả 4 chỗ trong `thagent/fx.py`; chấm đảo to hơn, nhãn rõ hơn, tự lật sang trái khi gần mép phải; đảo hiện bằng độ mờ (không `scale` trên SVG).
- Chữ dẫn đứng SÁT chữ chính trong `m_title` / `m_object` (bù `margin-top` âm cho khoảng đệm chừa dấu chồng; chữ dẫn nằm lớp trên).
- Lớp nền dựng sẵn (`hfbake`): id phần tử có tiền tố theo clip — trước đây trùng id giữa các clip làm chữ nhấn kiểu gạch chân / thẻ mất chữ (còn khung rỗng).
- `kit.mg`: `hit_at` truyền nhầm giây tuyệt đối tự đổi sang giây trong cảnh; `labels` của `m_object` nhận mốc giây voice như `pins` / `lines`.
- Mẫu tối giản: ảnh `3d:<id>` dùng được trong `m_object` / `m_title` (giữ màu); chữ gradient chừa đủ chỗ dấu tiếng Việt (Ả, Ặ) và không còn bị tối do bóng kế thừa; nhãn `m_object` xuống hàng dưới khi có chữ chính.
- Tài liệu mới `references/custom-scenes.md`: chữ hai tầng, cảnh custom đúng cả 9:16 lẫn 16:9 (flex theo `K.V`), luật SVG/GSAP (ngoặc kép, đường vẽ dần đo `getTotalLength`), Hoàng Sa – Trường Sa theo tỷ lệ, mapdraw một ghim → bản đồ đường phố, lỗi đã biết (`m_object` có ảnh ở 16:9).

## 1.9.0 — 2026-12-09
- Ngôn ngữ hình TỐI GIẢN (kiểu các kênh "minimalism edit" TikTok) thay toàn bộ kiểu cũ: bộ cảnh HyperFrames mới `thagent/minimal.py` — `m_title` (chữ hai tầng: chữ nhỏ dẫn tách hai đầu dòng → chữ chính khít đập vào, gạch chân / khối / serif nghiêng đỏ, vật cắt nền đen trắng, đĩa tròn, nét cọ chéo), `m_words` (câu hiện từng từ mờ → nét), `m_object` (vật + chú thích nét mảnh), `m_nodes` (sơ đồ chấm / quạt / Venn / người), `m_compare` (hai thẻ bo góc chồng lệch + nhãn viên thuốc), `m_number`, `m_steps`, `m_chart`. Theme than (đèn rọi + hạt phim) hoặc giấy trắng ngà; thước vạch + mã vạch nhỏ ở mép; vào / ra tăng tốc có nhoè.
- Pack "minimal": kinetic / headline / money / chart / compare / checklist / drum / flipstack / doc / pipeline / spring tự dựng bằng bộ mới; Talking Head (cảnh MG phủ khung) cũng dùng kiểu này.
- Chuyển cảnh "whip" (lia dọc tăng tốc + nhoè) xen "zoom" cho look tối giản; chữ kit vào mờ → nét (không nảy); phụ đề mực đen trên cảnh giấy.
- `python -m thagent.tools cutout <dự-án> <ảnh>`: tách nền vật thật → PNG trong suốt cho m_title / m_object.
- Nền look tối giản: than gần đen + đèn rọi mềm / vệt sáng chéo / hạt phim, lưới / chấm chỉ quanh giữa khung (bỏ hình trang trí rải khắp khung).
- Bố cục tối giản an toàn: cỡ chữ đo bằng font thật, khối chữ 9:16 trong vùng 120–960 px; gạch chân đỏ nằm dưới dấu nặng; chữ dẫn đi liền thành cụm; bỏ mã vạch đầu khung; chú thích vật xếp hàng trên / dưới (không đè vật); chữ hiện xong và đứng yên đủ đọc trước khi chuyển cảnh.
- `m_nodes` fan / people: một con trỏ đỏ dưới nhãn quét trái → phải, quay ngược, chậm dần rồi khoá vào mục nhấn (nét gốc đỏ, chấm nảy, vòng gợn) — chỉ một mục sáng mỗi lúc.
- Nền cảnh tối giản không còn một kiểu: 9 kiểu chỉ đen / trắng / xanh đen (studio, flat, grid, dots, navy, navy_grid, paper, paper_grid, clear — không nền màu chói); mỗi video tự chọn bộ 3 kiểu khác các video gần nhất, xoay theo cảnh không trùng liền (Voice/Text to Motion qua `variety.json`, Talking Head qua công thức nhịp); Talking Head `bg: blur` lại lộ người nói phía sau (trước đó bị nền than đè).
- Talking Head: chữ kiểu Motion Maps (chữ chính IN HOA gradient dọc vàng / xanh ngọc, chữ dẫn nghiêng cùng hàng, phụ đề từ khoá gradient vàng, thẻ pip kính xanh đen + ô icon vàng); không còn tự đổi cỡ cảnh (khung "đột nhiên zoom"); luôn khử ồn giọng, ồn nặng lọc 2 tầng; chữ nhấn đi kèm phụ đề tự đứng đủ lâu để đọc và không nhảy chỗ; nhóm có `anchor_y` đứng đúng chỗ đặt.
- MapClip: tô xanh mặt nước sông / rạch thật (`waters`), tiêu đề kiểu TopicTitle gradient, màu nhấn vàng.
- Talking Head theo mẫu talking head Remotion người dùng duyệt — MỘT phong cách, bỏ tách classic / tối giản:
  - Chữ nhấn trắng ngà phẳng, đỏ là màu nhấn duy nhất; nhóm hai dòng → chữ dẫn + chữ chính có gạch đỏ; vào mờ → nét, không nảy.
  - Viên nhãn đặc, icon nét trắng, thẻ callout than đặc, chữ khổng lồ sau lưng đặc, thẳng.
  - Khung mới `pip` (`thagent/layouts.py`): người nói thu vào ô vuông / tròn góc trên (tự canh theo mặt), nền xanh đen / than có lưới mảnh trôi.
  - Cảnh MG mới `pip_cards` (`thagent/thpanel.py`): khối tên cạnh ô, tiêu đề nhỏ, thẻ icon to hiện lần lượt đúng lúc nói.
  - Phụ đề theo mẫu: chữ vừa nói bật vào, từ khoá `*…*` trong phude.json nằm trên miếng nền đỏ; dải cố định ~72% chiều cao trong khung pip / clip bản đồ.
  - Bản đồ vệ tinh cho Talking Head: composition `MapClip` trong kit Motion Maps + `python -m thagent.motion_maps clip`.
    Gồm ranh lô, đường vẽ dần, mũi tên hướng, nhãn, tiêu đề tối giản; chèn bằng mg2 `clip`.
  - `render.py` của Motion Maps nhận `-` thay file giọng → xuất clip không tiếng.
  - Ảnh duyệt (stills) áp cả khung bố cục như lúc dựng.
- Dựng HyperFrames chịu máy bận: giới hạn thời gian theo độ dài cảnh (≥ 900 s), bước check quá giờ không làm hỏng lượt dựng.

## 1.8.0 — 2026-12-09
- Chống nhàm giữa các video: `y_tuong.md` bắt buộc (motif + ≥ 3 cảnh tự thiết kế), nhớ mẫu 5 video gần nhất, `s.keyword` ≤ 1/4 số cảnh và tự đổi 6 kiểu chữ nhấn, `python -m thagent.hyper blocks` (kho HyperFrames ~450 mẫu làm nguồn thiết kế cho cảnh custom).
- SFX êm: tiếng bật gỗ / giọt nước, gió mềm, lọc chói khi trộn, ≤ 0,4 âm/giây, xoay vòng không lặp liền.
- Khung ngang: cảnh không có hình cạnh chữ → căn giữa cả khung.
- Bỏ lối vẽ chữ / thẻ bằng Python: lúc xuất, chữ, thẻ, icon, số đếm, đường nối được dựng lại bằng HyperFrames (GSAP — vào mờ/nảy/che, nhấn gradient dọc, thẻ kính), bố cục giữ nguyên như kit đo.
- Look mới Aurora (tím / xanh / hồng): nền tối một màu + lưới / chấm / vạch kẻ và vài hình viền mảnh chuyển động nhẹ (không quầng gradient, không hai màu chéo); các look neon cũ chỉ còn cho dự án đã có look.json.

## 1.7.0 — 2026-11-09
- Ý tưởng theo lời: vật ẩn dụ có diễn biến neo theo từ (`.claude/shared/editatlas/y-tuong-theo-loi.md`), thông số chuyển động, luật dựng chung — học từ thư viện EditAtlas.
- Text to Video dùng chung (mục 5d).

## 1.6.0 — 2026-11-09
- 6 cảnh hoạt hình toàn khung minh hoạ ĐÚNG LỜI (`thagent/fx.py`, HyperFrames/GSAP, dùng chung Talking Head): `mapdraw` (vẽ bản đồ, ghim, tuyến; VN tự kèm Hoàng Sa, Trường Sa), `tech`, `prompt`, `devices`, `pipeline`, `kinetic`.
- App kiểm thêm: ≥ 50% thời lượng là hình thật phủ khung hoặc cảnh hoạt hình; ≤ 25% cảnh chỉ có icon; kiểu cảnh phân biệt theo mẫu MG.
- B-roll: lệnh `brollsearch` (Mixkit miễn phí, ảnh ghép có mã) + `broll … mixkit:<mã>`.
- Nhạc nền: `musicsearch` / `music` (Mixkit) + `K.music(...)`, tự hạ dưới giọng nói.
- SFX hiện đại (tự tổng hợp + thư viện): boom, riser, swoosh, blip, glitch, data; tự rải thưa theo chuyển động (≤ 0,7/giây).
- Chuyển cảnh mặc định `zoom` (phóng qua điểm cắt), thêm `glitch`.
- Icon nét gradient `"ui:<tên>"` trong cảnh hoạt hình; nút dây chuyền kiểu kính tròn viền gradient xoay.
- Khổ ngang: cảnh phủ kín khung căn giữa cả khung; phụ đề luôn giữa dưới.

## 1.5.0 — 2026-11-08
- Thêm `references/engagement.md`: hook 1s đầu, điểm nhấn lớn mỗi cảnh, cảnh ≤ 6s, luân phiên kiểu cảnh, đổi nền, thẻ kết.
- App kiểm `qa.engagement` (lỗi chặn xuất) cho cả Voice to Motion và Text to Video.
- Phụ đề kiểu mạng xã hội cho cả hai luồng: cụm ngắn, chữ đậm có viền, từ đang đọc đổi màu nhấn.
- Có kịch bản (script.txt) → chữ phụ đề lấy theo kịch bản, chỉ giữ mốc thời gian chép lời (sửa “C-Cut” bị nghe thành “Secod”).
- Icon mặc định to hơn (2 icon 300px, 3 icon ≤ 220px ở khung dọc).


## 1.4.0
- Motion Graphics có bố cục + chuyển động (mẫu dùng chung với Talking Head, HyperFrames): `s.mg(kind, t0, t1, …)` — `chart`, `money`, `notif`, `question`, `photos`, `doc`, `iconrow`, `chips`, `compare`, `checklist`, `custom` (tự thiết kế html/css/GSAP theo chủ đề). `at=[giây voice…]` cho từng mục hiện đúng lúc nói; check tính chuyển động bên trong mẫu.
- Nền đơn giản tinh tế (đã duyệt): `bg={"style": "gradient"|"charcoal"|"dots"|"spot"|"cream", "color", "color2"}` theo cảnh, hoặc `theme.bg_style` cho cả video — chữ dễ đọc, không chi tiết chạy qua chỗ đặt chữ; không dùng nền rối.
- Icon 3D từ kho chung của app (`"3d:<id>"`, tra `python -m thagent.tools icon3d <từ khoá>`) cho khối icon và mẫu MG — icon phải nhận ra ngay đúng vật.

## 1.3.0
- Video b-roll ngoài: lệnh `broll` tải từ Pinterest (ưu tiên) hoặc Pexels, chuẩn hoá + ảnh xem trước để kiểm nội dung.
- Thư mục: mỗi file âm thanh/video = một video riêng, xuất dọc + ngang cho từng file; ảnh gốc + thư mục con = tư liệu dùng chung (`tu_lieu/`).
- Trên video chỉ ghi “Hình ảnh minh họa” / “Hình ảnh thực tế”, không ghi nguồn (nguồn vẫn lưu trong dự án).
- Ảnh minh họa + video b-roll: khối `photo`, `photos`, `before_after`, `photo_bg`, `photo_pin`; ảnh zoom/trượt chậm (Ken Burns); file .mp4/.mov tự thành khung video bo góc, thu nhỏ.
- Quy tắc ảnh ĐÚNG CHÍNH XÁC theo lĩnh vực, tự kiểm từng ảnh (`illus_check.json`), ảnh minh họa luôn ghi “Hình ảnh minh họa”, chủ thể có thật chỉ dùng ảnh thật.
- Thứ tự nguồn: thư mục người dùng → ảnh thật chủ thể → kho ảnh có giấy phép (Openverse/Unsplash/Pexels/Wikimedia).

## 1.2.3
- Tra icon: `python -m thagent.v2m icons <từ khóa>` (tiếng Anh/Việt) trong kho ≈3.500 icon của app; check báo icon sai kèm tên gợi ý.
- Nhịp theo lời: check chặn “hình đứng im > 3s” và “khung trống”; `K.beats()` gợi ý mốc từ khóa.
- Phụ đề chạy theo lời tự thêm (ngắt cụm theo dấu câu/chữ hoa đầu câu/chỗ ngừng), không chồng cụm.
- Khối sống sau khi hiện (`theme.idle`): trôi/giãn/lắc nhẹ, lệch pha.
- Khối mới: `spotlight`, `keyword`, `checklist`, `steps`, `street` (sơ đồ mặt đường cho BĐS); thẻ/icon/so sánh to hơn.
- SFX tự động đa dạng hơn: dấu tích → success, số liệu → data, nhãn/từ khóa → click; phụ đề không gắn SFX.

## 1.2.2
- Camera có diễn tiến: `s.story` (Establish → Focus → Resolve); kit tự thêm nhịp Explain (đẩy vào +6%, xoay ±2°) cho cảnh bản đồ đứng yên lâu; tự nối key không chồng nhau.
- Renderer giữ chữ/icon/callout luôn thẳng khi camera xoay.
- Lãnh thổ tô dần: viền vẽ dần → màu lan trong mask ranh giới thật (đủ polygon, đảo); `dim` giảm nhấn phần ngoài lãnh thổ; `s.focus`, `s.halo` (vòng gợn dẫn mắt).
- Màu quốc gia riêng, nhất quán (`K.color`); tên lãnh thổ trắng viền tối, nằm trên lớp tô, ẩn khi zoom ra.
- Cảnh không gắn vị trí: `s.backdrop()`, `K.map_until(t)`.
- Sửa lỗi hai Việt Nam ở bản ngang: chỉ vẽ một bản thế giới khi vòng thế giới hẹp hơn khung + `fit_geo` không lùi quá một vòng thế giới.
- Sửa lỗi đường nối trên màn hình bị phóng dày theo zoom bản đồ.

## 1.2.1
- Bộ khung dựng sẵn: `templates/build_timeline.py` + `thagent/v2m/kit.py` — khối tiêu đề, câu dẫn, nhãn, icon, thẻ, so sánh, số liệu, danh sách, thanh mức, biểu đồ, trích dẫn, ảnh, mũi tên; bản đồ: tô quốc gia, tên lãnh thổ (chữ trơn), pin, callout, tuyến, nhãn tuyến, camera theo vùng. Tự bố cục dọc/ngang, tự thu cỡ tiêu đề cho vừa cột, mốc lời bằng `K.find`, tự mờ ra cuối cảnh.
- App: Claude chép khung rồi chỉ điền nội dung; kiểm tra + ảnh tĩnh một lượt.

## 1.2.0 — 2026-10-16
- **Kho SFX riêng** `assets/sfx_v2m` (`thagent/v2m/sfxkit.py`): 38 âm thật từ thư viện SFX của người dùng (cùng nguồn Talking Head), 15 vai trò; chuẩn đỉnh −3 dBFS, đo `peak_ms` → đỉnh âm rơi đúng khung hành động.
- **SFX tự động** theo chuyển động thật của từng bản (dọc/ngang khác nhau theo camera của mình); SFX tay theo vai trò (`role`), ưu tiên hơn tự động; xoay vòng âm, giới hạn mật độ.
- **Đầu vào âm thanh hoặc video**: video chỉ lấy tiếng khi chọn Voice to Motion.

## 1.1.3 — 2026-10-16
- **Làm sạch voice như Talking Head** (`thagent/v2m/voiceprep.py`, dùng chung `thagent.cleancut`): `clean` cắt vấp/lắp bắp/từ đệm/âm kéo dài/khoảng lặng thừa + lọc ồn → `voice_clean.wav`, dời mốc từng từ, báo cáo `voice_edit.json`; từ viết tắt in hoa không bị cắt; không bỏ chữ ngoài vấp/lặp/từ đệm. `restore` để giữ nguyên voice.
- **Tốc độ**: `speed <dự-án> 1.1` (0.8–1.5) áp lúc xuất cho mọi định dạng, giọng giữ cao độ; QA quy đổi thời lượng.
- Thay đổi quy tắc “giữ nguyên voice” của 1.0: nay mặc định làm sạch (theo yêu cầu người dùng); giữ nguyên khi người dùng nói rõ.

## 1.1.2 — 2026-10-16
- Mặc định xuất **cả dọc lẫn ngang trong một lượt**: `render <dự-án>` dựng song song hai bản khi có `timeline_9x16.json` + `timeline_16x9.json`; “Dựng dọc”/“Dựng ngang” để chỉ một bản. Dự án cũ chỉ có `timeline.json` vẫn dựng như trước.
- Ảnh kiểm tra/sheet dùng lại renderer đã dựng (vị trí nhãn chỉ tính một lần) → bước QA sau dựng nhanh hơn ~20 phút với video bản đồ.

## 1.1.1 — 2026-10-16

**Dọc 9:16 và ngang 16:9** (`references/formats.md`).
- `thagent/v2m/layout.py` (mới): `Frame(fmt)` với vùng an toàn/tiêu đề/cột chữ/minh họa/bản đồ/chú thích riêng cho từng tỷ lệ; `fit_geo` tính camera để vùng địa lý nằm trọn trong vùng bố cục.
- Renderer không còn giả định 1080×1920: vùng an toàn, giới hạn đặt nhãn/callout, ảnh kiểm tra theo `canvas`; `canvas.format`.
- CLI: `render <dự-án> 9x16|16x9|both` dùng `timeline_<fmt>.json` riêng, xuất `<id>_<fmt>.mp4`, QA riêng từng bản; `check`/`stills` nhận định dạng. Dự án dọc cũ (`timeline.json`) không đổi.
- Ngắt dòng: chữ in hoa toàn bộ không còn bị coi là tên riêng; phạt dòng giữa chỉ một từ; QA không báo chỗ xuống dòng chủ động.

## 1.1.0 — 2026-10-15

Nâng cấp sau đánh giá 5 video thử (căn hộ, cá độ, giá vàng – bản đồ, giao thông miền Tây – miền Đông, dưỡng sinh).
Chi tiết nguyên nhân từng lỗi: `references/case-studies.md`.

**Tài liệu mới**: `layout-typography.md`, `motion-system.md`, `maps.md`, `contrast-shape-illustration.md`, `sound-design.md`,
`renderer-api.md`, `case-studies.md`. `SKILL.md` thêm quy tắc cứng v1.1 và vòng lặp QA; `timeline-and-qa.md` thêm vòng tự kiểm tra và lỗi chặn bàn giao.

**Renderer `thagent/v2m`**
- `vtext.py` (mới): ngắt dòng theo nghĩa tiếng Việt (giữ cụm, tên riêng, số + đơn vị, từ ghép; tránh mồ côi; ngắt ở cỡ gốc, chốt trước animate).
- Chữ: từ thiếu mốc không còn hiện sớm; hiệu ứng `word_style` (up/mask/fade/scale), `marker` chạy dưới/sau cụm, `highlight.t` đổi màu đúng thời điểm + `punch`; `plate: "auto"` (đo nền thật, backdrop làm tối bản đồ, viền).
- Camera: đoạn sau bắt đầu từ vị trí thật (không nhảy khi key chồng), zoom nội suy log; bỏ “drift” mặc định.
- Bản đồ: `lod` (fade theo zoom), `routelabel` (nhãn gắn hình học tuyến + đường dẫn), `geoline.dash`, lớp `geo` (GeoJSON hành chính), nhãn `fixed` lệch theo px màn hình.
- Minh họa: `figure` (nhân vật đổi tư thế / chu kỳ), `pulse` (nhịp thở), `flow` (luồng khí, tia sáng), `stack` (khoản cộng dồn không số).
- `callout` (theo video Bộ Callout tham khảo): dấu neo + thân mảnh + nhãn ở xa, `tag`/`plain`, tự tránh che tuyến (route_mask) và vùng tiêu đề; `routelabel` dùng callout. Nhãn bản đồ trở về chữ trơn (không hộp), chỉ thêm `lod`. Callout chỉ cho đối tượng nhỏ (đường, dự án, cầu, nút giao), không cho quốc gia/lãnh thổ/hải đảo. Điểm đảo Hoàng Sa, Trường Sa mờ dần khi zoom ra châu lục/thế giới (`islands_lod`).
- Quy tắc bắt buộc bản đồ: tên lãnh thổ nằm trọn trong lãnh thổ (`inside`, dò vị trí + xếp dòng + thu nhỏ tới 22px, không vừa thì ẩn; giữ màu trắng); vị trí nhãn/callout khoá một lần sau khi bỏ phiếu qua nhiều thời điểm (không xê dịch theo camera); chữ/shape/callout trên bản đồ giữ cỡ màn hình khi zoom (tự `fixed`).
- Tự tránh va chạm nhãn (`avoid`): thử vị trí quanh điểm neo, giữ ổn định qua frame, đường dẫn khi dời xa; `plate: "auto"` đảo tương phản (nền tối → hộp sáng chữ tối); nhãn tuyến giảm nhấn chỉ ở nét.
- Con thừa hưởng hiệu ứng vào/ra của cha (chữ không lòi khỏi thẻ đang mở); camera mở đầu ở key đầu tiên (hết frame nhảy ở 0s).
- `qa.py` (mới): QA tĩnh (mốc từ, ngắt dòng, thời gian đọc, câu kết, SFX, camera_jerk, lod), QA khung chữ trong lúc animate (chồng, chạm viền, cắt khung, vùng an toàn, cỡ, tương phản), kiểm tra tất định; `check --deep`; `render` ghi `status`.

**Chưa làm trong 1.1.0**: dựng lại các video thử (theo yêu cầu người dùng, để sau); nền ảnh vệ tinh/địa hình và nghiêng 3D kiểu GeoLayers; nghe đánh giá mix trực tiếp.

## 1.0.0 — 2026-10-15
Bản đặc tả ban đầu do người dùng cung cấp + renderer v1 (text, shape, ảnh, icon, đường nối, danh sách, số, biểu đồ, trích dẫn, camera, bản đồ thế giới/vùng, GeoJSON tuyến).
