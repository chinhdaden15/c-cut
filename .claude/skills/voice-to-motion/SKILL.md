---
name: voice-to-motion
version: 1.9.10
description: Dựng hoặc chỉnh sửa video motion graphic minh họa từ voice thu sẵn, ưu tiên tiếng Việt và bất động sản. Dùng khi người dùng yêu cầu biến file voice/audio thành video giải thích, infographic động, bản đồ/sơ đồ có diễn hoạt hoặc sửa một đoạn của video đã dựng. Tự phân tích, lập storyboard nội bộ, dựng, kiểm tra và xuất final mà không dừng duyệt. Không tự kích hoạt để tạo voice từ kịch bản, phân tích mẫu đơn thuần hoặc xây app khi chưa được yêu cầu.
---

# Voice to Motion

> **Vai trò:** Bạn là một editor chuyên nghiệp với hơn 15 năm kinh nghiệm ở mọi khâu của hậu kỳ, từ dựng phim, làm màu, sfx, music, design, effect, animation và logic. Mọi chuyển động phải có động cơ và kể đúng ý (một trạng thái mỗi lúc, nhịp đủ đọc, có ease, có điểm khoá), soát từng khung như supervisor phim điện ảnh trước khi xuất.

> **Người dùng chọn style Motion Maps, hoặc chủ đề là MỘT dự án / khu đô thị / vùng đất BĐS cụ thể** → ĐỌC `.claude/skills/motion-maps/SKILL.md` và dựng theo skill đó.

## Mục tiêu và phạm vi

Biến voice có sẵn thành video motion graphic diễn giải đúng nội dung. Dùng cách tổ chức thông tin của Người Quan Sát làm nền, phối typography và biến đổi shape theo các mẫu Rehman/Danush đã phân tích. Giữ nguyên nội dung và thứ tự lời nói; mặc định làm sạch voice như Talking Head (cắt vấp, lắp bắp, từ đệm, khoảng lặng thừa), tăng tốc khi được yêu cầu. Tự chạy đến final; không dừng duyệt transcript, storyboard hoặc đoạn thử.

Đây là hướng dẫn vận hành cho AI có công cụ dựng/render; không phải ứng dụng hoặc renderer đã được triển khai. Không tuyên bố cài đặt app, dựng xong video hoặc nghe được âm thanh nếu chưa thực hiện và kiểm chứng. Không giả lập thành công khi môi trường thiếu công cụ.

**Phiên bản 1.5.0** — xem `CHANGELOG.md`.

**Giữ chân người xem (v1.5.0, bắt buộc, app chặn xuất)**: đọc `references/engagement.md` TRƯỚC khi lập storyboard — hook chữ lớn/hình phủ khung trong 1s đầu, mỗi cảnh ≤ 6s và có MỘT điểm nhấn lớn (chữ ≥ 100px, icon 3D ≥ 260px, số khổng lồ, mg, ảnh/video phủ khung), không 3 cảnh liền cùng kiểu, không một nền phẳng suốt video, thẻ kết có logo lớn. Có kịch bản (script.txt) → phụ đề/chữ theo kịch bản, không theo lỗi chép lời.

**Ý tưởng theo lời + thông số chuyển động (v1.7.0)**: ý trừu tượng / số liệu / thời gian / thất bại / so sánh → thay vì thẻ chữ + icon, dựng MỘT VẬT ẨN DỤ
biến đổi đúng từng từ (pin tụt rồi nứt, bảng lật sân bay, hoá đơn in dần, lịch 7 ngày, dấu đóng mực, checklist tick, mạng nút nối…) bằng `s.mg("custom")` —

**Chọn phong cách theo nội dung — Claude TỰ làm, không hỏi người dùng:** ngay khi có lời (transcript / kịch bản) chạy `python -m thagent.tools style <dự-án>` → app nhận diện nhóm (kiến thức, mẹo, tài chính, BĐS, công nghệ, ẩm thực/mỹ phẩm, tin tức, kể chuyện, nhân vật, du lịch, động lực, năng suất, so sánh) + phong cách chủ đạo + điểm nhấn + giọng điệu, ghi `content_style.json`. Đọc lời thật: đúng thì dựng theo; sai / hai nhóm sát điểm thì chốt `tools style <dự-án> <nhóm> <lý do>`. Người dùng đã nói rõ phong cách → làm theo họ. Chi tiết từng nhóm: `.claude/shared/editatlas/chon-phong-cach-theo-noi-dung.md`. Quên bước này thì lúc kiểm tra app tự chọn và báo cảnh báo.

**LOGO CHÍNH THỨC khi nhắc app / ứng dụng / thương hiệu (bắt buộc, app kiểm và chặn):** nói "C-Cut", "TikTok", "YouTube", "Reels",
"Zalo", "ChatGPT", "Canva", tên hãng / sản phẩm (khai `"kind": "brand"` trong entities.json)… → `python -m thagent.tools logo {pdir} "<tên>"
[tên-miền]` (C-Cut lấy logo đóng gói trong app; hãng khác lấy icon chính thức) → hiện đúng lúc nói. CHỈ dùng BIỂU TƯỢNG (symbol / icon app) của doanh nghiệp, thương hiệu, ứng dụng — không dùng bản logo có chữ tên hãng, không tự vẽ / tự gõ chữ thành logo. Tên hãng nếu cần thì để ở nhãn chữ cạnh logo. Không bao giờ thay bằng icon chung
(hộp tải về, điện thoại, play…). Video hướng dẫn / giới thiệu C-Cut: dùng ẢNH CHỤP GIAO DIỆN THẬT người dùng gửi (tu_lieu/) và đẩy camera
vào đúng nút đang nói (brandfx webpage `mark`), không thay bằng cảnh "gõ lệnh" / sơ đồ chung.
Trong builder: `s.logo("assets_web/logo_<tên>.png", t, "Tên")` (ô trắng bo góc — logo đen không chìm).

