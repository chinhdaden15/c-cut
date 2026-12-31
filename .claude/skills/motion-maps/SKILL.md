---
name: motion-maps
version: 1.0.9
description: Video giới thiệu DỰ ÁN BẤT ĐỘNG SẢN dọc 9:16 — bản đồ vệ tinh thật (ranh dự án dò sát mép đất, tuyến đường OSM, nút giao / ga / cầu), hoặc kiểu 3D (toà tháp mọc trên bản đồ theo mặt bằng thật, mở tầng, chọn căn, ngày → đêm), xen motion graphic toàn màn cho thông tin không cần bản đồ (thương vụ, thông số, tiến độ), flycam thật, phụ đề theo giọng, hiệu ứng âm thanh không nhạc. Nhận kịch bản, file voice, link bài báo / link dự án hoặc text gõ tay. Dùng khi chủ đề là một dự án / khu đô thị / vùng đất cụ thể (Text to Video hoặc Voice to Motion gặp chủ đề BĐS sẽ chuyển sang đây).
---

# Motion Maps — bản đồ vệ tinh + motion graphic (dự án BĐS)

**Trước tiên:** đọc `<ROOT>/tools/motion_maps/ready.json`. Chưa có → chạy `python .claude/skills/motion-maps/scripts/setup.py`
(cài Remotion ghim phiên bản + Chrome dựng hình + tải bản đồ nền Việt Nam / TP.HCM / Hà Nội / Đà Nẵng; app thường đã chạy sẵn lúc cài).
Lỗi mạng → báo người dùng, chạy lại sau (phần đã tải được giữ lại).

Mẫu đã duyệt: Palm River – Palm City (12/2026), Vinhomes Green Paradise, đất nền Cần Giờ.
Ví dụ đầy đủ, chạy được: `references/vi-du-palm-river/` (lời, dữ liệu, composition, phụ đề, SFX).

**Hai kiểu dựng, chọn ngay sau khi có lời + giọng:**
**Lời nhắc tới một khu căn hộ / toà tháp → TỰ TÌM MẶT BẰNG TRƯỚC, video dài hay ngắn cũng vậy** (`python -m thagent.mat_bang`, `references/3d/du-lieu.md` §2).
Người dùng không phải gửi gì; app không xuất bản 2D khi chưa có kết luận tìm mặt bằng.
- **3D** (`Khu3D`, §7): có MẶT BẰNG TẦNG THẬT và lời chủ yếu nói về chính dự án (tới ~90 giây). Mẫu đã duyệt: Palm Heights, Palm River (12/2026).
- **Ghép** (`DuAn` + đoạn `Khu3D`, §7b): có mặt bằng tầng thật nhưng lời còn nhiều phần khác (hạ tầng, thị trường, so sánh) hoặc dài hơn ~90 giây.
- **2D** (`DuAn`, §1–5): đất nền, cả khu đô thị / hạ tầng vùng, hoặc đã tìm đủ mà không có mặt bằng tầng thật.

## 1. Đầu vào — nhận MỌI kiểu, quy về cùng một bộ `loi.txt` + `voice.wav` + `transcript.json`
| Người dùng gửi | Làm |
|---|---|
| **File voice / video** (mp3/wav/m4a/mp4…) — style Motion Maps trong app | App đã chép lời sẵn: `voice.wav` + `transcript.json` → soát tên riêng / số rồi dùng. Chạy tay: dùng nguyên giọng. Chép lời: `thagent.transcribe.transcribe(wav16, vocab=[tên riêng], language="vi")` → transcript.json (words: text/start/end). Lời = bản chép lời đã soát tên riêng. |
| **Kịch bản** (txt/docx/pdf/md) | App (Text to Video) đã đọc sẵn `voice.wav`, `transcript.json`, `script.txt` → dùng thẳng. Chạy tay: `scripts/make_voice.py loi.txt <voice_id> 1.1 "Tên1,Tên2"`. |
| **Link bài báo** | `.venv/bin/python -m thagent.article fetch <link>` (hoặc `prepare <dự-án> <link>` để lấy ảnh). Viết lời 70–95 giây từ bài, ghi nguồn. Trang chặn / trả phí → báo người dùng dán nội dung, không vượt tường phí. |
| **Link trang dự án** | Đọc trang (article fetch / WebFetch) lấy tên, vị trí, quy mô, chủ đầu tư, tiến độ; ĐỐI CHIẾU ít nhất 1 nguồn báo chí (trang chủ đầu tư hay phóng đại). Viết lời như trên. |
| **Text gõ tay / yêu cầu ngắn** ("làm video Palm River") | Tự nghiên cứu (báo chí chính thống: VnExpress, Tuổi Trẻ, Thanh Niên, VIR, Tiền Phong, cổng thông tin nhà nước) → viết lời → đọc giọng. |

Viết lời: KHÔNG nói giá bán (trừ khi người dùng yêu cầu); nói hạ tầng, tiền (vốn, thương vụ), dự án xung quanh, tiến độ. Số liệu một nguồn → "khoảng", "dự kiến";
tỷ lệ % chỉ có ở trang môi giới → bỏ. Tên tiếng Anh viết bình thường, KHÔNG để trong `[ ]` (app bỏ chữ trong ngoặc vuông khi đọc); viết tắt là từ đọc liền (SOHO) app tự đọc liền; viết "héc-ta", "ki-lô-mét".

## 2. Chia cảnh: BẢN ĐỒ ~60–70% · MOTION GRAPHIC ~30–40%
- **Bản đồ** chỉ khi câu nói về VỊ TRÍ / khoảng cách / hạ tầng trên mặt đất: ranh dự án, "nằm trong khúc sông", "sát cao tốc", nút giao, ga metro,
  cầu, dự án lân cận. Trên bản đồ phải CÓ CHUYỆN XẢY RA: trim đường (cao tốc, lộ trình OSM), khoanh vùng (ranh + fill gradient dọc), zoom camera,
  nhãn pill trên điểm. Bản đồ đứng yên với vài chữ = hỏng.
- **Motion graphic toàn màn** (nền xanh tím than + lưới mảnh + quầng sáng nhấn, KHÔNG đen tuyền) cho thông tin không cần bản đồ: thương vụ / vốn
  (vòng %, số đếm, hộp "chủ cũ → chủ mới"), thông số (cột tháp mọc lên × số tầng, lịch ngày khởi công, ô vuông so sánh diện tích),
  đội tư vấn / đối tác (hàng thẻ trượt vào từng cái), câu chốt cuối.
- **Flycam / video thật** mở đầu và đoạn "tiến độ" (ưu tiên video công trường thật → ảnh thật → không có thì không bịa).

## 2b. Chuyển cảnh và chữ KHÔNG GIẬT (bị chê "chữ cứ to nhỏ giật", "đang bản đồ tự nhiên nhảy qua motion graphic, bị vội")
- **Bản đồ ↔ MG:** bọc cả lớp bản đồ (ảnh vệ tinh, đường, nhãn, tiêu đề, thẻ) trong `<NenMap t mg={các đoạn MG}>`, mỗi cảnh MG trong `<CanhMG t a b>`
  (`kit/chuyen.tsx`): bản đồ lùi mờ dần 0,7 giây trong lúc cảnh MG hiện lên. KHÔNG loé trắng, KHÔNG vệt sáng quét, KHÔNG cắt thẳng, cảnh MG không tự mờ thêm lần nữa.
- **Đủ thời gian xem:** ảnh `PinPhoto` / nhãn cuối phải đứng trọn vẹn ≥ 1,6 giây rồi mới sang MG: mốc vào MG = `sauAnh(mốc lời, mốc ảnh hiện)`. Tiêu đề, thẻ, ảnh của
  đoạn bản đồ để `b` = mốc vào MG + 1 (để `NenMap` tự làm mờ, không tắt trước). Đoạn bản đồ nằm giữa hai cảnh MG phải ≥ 1,4 giây nhìn rõ; ngắn hơn thì bỏ bản đồ, nối hai MG bằng `noi`.
- **Chữ / thẻ / ảnh có chữ vào cảnh:** chỉ mờ dần + trượt nhẹ (24–46 px) hoặc mở mép (`clipPath`). KHÔNG `scale` chữ, không nảy quá đích, không tự viết `Easing.bezier` có số > 1.
- **Nhãn bám bản đồ:** đặt bằng `neo(x, y)` (lib.tsx) như `MapLabel` / `PinPhoto`, KHÔNG dùng `left` / `top` lẻ px (chữ rung theo từng px khi máy quay trượt).