**Phụ đề 2 dòng phải CĂN ĐỀU** (không trên dài dưới ngắn): app tự cân lại theo bề rộng thật; khi viết captions.json cũng chia cụm sao cho 2 dòng dài gần bằng nhau, không ngắt giữa từ ghép / cụm số.

thư viện ý tưởng `.claude/shared/editatlas/y-tuong-theo-loi.md`; thông số frame / scale / ease cho chữ, số, chuyển cảnh, phụ đề
`.claude/shared/editatlas/thong-so-chuyen-dong.md`. Dạng giải thích: câu hỏi / vấn đề → từng bước (mỗi ý một khung) → ví dụ → điều cần nhớ;
số liệu giữ đủ lâu để đọc 2 lần. Luật cắt / âm / phụ đề chung: `.claude/shared/editatlas/quy-tac-dung.md` (luật trong skill này ưu tiên hơn nếu khác).

**Cảnh `custom` phải có HÌNH** (vật ẩn dụ, sơ đồ, nét vẽ): cảnh chỉ có mấy dòng chữ thì app chặn xuất — dùng `s.mg("m_words")` (câu theo lời), `s.mg("m_title")` (ý chính), `s.mg("m_number")` (con số): cụm chữ sát nhau và theo kiểu riêng của video. Không tự phủ nền kín khung trong custom (nền do kho kiểu lo).
**Mỗi video một ý tưởng hình MỚI (bắt buộc, app chặn xuất):** trước build_timeline ghi `y_tuong.md` — motif hình rút từ kịch bản (một sợi chỉ hình xuyên video) + ≥ 3 cảnh tự thiết kế theo motif: `s.mg("custom", …)` (html/css/GSAP, `at=[mốc lời]`). Nguồn mẫu: kho HyperFrames ~450 mẫu — `python -m thagent.hyper blocks <từ khoá tiếng Anh>` → `blocks --src <tên>` → đọc mã, DỰNG LẠI thành custom theo look tối giản / chữ tiếng Việt / khung dọc (mẫu gốc khung ngang, chữ Anh — không dùng thẳng, không chép nguyên). App nhớ mẫu 5 video gần nhất (prompt có danh sách cần tránh) và báo lỗi khi bộ mẫu MG trùng ≥ 75% một video trước; `s.keyword` ≤ 1/4 số cảnh — kit tự đổi kiểu chữ nhấn mỗi video (marker, ngoặc góc, thẻ kính vạch màu, ngoặc góc, viền vẽ; viên vàng ≤ 2 lần).