## 3. Thẻ thông tin — TO, TỪNG CÁI MỘT (lỗi bị chê: popup nhỏ, nhiều cái cùng lúc, sát nhau → rối mắt)
- Trên bản đồ: MỘT khe thẻ duy nhất ngay dưới tiêu đề — `GlassPops` (src/kit/popup.tsx): thẻ KÍNH MỜ (nhìn xuyên bản đồ, viền sáng mảnh,
  huy hiệu icon tròn màu dự án, kicker có gạch chân chạy, vệt sáng lướt khi hiện), chữ 50 px; thẻ mới THAY thẻ cũ đúng lúc chữ
  được đọc. Không xếp hàng chip. (Thẻ phẳng viền phát sáng kiểu cũ bị chê "không đẹp".)
- **Callout** (`kit/ghim.tsx`, kiểu + màu theo mẫu người dùng gửi: nền xanh ngọc → xanh đậm, viền sáng mảnh): khai MỌI callout trong một mảng `GHIMS: MucGhim[]` của DuAn.tsx
  (`{p, a, b, ten, dan, anh?, icon?, w?}`; `anh` = khung ẢNH THẬT có đuôi chỉ đúng điểm, không có = nhãn + ghim), quãng đường → `duong` (`{tu, den, chu: "≈ 12 phút · 5 km", a, b}`) rồi vẽ bằng MỘT `<CumGhim>`:
  bộ này tự dàn chỗ (không đè nhau, hở nhau, không che ghim); luôn truyền `giu={[LOT]}` (các ranh lô đang khoanh) để thẻ không che khu đất. KHÔNG tự đặt left / top cho callout, không vẽ `PinPhoto` / `MapLabel` lẻ cạnh `CumGhim`. Mỗi điểm hạ tầng / dự án lân cận / phân khu đã có (vd Palm Residence,
  Palm Heights) đều có callout; hai khung ảnh gần nhau thì cho hiện LẦN LƯỢT. Ảnh: Wikimedia Commons
  (ghi tác giả / giấy phép) → ảnh báo chí (og:image, ghi tên báo ở chân video). Không dùng ảnh phối cảnh 3D cho công trình đã / đang xây.
- Nhãn pill ngắn chỉ cho điểm phụ; không lặp lại con số đã có trên thẻ.
- MG: mỗi pha một ý lớn ở giữa, cách nhau ≥ 80 px; pha sau thay pha trước.
- Chữ KHÔNG tràn khung (dùng `fitSize`); mọi chữ / thẻ / phụ đề trong vùng an toàn x 60–960, y 210–1480; phụ đề ở dải 1305–1475.

## 3a. Chữ tiêu đề / nhãn
- Bộ chữ chung mọi skill: `gradText(grad)` + `leadText` + `fitDisplay` trong `lib.tsx` (Anton IN HOA gradient dọc + glow, Playfair nghiêng, không vạch). Màu gradient: `gold` / mặc định = màu của video do app ghi (`src/mau.json`), `vang` = vàng thật.
- Khoảng cách chữ dẫn / chữ chính / dòng phụ: dùng `satDuoi(...)` trong `lib.tsx` (đo mực thật, dòng nhỏ sát chữ chính, dấu không đè) — KHÔNG đặt marginTop đoán tay.
- Chữ dẫn cùng hàng chữ chính (canh chân chữ) là mặc định; khi phải xếp chữ dẫn lên trên thì đứng SÁT chữ chính (hở ≈ 0,1 cỡ chữ dẫn) — `gradText` đã tự chừa chỗ cho dấu (trên .36em, dưới .32em, bù bằng lề âm): KHÔNG ghi đè `padding` nhỏ hơn, không đặt chữ trong khối `overflow: hidden` / `clipPath` sát chữ — dấu ngã, hỏi, sắc, huyền, nặng sẽ bị cắt nửa.
- Nhãn / thẻ bám bản đồ phải DÍNH CỨNG vào điểm mặt đất: truyền `p0` (vị trí lúc hiện, `makeProjector(camAt(CAM, a))`) cho `PinPhoto` / `MapLabel` — bố cục (trên ghim / sang bên, kẹp vùng an toàn) chốt một lần, không quyết lại mỗi khung (lỗi "chữ chạy lung tung"). Neo nhãn vùng / tuyến là một điểm mặt đất cố định, không phải đỉnh / phần tử giữa của điểm đã chiếu.