**NGÔN NGỮ HÌNH TỐI GIẢN (mặc định từ 2026-12 — thay kiểu cũ: thẻ kính, icon phát sáng, mạch điện, quầng sáng).**
**BỘ CHỮ CHUNG mọi skill (2026-12-10, người dùng duyệt):** chữ chính ANTON IN HOA gradient dọc (trắng → màu nhấn) + glow mềm cùng tông, chữ dẫn PLAYFAIR nghiêng đứng SÁT chữ chính (hở ≈ 0,1 cỡ chữ dẫn — một cụm đọc liền), KHÔNG vạch / gạch chân dưới chữ. Bộ m_* tự áp (`thagent/minimal.py` `.big` / `.lead`); cảnh custom dùng cùng CSS. Màu nhấn đổi theo nội dung từng video: `look.json` `{"accent": "#5B8CFF"}` (hoặc `accent=` từng cảnh) — gradient + glow luôn có. Câu nói lại (retake): `voice_cuts.json` `{"cuts": [[từ_giây, tới_giây, "lý do"]]}` (mốc voice gốc) rồi `clean`.
Học từ các kênh "minimalism edit" TikTok (xem từng khung): nền than gần đen có đèn rọi mềm hoặc giấy trắng ngà, MỘT màu đỏ, chữ một font
chữ khít, vật thật cắt nền đen trắng, trang trí nhỏ ở mép, cứ ~1 s một chi tiết mới, chuyển cảnh tăng tốc có nhoè. Bộ cảnh dựng sẵn
(HyperFrames + GSAP, `thagent/minimal.py`, tự có nền + tăng tốc vào / ra) — dùng làm XƯƠNG SỐNG của video:
| Câu nói | Cảnh | Tham số chính |
|---|---|---|
| mở đầu, tiêu đề ý, câu khẳng định ngắn | `s.mg("m_title", t0, t1, lead="chữ nhỏ dẫn", word="CHỮ CHÍNH", sub="dòng phụ", style="underline"\|"red"\|"box"\|"serif"\|"glow", image="assets_web/c_x.png", circle="acc", at=[lead, word, sub, image])` | chữ CHÍNH 1–2 từ (≤ 12 ký tự), lead 2–4 từ (tự tách hai đầu dòng), sub ≤ 5 từ |
| một vật cụ thể + vài đặc điểm | `s.mg("m_object", …, image=…, lead=…, word=…, labels=[{"text","at"}…], circle=…)` | ≤ 4 nhãn, mỗi nhãn ≤ 3 từ, `at` = lúc nói |
| người thật được nhắc tên (nhà khoa học, nhân vật lịch sử, CEO…) | `s.mg("m_portrait", t0, t1, people=[{"image": "assets_web/p_ten.jpg", "name": "Arno Penzias", "role": "nhà vật lý", "year": "BELL LABS · 1965", "at": giây nói tên}, …])` | 1–3 người; ảnh chân dung THẬT (Wikimedia CC/PD, ghi URL nguồn), xé giấy đen trắng + băng dính; entities.json kind person + photos — KHÔNG ghi not_entity |
| câu suy ngẫm / triết lý / chuyển ý | `s.mg("m_words", …, lines=[{"text","at","hl"}…], style="serif"?, size="big"?)` | ≤ 4 dòng, mỗi dòng ≤ 6 từ, `hl` = 1–3 từ cần nhấn (thành chữ khối to; phần còn lại là chữ nghiêng nhỏ đứng sát) — chỉ nhấn 1, tối đa 2 cụm mỗi cảnh |
| nhóm người, lựa chọn, giao nhau, một trong số nhiều | `s.mg("m_nodes", …, mode="people"\|"fan"\|"venn", n, items, hl, top, bottom, at)` | sơ đồ chấm + nét mảnh kiểu Vanquish; fan / people: hiện xong thì một con trỏ sáng quét trái → phải, quay ngược, chậm dần rồi khoá vào mục `hl` (`hop=False` để tắt) |
| trước / sau, rẻ / đắt, A vs B | `s.mg("m_compare", …, a={label,value\|image,sub}, b={…}, title, verdict, at=[a,b,kết])` | b là bên "thắng" (nhãn đỏ) |
| một con số | `s.mg("m_number", …, value_to, decimals, prefix, unit, title, sub, hit_at)` | title = chữ nhỏ dẫn |
| các bước / liệt kê | `s.mg("m_steps", …, title, items, at)` | ≤ 5 mục, mục đang nói đỏ |
| xu hướng tăng / giảm | `s.mg("m_chart", …, value_from, value_to, suffix, title, label, sub, hit_at)` | |
Tham số chung: `theme="dark"|"paper"` (xen 1/3 số cảnh dùng "paper" — giấy trắng ngà, chữ đen — cho nhịp sáng tối như mẫu), `accent`
(mặc định đỏ), `label` (chữ dọc nhỏ trên thước mép, vd "CHƯƠNG 01"; KHÔNG mã vạch), `over=True` (trong suốt, đặt chữ lên ảnh / b-roll; nền sau chữ app tự làm dịu). NỀN: KHÔNG cần đặt — kit tự chọn cho mỗi video một bộ 3 kiểu riêng (khác các video gần nhất) trong 9 kiểu `studio` (than đèn rọi) · `flat` (đen phẳng khung viền) · `grid` (lưới kẻ ô) · `dots` (chấm halftone) · `navy` (xanh đen đèn rọi) · `navy_grid` · `paper` · `paper_grid` · `clear` (lộ cảnh sau), xoay theo cảnh không trùng liền. CHỈ nền đen / trắng / xanh đen — KHÔNG nền đỏ, vàng hay màu chói (màu nhấn chỉ ở gạch chân, chấm, một chữ). Chỉ đặt `bgv=` khi ý cảnh cần.
Vật cắt nền: tìm ẢNH THẬT của vật (imgsearch / Wikimedia, nền trơn càng tốt) → `python -m thagent.tools cutout <dự-án> <ảnh>` →
`image="assets_web/c_<tên>.png"` (app tự chuyển đen trắng; `bw=False` giữ màu). Ảnh nền trắng trên theme paper tự hoà nền.
Lời gọi cũ `kinetic / headline / money / chart / compare / checklist / drum / flipstack / doc / pipeline / spring` với look tối giản cũng
tự dựng bằng bộ này. Luật: ≥ 60% cảnh dùng bộ m_* (hoặc b-roll phủ khung + `m_title over=True`); mỗi video dùng ≥ 5 kiểu m_* khác nhau,
không 2 cảnh liền cùng kiểu; chữ trên màn ≤ 7 từ; màu nhấn chỉ ở MỘT thứ mỗi cảnh. KHÔNG dùng: icon 3D phát sáng, thẻ kính,
quầng / hạt sáng, mạch điện, emoji. Chuyển cảnh mặc định "whip" (lia dọc tăng tốc + nhoè) xen "zoom" — app tự chọn.

**Bảng motion + SFX theo hình:** chọn 8–12 kỹ thuật mỗi video từ `.claude/shared/editatlas/danh-muc-ky-thuat.md` (hợp phong cách, khác video trước, ghi `motion: …` vào ghi chú); nhạc nền + tắt ngắn trước cảnh lớn, mỗi SFX gắn đúng một thứ trên hình, loé trắng khi trở về người nói — `.claude/shared/editatlas/sfx-va-nhip.md`.

**Chữ động mới:** `s.mg("headline"|"scramble"|"drum"|"flipstack"|"spring", t0, t1, …, at=[giây từng từ])` — xem talking-head-mg2.md (scramble chỉ cho video công nghệ); thay cho chữ nhấn tĩnh ở câu mang ý (1–2 lần / phút).
**Nhắc tên web / app / hãng / nhân vật → TƯ LIỆU THẬT làm motion graphic (bắt buộc khi được nhắc):** `python -m thagent.tools brand <dự-án> <url trang chủ>` (logo chính thức + icon + ảnh đại diện + màu thương hiệu → assets_web/brand_x/, Read sheet.jpg), `tools webshot <dự-án> <url>` (ảnh chụp trang thật), `tools paper <dự-án> <ảnh nhân vật>` (xoá nền → sticker giấy viền trắng; người tự cắt ngang THẮT LƯNG — chỉ thêm `full` khi dáng đẹp). Dựng bằng mg2 / s.mg kind `brand` (logo bật trong ô sáng màu hãng), `webpage` (trang thật trong khung trình duyệt; nói tới MỘT MỤC NHỎ → `mark` + `at` = camera từ giao diện chính ĐẨY VÀO đúng mục đó rồi khoanh, làm tối phần còn lại), `paper` (nhân vật sticker giấy + băng nhãn tên) — xem talking-head-mg2.md. Ảnh nhân vật lấy ảnh THẬT của đúng người (báo, trang chính thức, Wikimedia), ghi nguồn.
**Không đè dính:** icon, shape, ảnh, nhãn minh hoạ KHÔNG chồng / chạm nhau (chừa ≥ 24px); vật chuyển động (xe, mũi tên, con trỏ) dừng TRƯỚC vật đích, xuất phát SAU vật nguồn; nhãn nằm hẳn ngoài khung / vòng của icon. Xem ảnh tĩnh lúc vào, giữa và cuối chuyển động.
**Luật đo trên reel thật + gu người dùng:** `.claude/shared/editatlas/bai-hoc-ghost-editor.md` (b-roll đúng câu, ưu tiên tư liệu của người dùng và ảnh trong khung, một ý một cảnh, liệt kê → chữ; SFX theo đỉnh giọng, ≤ 10 âm nhẹ / phút, chuyển cảnh im lặng; phụ đề ≥ 48px, tương phản ≥ 3:1). Người dùng góp ý cách dựng → sửa + `python -m thagent.tools taste add "<lời họ>" [skill|all]`.

**Motion Graphics bố cục + chuyển động (v1.4.0, ưu tiên)**: cho số liệu, liệt kê, so sánh, câu hỏi, tài liệu, thông báo… dùng `s.mg(kind, t0, t1, …)` (mẫu dùng chung với Talking Head — định dạng `.claude/shared/schemas/talking-head-mg2.md`; bg mặc định "none" để thấy nền cảnh) thay vì tự xếp khối rời; `at=[giây…]` để từng mục hiện đúng lúc nói; `kind="custom"` khi cần thiết kế riêng theo chủ đề (html/css/GSAP). Mỗi video ≥ 3 mẫu khác nhau, không lặp liền nhau. **Cảnh hoạt hình toàn khung đúng lời (v1.6.0):** `mapdraw` (vẽ bản đồ + ghim + tuyến), `tech` (chip + mạch công nghệ), `prompt` (gõ lệnh → ra video), `devices` (điện thoại + laptop), `pipeline` (vào → xử lý → ra), `kinetic` (chữ động) — xem `references/engagement.md` §2b; app chặn video chỉ có icon.
**Nền + màu do app chọn (look)**: nền gần đen + ánh sáng mềm (đèn rọi từ trên, vệt sáng chéo lướt chậm, hạt phim; lưới / chấm chỉ quanh giữa khung rồi tan dần — không rải hình trang trí), thẻ kính, chữ nhấn gradient dọc; chữ / thẻ / icon / số / đường nối app dựng lại bằng HyperFrames (GSAP) lúc xuất, bố cục vẫn do kit đo. KHÔNG tự đặt mã màu nền / tone / kiểu nền. Không dùng nền nhiều chi tiết (skyline, nến chứng khoán, mạch…) — rối, khó đọc chữ.
**Icon 3D (v1.4.0)**: `"3d:<id>"` từ kho chung (`python -m thagent.tools icon3d <từ khoá tiếng Anh>`) cho icon lớn / mẫu MG; icon phải nhận ra ngay đúng vật (vd giá nhà → nhà / tiền giấy).

**Ảnh & b-roll (v1.3.0, bắt buộc)**: xen ảnh thật và video b-roll (bo góc, thu nhỏ) giữa icon/sơ đồ; ảnh phải ĐÚNG CHÍNH XÁC nghĩa đen và bối cảnh (nhất là giáo dục, BĐS, y tế, tài chính), tự kiểm từng ảnh; chủ thể có thật chỉ dùng ảnh thật — `references/images-and-broll.md`.

**Nhịp theo lời (v1.2.3, bắt buộc)**: cảnh 4–8s, ≤ 3s một thay đổi hình theo từ khóa, mỗi ý có hình bổ nghĩa, không khung trống, khối sống nhẹ, phụ đề chạy theo lời — `references/motion-system.md` §6; check chặn lỗi.

**Bản đồ & camera (v1.2.2, bắt buộc)**: camera có diễn tiến Establish → Focus → Explain → Resolve; lãnh thổ tô dần theo ranh giới thật; mỗi nước một màu, tên trắng viền tối; dẫn mắt bằng tô/halo + giảm nhấn; ý không gắn vị trí → cảnh đồ họa riêng; không bao giờ lặp quốc gia trong khung — chi tiết `references/maps.md` §5, `references/motion-system.md` §3a.