## 3b. Màu & nền bản đồ
- **Màu dự án = màu nhận diện của chủ đầu tư** (logo, website: Palm City = xanh lá `#4ade80`, hằng `BRAND`) CHỈ cho pop-up, callout,
  đường khoanh vị trí dự án. KHÔNG vàng / cam cho thẻ. Chữ tiêu đề / số nhấn gradient vàng thì được, nhưng đồng bộ.
- **Tuyến đường** (cao tốc, metro, đường nối tới dự án lân cận) = DẢI ĐƯỜNG MÀU VÀNG `ROAD #fbbf24` bằng `road()` trong DuAn.tsx: vẽ theo
  hình học OSM thật (không nét thẳng), có viền màu + quầng, lòng đường tối, vạch giữa đứt, chấm sáng chạy dọc tuyến; bề rộng theo mét thật.
- **Nền vệ tinh SÁNG, TƯƠI** (cây xanh, sông xanh, ban ngày): luôn vẽ bằng `<NenVeTinh cam plates textures mo={mapFx} />` (`kit/nen.tsx`). KHÔNG tự viết
  `filter` giảm màu, KHÔNG phủ dải đen / nâu trên dưới hay viền tối quanh khung (app chặn xuất): quầng dịu sau tiêu đề và phụ đề đã có sẵn; lúc không có tiêu đề thì `tieuDe={0}`.
- Đoạn bản đồ có thẻ to đè lên → `mapFx` 0→1 (chỉ dịu nhẹ). KHÔNG làm mờ (blur) bản đồ — bị chê "mờ, chất lượng thấp".

## 3c. Footage
- Ưu tiên VIDEO DỌC thật (Shorts 1080×1920 của chủ đầu tư / kênh tiến độ). Không có → bản NGANG 4K (`yt-dlp -f 313` hoặc cao nhất,
  `--download-sections "*a-b"` chỉ tải đoạn cần) rồi cắt `crop=1215:2160:(iw-1215)*x:0,scale=1080:1920:flags=lanczos` — KHÔNG phóng bản 1080p
  ngang lên khung dọc (mờ, nhiễu). Video phối cảnh 3D có chữ / logo in sẵn không phải cảnh thật → không dùng làm "flycam".

## 4. Bản đồ phải ĐÚNG (dự án thật)
- Khung bản đồ ra tới cấp vùng / cả nước (thấy Biển Đông) → BẮT BUỘC thấy Hoàng Sa, Trường Sa (lớp vector Việt Nam đã kèm, không tắt lớp này, soát ảnh tĩnh). Cảnh custom / SVG tự viết theo `../voice-to-motion/references/custom-scenes.md`.
- Ảnh vệ tinh Esri: `rmap/tools/plate.py <vùng>_<lớp> <lat> <lon> <nửa_rộng_km> <nửa_cao_km> <zoom>`. Tên kết thúc bằng lớp:
  base | wide | city | mid | near | lot | fine (thứ tự vẽ dưới → trên; lớp trên mờ viền hoà vào lớp dưới).
  **Độ nét: mét/px của ảnh phải ≤ mét/px trên màn** ở mọi cỡ camera, nếu không ảnh bị phóng → mờ. Mét/px trên màn ≈ `d × 0.00028`
  (d = khoảng cách camera); mét/px ảnh ≈ 156543·cos(lat)/2^zoom (z13 19 m · z15 4.7 m · z16 2.4 m · z17 1.2 m · z18 0.6 m · z19 0.3 m).
  Vd Palm River: city z15 (toàn khu Đông, d≈33 000), near z17 ±3 km (d 4 000–13 000), lot z18, fine z19 ±0,55 km (d≈1 400) — làm nét
  `UnsharpMask(1.4, 70, 2)` sau khi tải (`references/vi-du-palm-river/hd_plates.py`). Bản đồ nền đã cài sẵn: vn_base (z8), hcm_wide,
  hanoi_wide, danang_wide (z13) — dùng cho cảnh toàn quốc / toàn thành phố, không cần tải.
- Toạ độ: OSM (geocode / Overpass `scripts/osm.py`), KHÔNG tự nhớ toạ độ. Nút giao, cầu, cao tốc lấy hình học OSM.
- **Địa danh có tên trong lời (BẮT BUỘC từng cái, không được bỏ thành thẻ chữ):** phân khu / dự án lân cận đã công bố (vd Masteri Grand View),
  phố thương mại (SOHO), trường, sân vận động, TTTM, ga… Lần lượt:
  1. `python scripts/osm.py find <out.json> "<tên>|<tên tiếng Anh>|<tên viết liền>" <lat> <lon> 3000` — tính cả trạm xe buýt / điểm mang tên nó
     ("The Global City - Soho Art Avenue" = vị trí phố SOHO);
  2. không có trên OSM (dự án mới) → THÔNG TIN VỊ TRÍ TRÊN GOOGLE / BÁO: WebSearch "<tên> vị trí" / "<tên> địa chỉ" / "mặt bằng tổng thể
     <khu đô thị>" → đọc mô tả ("góc đường Đỗ Xuân Hợp và Liên Phường", "mặt tiền đường X", "cạnh công viên Y"), link Google Maps trong
     bài (toạ độ dạng `@10.80,106.77` hoặc `!3d10.80!4d106.77`), ảnh mặt bằng của chủ đầu tư → đổi thành toạ độ thật:
     `python scripts/osm.py corner <out.json> "<đường X>" "<đường Y>" <lat> <lon>` (giao lộ hai đường) hoặc `find` (điểm / công viên).
     Vd Masteri Grand View: báo ghi "góc Đỗ Xuân Hợp × Liên Phường" → corner ra 10.8038,106.7784 = cụm tháp ở góc đó trên ảnh vệ tinh;
  2b. ĐỐI CHIẾU ảnh vệ tinh: vẽ điểm lên plate (`tgc_lot`…) và Read — phải thấy đúng công trình (tháp đổ bóng, dãy nhà phố, công trường)
     rồi mới khoanh lô theo mép đất thấy trên ảnh; ghi nguồn mô tả + cách suy ra vào result.json "checked";
  3. KHOANH LÔ = PEN TOOL BÁM ĐƯỜNG — `scripts/lot.py` (không ước chừng hình bao quanh nhà, không dò trên ảnh thu nhỏ):
     a. `lot.py osm <rmap> <plate_z18> roads.json` (lưới đường OSM trong plate) → `lot.py crop … <lat> <lon> c.jpg 300 roads.json` → Read:
        ảnh GỐC + lưới px + tim đường OSM; xác định CON ĐƯỜNG BAO quanh lô / khu;
     b. ghi `rough.json` = điểm neo đặt ở các NGÃ GIAO của đường bao (theo vòng; khu có bậc thì thêm neo ở bậc) →
        `lot.py snap … rough.json roads.json lots.json --inset=<m>`: neo hít vào nút giao, ranh chạy THEO ĐÚNG đường giữa hai neo,
        tự bỏ răng cưa ở nút giao; `--inset` ≈ nửa lòng đường (lô cao tầng 6–10, khu nhà phố 4–6) để ranh nằm MÉP VỈA HÈ — hai lô hai
        bên một con đường KHÔNG được chạm nhau giữa đường;
     c. `lot.py check … lots.json chk.jpg roads.json [--khu]` → Read soi TỪNG CẠNH (không lấn lòng đường / dải cây, không cắt dãy nhà,
        không ôm đất trống; lô đơn: báo LỖI khi lấn đường quá nửa lòng + 3 m) → `lots_local.json` = toạ độ mét cho duan.json (`areas`).
     Nhà cao tầng trên ảnh vệ tinh NGẢ (nóc lệch khỏi chân) → bám ĐƯỜNG / hàng rào, không bám nóc nhà. Lô không giáp đường (đất trống
     giữa khu) mới dò tay trên ảnh gốc (`crop`) rồi `check`.
     Không tô dải đường OSM dày đè lên ranh lô (hình học OSM lệch ảnh vệ tinh vài mét → trông như lô lệch); chỉ biết điểm → ghim `PinPhoto`. Cả hai đều có callout ẢNH THẬT của nơi đó (ảnh báo /
     chủ đầu tư, ghi nguồn chân video) — tiện ích đã xây (SOHO, TTTM, trường) phải ảnh thật, không phối cảnh;
  4. tìm hết các bước mà vẫn không định vị được → cảnh motion graphic toàn màn có ẢNH THẬT của nơi đó (không chỉ thẻ chữ + icon), ghi lý do vào
     result.json "blocked". "Không có toạ độ" chưa qua bước 1–2b là LỖI.