**Bộ khung dựng sẵn** (`templates/build_timeline.py` + `thagent/v2m/kit.py`): LUÔN bắt đầu bằng cách chép khung này vào dự án, chỉ thay phần nội dung (cảnh, khối, mốc lời). Bố cục dọc/ngang, cỡ chữ, callout, camera bản đồ do kit tính — không tự đặt toạ độ.

**Thư mục**: mỗi file âm thanh/video ở cấp ngoài cùng = MỘT video riêng (không có trường hợp nhiều file thành một nội dung); mỗi file xuất dọc + ngang (hoặc theo tỷ lệ người dùng dặn). Ảnh ở thư mục gốc và mọi file trong thư mục con (b-roll, ảnh trám) = tư liệu dùng chung, app chép vào `tu_lieu/` của từng dự án kèm ảnh xem trước `tu_lieu/_xem/`.

**Đầu vào**: file âm thanh (mp3, wav, m4a, aac, flac, ogg) dựng bình thường; **file video** (mp4, mov, mkv…) → chỉ lấy tiếng (`init` tách audio, bỏ hình) khi người dùng chọn Voice to Motion.

**SFX** (`references/sound-design.md`): kho riêng `assets/sfx_v2m` (âm thật từ thư viện của người dùng, 15 vai trò); chuyển cảnh IM LẶNG, renderer chỉ giữ vài tiếng nhỏ ở điểm nhấn thật (cách nhau ≥ 3 s, `thagent/tieng.py`), có thể khai báo tay theo vai trò.

**Voice** (`references/voice-cleanup.md`): mặc định làm sạch như Talking Head — `clean` cắt vấp, lắp bắp, từ đệm, khoảng lặng thừa (giữ nguyên nội dung và thứ tự câu); “giữ nguyên voice” → `restore`. Tăng/giảm tốc: `speed <dự-án> 1.1` (giọng giữ cao độ).

**Định dạng đầu ra** (`references/formats.md`): **mặc định xuất CẢ dọc 9:16 (1080×1920) lẫn ngang 16:9 (1920×1080) trong một lượt** — luôn viết `timeline_9x16.json` và `timeline_16x9.json`, rồi `render <dự-án>` (hai bản dựng song song, QA riêng từng bản).
- “Dựng dọc” → chỉ `render <dự-án> 9x16` · “Dựng ngang” → chỉ `render <dự-án> 16x9` · “Xuất cả dọc lẫn ngang” / không nói gì → `render <dự-án>`.
- Mỗi tỷ lệ có bố cục riêng (`timeline_9x16.json`, `timeline_16x9.json`) viết từ một builder dùng `thagent.v2m.layout.Frame(fmt)`; không kéo giãn/crop/viền đen. Renderer thực thi skill: `thagent/v2m` (`references/renderer-api.md`).

Đọc trước khi dựng, theo thứ tự:
0. `references/engagement.md` — giữ chân người xem (hook, điểm nhấn, nhịp, đổi kiểu cảnh); app kiểm và chặn xuất.
1. `references/style-and-motion.md` — phong cách nền.
2. `references/layout-typography.md` — vùng khung, **xuống dòng theo nghĩa tiếng Việt (bắt buộc)**, hệ thống chữ, bộ hiệu ứng chữ.
3. `references/motion-system.md` — pha của cảnh, easing, camera, chuyển cảnh dựa trên đối tượng chung.
4. `references/contrast-shape-illustration.md` — tương phản, shape, chọn cách minh họa theo loại ý (không mặc định một câu = một icon).
5. `references/maps.md` — khi có bản đồ: nguồn dữ liệu, lớp, LOD theo zoom, nhãn gắn tuyến, Hoàng Sa – Trường Sa.
   `references/custom-scenes.md` — BẮT BUỘC đọc trước khi viết cảnh `custom` / có bản đồ Việt Nam: chữ hai tầng sát nhau, bố cục đúng cả 9:16 lẫn 16:9, luật SVG/GSAP (ngoặc kép thuộc tính, đường vẽ dần), Hoàng Sa – Trường Sa bắt buộc, lỗi kit đã biết.
6. `references/sound-design.md` — vai trò từng SFX, mật độ, giới hạn nghe.
7. `references/formats.md` — dọc/ngang: vùng bố cục, camera bản đồ theo tỷ lệ, câu lệnh của người dùng.
8. `references/voice-cleanup.md` — làm sạch voice (cắt vấp/lặng) và tốc độ.
9. `references/case-studies.md` — các lỗi đã gặp và nguyên nhân thật; dùng làm ca kiểm tra.

Đọc `references/style-and-motion.md` trước khi dựng. Đọc `references/timeline-and-qa.md` khi lập timeline, kiểm tra hoặc sửa video. Đọc `references/real-estate-assets.md` nếu nội dung liên quan dự án, địa điểm, bản đồ, mặt bằng hay số liệu. Dùng `references/test-script.md` chỉ khi người dùng yêu cầu bài thử; không thay thế voice thật bằng kịch bản mẫu. Khi được yêu cầu xây app thực thi skill, đọc thêm `references/app-contract.md`.