- Ảnh tĩnh: chụp một lượt CẢ video và Read trước khi ghi plan_ready.json — kể cả khi app nhắc chốt (lời nhắc chốt không miễn bước này).
- **Ranh dự án dò tay trên tấm lot**: vẽ lên ảnh phóng to 2–4× có lưới (cách làm trong `vi-du-palm-river/prep_pr2.py`), dò SÁT MÉP ĐẤT:
  mép nước sông, mép đường — không bo tròn cả khối, KHÔNG lấn lên đường chung. Phân khu con (vd Palm River) dò phía TRONG mép đường nội khu
  và kiểm diện tích (shoelace) khớp số công bố ±10%. Đối chiếu flycam để chọn đúng lô (ghim bản đồ của chủ đầu tư có thể sai).
- Có mặt bằng quy hoạch 2D công bố → dán lên đất bằng homography (khớp đường bờ OSM, như dự án Cần Giờ); chỉ có phối cảnh 3D → không dán.
- Nét ranh: viền 7 px + quầng 26 px; phân khu con 5 px + quầng 14 px (nét mảnh bị chê "nhỏ").

## 5. Quy trình dựng
1. `python .claude/skills/motion-maps/scripts/new_project.py <pdir>` → `<pdir>/rmap` (src, tools, public riêng; node_modules, bản đồ nền,
   kho ô ảnh dùng chung — KHÔNG npm ci lại). Khuôn `rmap/src/DuAn.tsx` + `duan.json` / `duan_t.json` = bản Palm River đã duyệt (thay dữ liệu).
2. Lời + giọng (§1) → `scripts/make_captions.py transcript.json cues.json rmap/src/duan_t.json` (mốc từ khoá cho từng thẻ / pha MG).
3. Dữ liệu: plate.py ×3, osm.py, script prep riêng (khuôn: `vi-du-palm-river/prep_pr2.py`) → `rmap/src/duan.json`
   (outline, pr_area, places, routes, hw, plates). Footage: yt-dlp `--js-runtimes node`, cắt 1080×1920 → chuỗi JPEG `public/<dự án>/v_*/0001.jpg`
   (KHÔNG dùng OffthreadVideo: compositor lỗi trên macOS < 15). Ghi nguồn flycam ở chân video.
4. Sửa `rmap/src/DuAn.tsx` (khuôn = bản Palm River đã duyệt): CAM (camera từng đoạn), `SEG` (đoạn MG, theo §2b), `GlassPops` từng đoạn bản đồ, `GHIMS` (callout từng điểm, có `anh` thật),
   cảnh MG (DealScene / SpecScene / TeamScene — viết lại cho nội dung mới), Punch mở / kết, chân trang nguồn.
5. **Ảnh tĩnh mọi cảnh trước khi render** (có cả khung GIỮA mỗi chỗ chuyển bản đồ ↔ MG) (`scripts/render.py <pdir>/rmap DuAn --still <frame> x.jpg`), Read từng ảnh (xem cả bản 100%
   một vùng để soát độ nét bản đồ), sửa hết rồi mới render 1 lần. Soát khối đè / dính nhau, chữ vắt mép khối: `… render.py <pdir>/rmap DuAn --soat` (kiểu 3D: `Khu3D --soat`) phải báo ĐẠT. Kiểm kiểu: `.venv/bin/python .claude/skills/motion-maps/scripts/render.py <pdir>/rmap --typecheck`.
6. SFX MỀM (`rmap/public/sfx_soft`, tự tổng hợp bằng `scripts/sfx_soft.py`): `scripts/mix_sfx.py voice.wav sfx.json voice_sfx.wav`.
   ĐỔI CẢNH, THẺ HIỆN, MÁY QUAY BAY: IM LẶNG (người dùng chốt 2026-12-28: tiếng chuyển cảnh nghe điếc tai) — không whoosh_* / air_*, script bỏ nếu còn.
   Chỉ vài điểm nhấn thật: tap_0..3 (gõ gỗ trầm) cho 1–2 nhãn / khối quan trọng, glass_0/1 khi số quan trọng chạm đích, end_0 một lần ở cảnh kết.
   Cách nhau ≥ 3 s, ≤ 1 tiếng / 6 s, âm lượng 0.10–0.2, xoay vòng biến thể. KHÔNG "pop" chói, KHÔNG nhạc nền.
7. `python .claude/skills/motion-maps/scripts/render.py <pdir>/rmap DuAn voice_sfx.wav <pdir>/out.mp4` (chạy nền, ~10 phút / 80 giây).
8. result.json: outputs, checked (đã xem ảnh tĩnh nào, đã đo diện tích ranh), blocked (nguồn thiếu, số liệu chưa kiểm chứng).

### Trong app C-Cut (style Motion Maps — app gọi bạn với một thư mục dự án)
- Lệnh python đúng dạng `.venv/bin/python …` (không `python`, không `node` trực tiếp, không cd, không nối lệnh). Tải flycam: `.venv/bin/python -m yt_dlp …`.
- Làm bước 1–6 (KHÔNG chạy bước 7 render cả video). Xong ghi `<pdir>/plan_ready.json` =
  `{"ready": true, "comp": "DuAn", "audio": "voice_sfx.wav", "formats": ["9x16"], "summary": "<1 câu>"}` → app tự xuất (~10 phút / 80 giây)
  rồi chép ra thư mục xuất của người dùng. App báo lỗi xuất → sửa đúng cảnh lỗi, ảnh tĩnh lại, ghi lại plan_ready.json.
- Góp ý sau khi xuất: chỉ sửa đúng chỗ được góp ý, ảnh tĩnh cảnh đó, ghi lại plan_ready.json (app xuất lại).
  Thêm `"doan_sua": [[t0, t1], …]` (giây) = các đoạn hình bị đổi, tính cả chuyển cảnh vào / ra → app chỉ dựng lại đoạn đó. Đổi thứ dùng chung
  (màu, kiểu chữ, nền, bản đồ), đổi độ dài / mốc cảnh hoặc không chắc → bỏ `doan_sua`, app dựng lại cả video.
- Kiểu 3D: `plan_ready.json` ghi `"comp": "Khu3D"`, chỉ sau khi `m3d.py chot` báo xong (§7).

## 5b. Clip bản đồ NGẮN chèn vào video khác (Talking Head / Voice to Motion)
Lệnh: `.venv/bin/python -m thagent.motion_maps clip <pdir> spec.json <pdir>/assets_web/map_x.mp4 [--still=f1,f2]`.
Composition `MapClip` (kit/src/MapClip.tsx): ảnh vệ tinh sáng rõ, callout nền xanh ngọc → xanh đậm (bộ ghim chung `kit/ghim.tsx`, kiểu đổi theo bộ kiểu của video) tự dàn chỗ, không đè nhau, không che lô đất.
Trong dự án Talking Head, app tự thu nội dung vào vùng trống cạnh ô người nói (`"toan_khung": true` = phủ kín khung, chỉ lúc họ đọc kịch bản). Clip 3D: `.venv/bin/python -m thagent.motion_maps clip3d <pdir> <out.mp4> [--still=…]` sau `m3d.py chot video.json --clip`.
- **spec.json:**
  - `dur`, `plates` (+ `plate_dirs` để link ảnh đã tải), `cam` [{t, x, y, d, pitch, bearing}];
  - `areas` [{pts, at, label, label_at, label_until}] — ranh lô;
  - `lines` [{pts, at, label}] — bờ sông / tuyến, vẽ từ giữa toả ra;
  - `arrows` [{from, to, at, label, label_at, label_pos tip|mid, label_dx}] — hướng view / hướng đi;
  - `waters` [{pts, at, from, label, label_p}] — MẶT NƯỚC sông / rạch tô xanh (polygon OSM natural=water đổi sang mét; gộp một mảng, loang từ `from`). Sông phải tô mặt nước như đường được vẽ, không chỉ kẻ bờ;
  - `goc` [lat, lon] = gốc toạ độ của plates; `tuyen` [{tu: [lat, lon], den: [lat, lon], at, dan: "Ra sân bay", until?}] — ĐƯỜNG ĐI THẬT (OSRM), vẽ vàng chạy từ dự án tới nơi, nhãn tự ghi "≈ 12 phút · 9,1 km" (lúc đường thoáng: ghi rõ ở `title.sub` hoặc `credit`); đừng tự gõ số phút;
  - `links` [{from, to, at, label}] — đường cong nối hai điểm, chỉ khi không cần / không có đường đi thật (vd đường chim bay, metro tương lai);
  - `pins` [{p, at, until?, label, dan?, icon?, anh?}] — `anh` = ẢNH THẬT của nơi đó (đường dẫn trên máy) → khung ảnh có đuôi chỉ đúng điểm, `dan` = dòng nhỏ trên tên; không có ảnh thì nhãn + ghim. Tiện ích được nhắc tên phải có ảnh. Tối đa 2 khung ảnh cùng lúc: đặt `until`,
  - `title` {script, big, sub, grad, at} (chữ dẫn Playfair nghiêng + chữ chính ANTON IN HOA gradient + glow, dòng phụ giãn chữ — không vạch; grad: gold|red|teal|violet|blue|green theo nội dung), `credit`.