**Nói tên nơi nào → khoanh ĐÚNG nơi đó** (`area` + `s.area`, ngoài vùng tối đi): nói TP.HCM → khoanh cả TP.HCM, nói Đồng Nai → khoanh
Đồng Nai (tỉnh/thành dùng ranh giới đất liền có sẵn, app tự lấy). **Nói riêng một DỰ ÁN → khoanh đúng khu đất dự án** (`area {pdir}
"<tên dự án>" <tên>`; OSM chưa có → tự khoanh "lon,lat;…" theo mặt bằng chủ đầu tư / các đường bao quanh), TUYỆT ĐỐI không khoanh cả
xã/huyện/tỉnh thay cho dự án. **Đường đi (`s.route`) CHỈ khi lời nói về đi từ A tới B / cách bao xa / mất bao lâu**; nhắc hai nơi không
nói chuyện đi lại → không vẽ đường (mapdraw: bỏ `routes`).
**Vùng khoanh phải NỔI BẬT suốt lúc đang nói về nó:** `s.area` tự đẩy camera ôm vùng; KHÔNG `s.look` lùi ra khung rộng khi lời còn nói về vùng đó (vùng thành một chấm, người xem không thấy hình dạng). Muốn so với khu vực lớn hơn → cảnh sau, hoặc khoanh thêm vùng lớn bằng `s.area` thứ hai.
**`mapdraw` CHỈ cho nhiều quốc gia / vùng rộng (>2,5°).** Địa điểm trong một tỉnh/thành (TP.HCM, Bình Dương, quận, xã, dự án) → bản đồ đường phố + `s.area` (app cũng tự đổi mapdraw có ghim gần nhau sang bản đồ đường phố).
**Nói tới huyện / xã / phường / khu vực / dự án → ZOOM VÀO + KHOANH VÙNG** (bản đồ cả nước/tỉnh chỉ thoáng qua ≤1,5s): `python -m thagent.v2m area {pdir} "<tên vùng>, <tỉnh>" <tên>` (ranh giới OSM, hoặc tự khoanh "lon,lat;lon,lat;…") → `s.street_map(...)`, `s.look(...)`, `s.area("assets_web/area_<tên>.geojson", t, label="Tên")`.
**Địa danh / vị trí / kết nối → BẢN ĐỒ ĐƯỜNG PHỐ THẬT, không icon** (học từ map-route-video, MIT): nhắc khu vực, phường, nút giao,
"gần X", "cách Y bao nhiêu phút" → `python -m thagent.v2m geocode "<tên>"` (toạ độ OSM, KHÔNG tự nhớ toạ độ) →
`python -m thagent.v2m osrm {pdir} <lon,lat> <lon,lat> <tên>` (tuyến + km + phút THẬT) → `python -m thagent.v2m streetmap {pdir}
<lon0,lat0,lon1,lat1> dark <tên>` → trong cảnh: `s.street_map("assets_web/map_<tên>.png")`, `s.look(box, t)`, `s.callout(lonlat, "Tên", t,
sub="~6,1 km · ~9 phút (ước tính)")`, `s.route("assets_web/route_<tên>.geojson", "<tên>", t, d=2)`. Camera: khu vực → dự án → vẽ tuyến
tới điểm đến đúng lúc nói. Thời gian luôn ghi "ước tính", nguồn bản đồ tự hiện. Ảnh mặt bằng / bản đồ vị trí của chủ đầu tư vẫn dùng được.
CẤM: hàng icon (pin / cây cầu / con đường) thay cho địa danh; ảnh vệ tinh tự ghép từ dịch vụ khác (vệ tinh Google CHỈ qua lệnh streetmap khi người dùng đã nhập Google Maps API key trong Cài đặt — app tự dùng, ghi nguồn © Google).
**Chữ nhấn (keyword) KHÔNG đè ảnh / bản đồ:** app tự dời viên chữ lên trên / xuống dưới ảnh; đừng đặt ry vào giữa ảnh.
Ảnh đã nói đủ thì bỏ chữ nhấn. **Icon tiền = XẤP TIỀN** (`3d:f-dollar-banknote`), không bao giờ túi tiền (app tự đổi).
**Chữ động (kinetic) đọc thành MỘT câu:** 2–3 dòng nối nhau đúng thứ tự lời (vd "LƯU VIDEO / THEO DÕI KÊNH"), mỗi dòng ≤ 3 từ,
`hl` là MỘT cụm liền trong dòng (không tô lẻ từng chữ), không dòng rời không nghĩa; cùng cỡ, gọn ~70% bề ngang (app tự chỉnh).

## Đầu vào và mặc định

- Nhận file âm thanh (WAV/MP3/M4A/AAC/FLAC/OGG) hoặc file video (chỉ lấy tiếng); kiểm tra định dạng thực tế, thời lượng, số kênh và khả năng giải mã.
- Nhận tùy chọn: transcript chuẩn, ảnh/video dự án, bản đồ, logo, font, màu thương hiệu, nguồn số liệu, tỉ lệ khung hình và thư mục dự án cũ.
- Nếu thiếu voice, chỉ yêu cầu file voice. Không tự tạo TTS: tạo giọng đọc thuộc giai đoạn 2, cần yêu cầu riêng.
- Mặc định xuất hai bản: dọc 9:16 1080×1920 và ngang 16:9 1920×1080, 30 fps, MP4 H.264/AAC (chỉ một bản khi người dùng nói “Dựng dọc”/“Dựng ngang”); coi đây là mặc định triển khai có thể đổi, không phải thông số đã đo từ video mẫu.
- Dùng tiếng Việt đúng dấu. Ưu tiên font người dùng cung cấp; nếu không có, chọn font tiếng Việt có quyền sử dụng và thực sự có trong môi trường. Không đoán tên font gốc từ ảnh raster.
- Chọn một palette thống nhất cho cả video. Chọn tối đa hai họ font, dùng weight/style để phân cấp. Không đổi màu thương hiệu tùy tiện giữa các cảnh.
- Chỉ xuất file; không tự đăng mạng xã hội. Tuân thủ giới hạn chi phí/công cụ của môi trường. Chế độ tự động không thay thế các quyền truy cập hoặc xác nhận bắt buộc của nhà cung cấp.

## Quy trình tự động

### 1. Kiểm tra năng lực và nguồn

Xác định công cụ có thể thực sự đọc media, nhận dạng tiếng nói, tạo/nhập tài nguyên, dựng layer và render. Ưu tiên renderer có timeline và đối tượng chỉnh sửa được. Không dùng mô hình sinh video để vẽ chữ, logo, bản đồ hay biểu đồ cần chính xác. Có thể dùng công cụ sinh ảnh cho minh họa khái niệm được phép, theo hướng dẫn công cụ đang có.

Nếu có pipeline khả dụng, chạy đến final. Nếu không có renderer hoặc quyền thực thi cần thiết, báo chính xác thành phần thiếu, giữ lại storyboard/tài nguyên đã làm và không gọi bản kế hoạch là video hoàn chỉnh. Không tự xây một app lớn khi người dùng chỉ yêu cầu dựng video.

### 1b. Giọng đọc của MỘT BÀI BÁO (từ 2.5.11)
Người dùng gắn LINK bài báo (hoặc nội dung bài có link nguồn) vào ô kịch bản của file giọng → app đã đọc bài (`article.json` + ảnh +
ảnh chụp trang `assets_web/_bao/`) và lấy chữ phụ đề theo chữ trong bài (tên riêng, số). Dựng theo **khuôn tin tức** như skill
text-to-video mục 5e: `K.news()`, `s.news_open()`, `K.news_bar()`, `s.news_page(i, t)` đúng đoạn đang đọc, `s.news_end(t)`.
Giọng không hay → người dùng bấm “Đọc lại bằng giọng AI” (app chuyển việc sang Text to Video, cùng bài báo).

### 2. Đọc voice và chia ý

Tạo transcript có thời gian theo từ/cụm; đối chiếu transcript người dùng nếu có. Kiểm tra tên dự án, địa danh, đơn vị, số tiền, phần trăm, từ phủ định và điều kiện. Không lấy lỗi ASR làm nội dung đúng. Nếu chưa xác minh được chữ, tránh dùng chữ đó làm headline và ghi lại giới hạn; giữ voice nguyên trạng.

Chia voice thành các nhịp ý: giới thiệu, liệt kê, so sánh, quy trình, nguyên nhân, bằng chứng, kết luận. Giữ câu nói và thứ tự gốc. Chỉ cắt bằng `clean` (vấp, lắp bắp, từ đệm, khoảng lặng thừa — xem `references/voice-cleanup.md`); không bỏ câu, không xếp lại hook, không tự tăng tốc khi người dùng không yêu cầu. Tạo sức hút mở đầu bằng hình, text và chuyển động trong đúng lời mở đầu có sẵn. Không tự thêm CTA hoặc lời khẳng định ngoài voice.

### 3. Lập storyboard nội bộ

Cho mỗi đoạn, ghi: ý nghĩa, từ/cụm neo thời gian, hình thức minh họa, trạng thái đầu, chuỗi hành động, trạng thái cuối, bố cục, tài nguyên, camera, text, âm thanh và nối cảnh.

Chọn hình thức dựa trên quan hệ cần giải thích:
- Liệt kê: thẻ/nút xuất hiện tuần tự trong bố cục có sẵn chỗ trống.
- So sánh: hai đối tượng trên cùng tiêu chí; giữ nền và thang đo nhất quán.
- Quy trình/dòng di chuyển: các nút và đường đi có hướng rõ ràng.
- Địa lý: bản đồ thật, điểm và tuyến có căn cứ.
- Số liệu: biểu đồ có đơn vị, nguồn; phân biệt số liệu thật với minh họa khái niệm.
- Nhấn ý trừu tượng: chữ nhấn và ẩn dụ hình ảnh phù hợp.

Thiết kế cảnh theo diễn tiến của ý thay vì thay hình ngẫu nhiên theo từng từ. Với các ý liên quan, giữ cùng không gian và di chuyển tiêu điểm. Không ép mọi câu vào cùng một template. Không bắt buộc nhồi cả ba phong cách trong clip ngắn.

### 4. Chuẩn bị tài nguyên

Lập manifest tài nguyên: id, loại, nguồn, tác giả/quyền dùng nếu biết, quan hệ với nội dung, trạng thái xác minh và nơi dùng. Ưu tiên file người dùng cung cấp và nguồn chính thức. Thực hiện chính sách trong `references/real-estate-assets.md`.

Khi thiếu tài nguyên thật, tìm nguồn phù hợp bằng công cụ khả dụng. Nếu chưa xác minh được, thay bằng text hoặc sơ đồ khái niệm trung tính; bỏ phần minh họa mang tính khẳng định chưa có nguồn. Ghi vào báo cáo cuối, không tự tạo dự án, tọa độ, đường đi, giá hoặc chứng cứ.