- Toạ độ mét cục bộ cùng gốc với plates (`kit/tools/mapdata.py` `Frame`).
- Không phụ đề trong clip: video chủ tự chạy phụ đề.
- Công trình còn quy hoạch, không có trên OSM → không ghim vị trí đoán; chỉ mũi tên hướng theo lời.
- Xem ảnh tĩnh từng pha rồi mới dựng; lúc dựng app tự đo khối đè / dính nhau, còn lỗi thì không dựng.
- Dựng clip không tiếng: `scripts/render.py <rmap> MapClip - out.mp4`.

## 6. Không làm
- Không radar, không hiệu ứng thừa không hợp lời. Không toà nhà / 3D giả: toà 3D chỉ dựng khi có mặt bằng tầng thật (§7), luôn ghi
  "Mô hình 3D minh hoạ". Không nhạc. Không giá bán (trừ khi được yêu cầu).
- Không dùng giọng nhân bản người thật khi chưa được phép (giọng nội bộ chỉ cho demo).

## 7. Motion Maps 3D (khuôn `Khu3D`: nhà mọc trên bản đồ vệ tinh, mở tầng, chọn căn, ngày → đêm)
Đọc `references/3d/du-lieu.md` rồi `references/3d/khuon.md`. Ví dụ đã duyệt, đủ dữ liệu: `references/3d/vi-du-palm-heights/`.
1. `new_project.py <pdir>` như §5 (rmap đã có khuôn 3D + công cụ `rmap/tools/m3d.py`).
2. **Tự tìm mặt bằng** theo du-lieu.md §2 (WebSearch → lệnh `mat_bang tim` kèm link → Read bảng ảnh → `lay` → đối chiếu → `ket_luan`)
   → tìm đủ mà không có mặt bằng tầng thật → kiểu 2D, ghi nơi đã tìm vào result.json "blocked".
3. Dữ liệu: ảnh vệ tinh (`plate.py`) → `plan3d.py` (mặt bằng tầng) → `site3d.py` → `duong_dan.py` + `diem.json` (du-lieu.md §3).
4. `video.json` → `m3d chon` → `m3d kiem` (tới ĐẠT) → `m3d xem` và MỞ ảnh ra soát → `m3d chot` → `plan_ready.json` với `"comp": "Khu3D"`.
   KHÔNG viết / sửa mã trong `rmap/src/`: mọi thứ nằm trong `video.json` và dữ liệu dự án.
5. result.json: `"mat_bang"` (nguồn mặt bằng, đường bao, số tầng), "checked" (ảnh tĩnh đã xem, sai số diện tích căn), "blocked".

### 7b. Ghép đoạn 3D vào video 2D (lời dài / nhiều chủ đề)
1. Làm dữ liệu + `video.json` như §7 cho RIÊNG khúc lời nói về toà nhà (20–45 giây liền nhau): `dai` = độ dài khúc đó, `tu` tính từ đầu khúc, bỏ `loi` (phụ đề do DuAn vẽ).
   `m3d chon` → `m3d kiem` ĐẠT → `m3d xem`, rồi chép `video.json` vào `rmap/src/video3d.json`. KHÔNG chạy `m3d chot` (tiếng trộn theo §5 bước 6).
2. Trong `rmap/src/DuAn.tsx`: `import { Khu3D } from "./Khu3D";` và đặt `<Sequence from={Math.round(T0 * 30)} durationInFrames={Math.round(DAI * 30)}><CanhKhu3D /></Sequence>`
   với `const CanhKhu3D = () => <Khu3D />;`, nằm TRÊN lớp bản đồ / tiêu đề và DƯỚI phụ đề; trong khoảng đó không để tiêu đề, thẻ, ảnh của bản đồ.
   Vào / ra khúc 3D theo §2b (mờ dần 0,7 giây), không cắt thẳng.
3. Ảnh tĩnh cả đầu, giữa, cuối khúc 3D; `plan_ready.json` ghi `"comp": "DuAn"`; ghi `mat_bang ket_luan <pid> dung_2d "ghép đoạn 3D giây a–b"`.