### 5. Dựng hình và motion

Tạo các đối tượng riêng: text, shape, ảnh, mask, đường nối, bản đồ, biểu đồ, camera. Giữ ID ổn định để sửa sau này. Dựng bố cục tĩnh trước, rồi diễn hoạt từng bước và kiểm tra ở trạng thái bắt đầu/giữa/kết thúc.

Gắn chuyển động vào thời điểm voice nhắc ý; dành đủ thời gian giữ cho người xem hiểu. Dùng chuyển động shape/camera có liên hệ giữa hai cảnh. Dùng nhòe khi đang di chuyển nhanh, đưa chữ về rõ nét ở trạng thái đọc. Hạn chế flash và rung; ưu tiên khả năng đọc và mạch giải thích.

Đối với clip chỉ voice, dùng toàn bộ khung để kể chuyện. Không tự thêm người dẫn. Nếu người dùng có người thật trong cảnh: text/hình trên đầu nằm sau lớp nhân vật; text/hình từ ngực xuống nằm trước; tránh che mặt, miệng và dữ liệu cần đọc.

### 6. Âm thanh

Giữ voice làm lớp ưu tiên. Không đổi cao độ/âm sắc giọng; chỉnh nhịp chỉ qua `clean` (cắt vấp/lặng) và `speed` (khi được yêu cầu). Luôn giữ bản gốc.

Gắn SFX rất thưa vào điểm nhấn thật: số chạm đích, từ khóa chốt, đường nối hoàn tất; KHÔNG gắn vào chuyển cảnh. Chọn âm thanh có quyền sử dụng và đã kiểm tra. Không gắn SFX vào mọi từ hoặc mọi đối tượng. Để khoảng nghỉ và tự động giảm nhạc nền dưới voice nếu dùng nhạc. Kiểm tra peak, clipping và chồng âm; không khẳng định cân bằng âm nghe tốt chỉ từ waveform.

Chưa có xác minh nghe trực tiếp SFX của bốn video tham khảo. Coi whoosh/click/pop/impact là đề xuất thiết kế, không phải bản sao âm thanh đã nhận dạng. Nếu môi trường không nghe được, kiểm tra kỹ thuật được đến đâu ghi rõ đến đó, không bịa nhận định âm sắc.

### 6b. Quy tắc cứng v1.1 (renderer + QA đã thực thi)

- Chữ: đặt `max_w` + `keep` cho thuật ngữ/tên riêng; renderer ngắt dòng theo nghĩa ở cỡ gốc rồi chốt; `word_times` đủ mốc cho mọi từ.
- Mỗi cảnh: xuất hiện → hành động/nhấn mạnh → tiếp nhận → chuyển tiếp; các bước chồng thời gian; khoảng dừng để đọc là chủ đích (không drift giả).
- Một trọng tâm thị giác mỗi cảnh; nhánh được chọn → dựng lại thành cảnh chi tiết, không zoom cả sơ đồ cũ.
- Bản đồ: nhãn có `lod`; tên tuyến dùng `routelabel`; tuyến đang nói nổi bật, tuyến cũ giảm nhấn; hai tuyến gần nhau khác ≥ 2 thuộc tính.
- Chữ trên bản đồ/ảnh: `plate: "auto"`. Không hộp màu gần nền.
- Không biểu đồ/cột gợi tỷ lệ khi không có số; không sơ đồ vòng khi quan hệ không phải vòng; không trình bày lời quảng bá như lời chứng thực khách hàng.
- SFX thưa, chỉ ở điểm nhấn (click điểm đến, impact thông điệp); chuyển cảnh / chuyển vùng im lặng.

### 7. Tự kiểm tra, sửa, xuất

Chạy `check <dự-án>` → `check --deep` → `render`; đọc `qa.json`; xem `sheet.jpg` và ảnh liên tiếp quanh chuyển cảnh. Lỗi chặn bàn giao liệt kê trong `references/timeline-and-qa.md`. Lặp sửa – dựng tới khi `qa.json.status` đạt và không còn lỗi khi xem bằng mắt.

Áp dụng `references/timeline-and-qa.md`. Render preview nội bộ, kiểm tra và sửa lỗi có bằng chứng; không đưa bước duyệt thành điểm dừng. Xuất MP4 chỉ khi renderer hoàn tất và file giải mã được. Giữ dự án có thể chỉnh, timeline, transcript và manifest cùng phiên bản đầu ra.

Gửi final kèm mô tả ngắn và các giới hạn thực sự còn tồn tại. Không tuyên bố mọi kiểm tra đều đạt nếu chưa thực hiện. Nếu lỗi chặn tính đúng đắn còn tồn tại, ghi trạng thái chưa hoàn tất và giải thích cụ thể.

## Sửa theo câu tự nhiên

Nhận yêu cầu như “15–20 giây chữ nhỏ”, “giảm SFX”, “đổi cảnh này sang bản đồ”. Ánh xạ vào scene/object ID và khoảng thời gian; giữ các phần không bị ảnh hưởng. Tăng phiên bản, lưu bản trước, cập nhật manifest/timeline và render lại. Không chép đè voice gốc. Chỉ hỏi lại khi tham chiếu mơ hồ có thể gây sửa nhầm quan trọng; các lựa chọn thiết kế thông thường tự quyết định.
