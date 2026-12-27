---
name: explainer-video
version: 1.0.2
description: >-
  CARTOON — video hoạt hình / giải thích vẽ thuần bằng code (Canvas 2D + Three.js) theo giọng đọc tiếng Việt của app, dựng ĐÚNG một trong
  132 mẫu phong cách người dùng chọn trong thư viện (8 mục: ra mắt sản phẩm, short viral, AI & công nghệ, điều tra & vụ án, kinh tế & bản đồ,
  khoa học & 3D, tư duy & sách, điện ảnh & thiết kế + nhóm YouTube Benchmark, 3D nổi bật), khung 9:16 / 16:9 / cả hai. Phụ đề và tiêu đề
  theo bộ chữ chung C-Cut, tiếng hiệu ứng + nhạc nền tổng hợp. Dùng khi người dùng chọn style "Cartoon" (Text to Video).
---
<!-- Bộ dựng lấy từ github.com/doorlessai/explainer-video (MIT, commit 87e202f, 2026-12-16), chép gọn vào assets/explainer; đã bỏ mục quảng cáo
của bản gốc. Nhiều mẫu học theo cách dựng của các kênh YouTube có thật — CHỈ học cách dựng: không ghi tên / logo / nhân vật / nhạc của kênh lên video. -->

# Cartoon (`explainer-video`)

Video giải thích / hoạt hình **vẽ hoàn toàn bằng code** — không ảnh, không video tải về, không AI sinh hình. Mỗi khung là hàm thuần của thời gian `t`.

## Trong app C-Cut (hợp đồng với app)

Người dùng đã chọn **MỘT mẫu** trong thư viện (xem ảnh động + demo chạy thật) và **khung hình** (9:16, 16:9 hoặc cả hai). App đã làm xong:
kịch bản → **giọng đọc tiếng Việt** `{pdir}/voice.wav` + `transcript.json` (mốc từng chữ) + `script.json` (câu, start/end), và ghi
`{pdir}/ev/ccut.json` = `{dur, style, formats, words:[{text,start,end}], sentences:[{i,text,start,end}]}` (mốc tính từ đầu voice.wav).

**Lỗi tối kỵ: chọn mẫu nào cũng ra cùng một kiểu hình.** Video phải nhìn ra ngay là mẫu người dùng chọn — cùng nền, bảng màu, chất liệu,
nét vẽ, kiểu nhân vật, kiểu chữ trong tranh, cách máy quay và chuyển cảnh như bản demo. Chỉ NỘI DUNG đổi theo lời.

Bạn (Claude) làm:
1. `.venv/bin/python -m thagent.explainer style {pdir}` — mẫu đã chọn (id, tên, mô tả, bảng màu) + khung hình.
2. `.venv/bin/python -m thagent.explainer init {pdir}` — chép **bản demo của đúng mẫu đó** → `{pdir}/ev/index.html` (+ `ev/STYLE.md`).
   Đọc STYLE.md và toàn bộ index.html: hiểu hệ hình (hàm vẽ nhân vật / vật thể, bảng màu, chất liệu, ánh sáng, lưới, máy quay, chuyển cảnh,
   kiểu chữ trong tranh) và cấu trúc màn (`shots` / `SCENES` / mốc thời gian).
3. Đọc lời (script.json) → chia **màn** theo ý (1–2 câu một màn, đổi tiêu điểm hình mỗi 2–3 s). Với từng màn, nghĩ "bản demo sẽ kể ý này
   bằng hình gì" — dùng lại / biến thể các hàm vẽ của demo (đổi vật, số lượng, nhãn, vị trí), thêm hàm mới CÙNG ngôn ngữ hình (cùng màu, nét, chất liệu).
4. Sửa `ev/index.html` (giữ nguyên phần hệ hình, viết lại phần nội dung):
   - Thêm `import { ccutSetup, drawSub, drawHeadline, gradText, FONT, sentenceAt } from "/ccut/ccut.js";` và `const data = await ccutSetup();`
     TRƯỚC `new ExplainerStage(...)`; `duration: data.dur`; lịch màn theo mốc câu / chữ trong `data` (không theo thời lượng demo).
   - **Chữ tiếng Việt**: mọi chữ trên hình là tiếng Việt, dùng font có đủ dấu — giữ TINH THẦN kiểu chữ của demo nhưng đổi họ font sang
     `FONT.title` (Anton, chữ đậm hẹp), `FONT.body` (Be Vietnam Pro, chữ thường / nhãn), `FONT.kicker` (Playfair nghiêng, serif),
     `FONT.speech` (Baloo 2, chữ tròn hoạt hình thay Comic Sans). Không để chữ tiếng Anh của demo, không tên kênh / thương hiệu thật.
   - Phụ đề: `drawSub(st, t, data.words, {hot:[…]})` gọi cuối cùng mỗi khung. Tiêu đề lớn chỉ khi mẫu có kiểu chữ lớn — nếu demo dùng chữ
     theo kiểu riêng (máy đánh chữ, phấn, thư pháp, HUD…) thì giữ kiểu đó với font tiếng Việt, không ép kiểu Anton.
   - `events` (tiếng hiệu ứng) theo mốc của MÌNH; xoá mốc của demo.
5. Kiểm: `.venv/bin/python -m thagent.explainer check {pdir}` → JSON `errors` / `warnings` + bảng ảnh tĩnh `{pdir}/ev_stills_<khung>.jpg`
   (giữa mỗi câu, cho MỖI khung hình đã chọn). Bước kiểm so phân bố màu từng ảnh với cảnh demo gần nhất (`style_match`, cần ≥ 0,65 — vài mẫu đổi màu mạnh có ngưỡng riêng thấp hơn; dựng đúng mẫu ≈ 0,8–0,86) và báo
   **KHÔNG GIỐNG MẪU** nếu lệch. **Read ảnh tĩnh và ảnh demo** (`{pdir}/render/ev_ref_<mẫu>_<khung>/`) — đặt cạnh nhau soát: có ra đúng
   mẫu không, chữ đè nhân vật, dấu tiếng Việt bị cắt, hình trống, hình sai nội dung. Sửa → chạy lại. Tối đa 4 vòng.
   Hai luật chặn khác: **KHÔNG DÙNG HỆ HÌNH CỦA MẪU** (`code_keep` < 0,35 — cảnh phải giữ các hàm vẽ, bảng màu, vật liệu, hằng số của
   demo; viết lại từ đầu theo kiểu riêng sẽ bị chặn; còn dưới 30% hàm / vật / bảng màu ĐẶC TRƯNG riêng của mẫu cũng bị chặn), **ĐANG DÙNG MẪU KHÁC**
   (mã giống một mẫu khác trong thư viện hơn mẫu người dùng chọn — không mượn hàm vẽ của mẫu khác) và **CÒN CHỮ / NỘI DUNG CỦA DEMO** (chữ tiếng Anh / câu thoại / tên của demo còn hiện
   trên hình — thay hết bằng nội dung theo kịch bản của người dùng).
   Muốn xem mốc riêng: `... check {pdir} 3.2,7.5,12`. Chọn cả hai khung → bố cục dùng `st.isPortrait` / `st.safe` để đúng cả hai.
6. Sạch lỗi → ghi `{pdir}/plan_ready.json` = `{"ready": true, "style": "<id mẫu>", "bgm": "<kiểu nhạc hoặc none>", "summary": "<1-2 câu>"}`.
   **KHÔNG render** — app tự xuất (`thagent.explainer render`: dựng từng khung 30 fps mỗi khung hình + giọng + tiếng hiệu ứng + nhạc nền, −14 LUFS).
   `bgm`: `none` (nên dùng cho video có giọng kể dày) hoặc kiểu nhạc của mẫu (`python -m thagent.explainer style` → `bgm`):
   `minimal_pad` | `docu_drone` | `editorial_pulse` | `bento_warm` | `cyber_grid` | `kinetic_drums` — nhạc tổng hợp, tự nén khi có giọng.

Góp ý của người dùng: chỉ sửa đúng màn được góp ý, check lại, ghi lại plan_ready.json (app xuất lại). Thêm `"doan_sua": [[t0, t1], …]` (giây) =
các đoạn hình bị đổi, tính cả chuyển cảnh vào / ra → app chỉ dựng lại đoạn đó. Đổi thứ dùng chung (màu, kiểu chữ, nền), đổi độ dài / mốc cảnh
hoặc không chắc → bỏ `doan_sua`, app dựng lại cả video.

Lệnh python đúng dạng `.venv/bin/python ...`: không cd, không nối lệnh `&&` `;` `|`, không tiền tố biến môi trường, không gọi node trực tiếp.

## Khung cảnh tối thiểu (khi tự thêm màn / hiểu cấu trúc — bản thật luôn bắt đầu từ `init`)

```html
<!doctype html><html lang="vi"><head><meta charset="utf-8">
<script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js"}}</script></head>
<body><script type="module">
import { ExplainerStage } from "/core/runtime/stage.js";
import { clamp, smoothstep, Easing, spring, createRng, noise2D } from "/core/runtime/motion.js";
import { ccutSetup, drawSub, drawHeadline, gradText, FONT, sentenceAt } from "/ccut/ccut.js";

const data = await ccutSetup();                       // nạp font tiếng Việt + ccut.json — PHẢI trước new ExplainerStage / st.start
const st = new ExplainerStage({ id: "x", title: "…", duration: data.dur, fps: 30, bg: "#…",
  events: [ { t: 0.0, sfx: "whoosh", gain: .5 }, /* … */ ] });
const c = st.ctx;                                    // canvas 2D, đơn vị = pixel khung (1080×1920 ở 9:16)
st.start((t) => {
  /* nền + màn theo t (sentenceAt / mốc câu) … */
  drawSub(st, t, data.words, { hot: ["từ khoá", "…"] });   // phụ đề 1–3 chữ theo giọng — gọi CUỐI CÙNG
});
</script></body></html>
```

- `duration` = `data.dur` (độ dài giọng) — check báo lỗi nếu ngắn hơn giọng.
- Đường dẫn: `/core/runtime/*.js` (bộ dựng), `/ccut/*` (phụ trợ C-Cut), `/node_modules/three/...`, `/styles/<id>/...`; file cạnh index.html dùng `./tên.js`.
- **Thuần theo t**: cấm `Math.random()`, `Date.now()`, `performance.now()`, setTimeout/animation tự chạy — dùng `createRng(seed)` / `noise2D`.
  Mọi thứ phải vẽ đúng khi nhảy thẳng tới một `t` bất kỳ (app chụp từng khung bằng `seekTo`).
- Không tải gì từ mạng (không CDN, không font web, không ảnh ngoài). Hình nào cũng tự vẽ bằng code.

## Chữ trên hình (bộ chữ chung C-Cut — bắt buộc)

- **Tiêu đề / con số lớn**: `drawHeadline(st, t, {main, kicker, t0, t1, y, colors, glow})` — chữ chính **Anton IN HOA gradient + glow**,
  chữ dẫn **Playfair nghiêng** đứng sát ngay trên (không gạch chân, không vạch ngắn). Chữ chính quá rộng một dòng tự chia 2 dòng cân nhau.
  `gradText(st, text, x, y, {size, colors, glow})` cho số / nhãn lớn đặt tự do. Màu gradient đổi theo bảng màu video (không mặc định một màu).
- **Phụ đề**: `drawSub` — 1–3 chữ theo đúng mốc giọng, IN HOA, chữ có số / từ trong `hot` tô vàng cam. Vị trí mặc định 70% chiều cao (9:16):
  **giữ dải 64–76% chiều cao không có mặt nhân vật / chữ quan trọng** (hoặc truyền `y` khác khi màn cần).
- **Bóng thoại / chữ trong tranh**: font `FONT.speech` (Baloo 2, đủ dấu). KHÔNG dùng Comic Sans / font hệ thống (thiếu dấu tiếng Việt).
  Nhãn nhỏ: `FONT.body` (Be Vietnam Pro). Mọi chữ khác vẽ qua `st.drawText(...)` / `st.drawChip(...)` để bước check soát được.
- Ngân sách chữ: mỗi nhịp tối đa 1 cụm chính + 1 dòng phụ. Không nhãn trang trí kiểu `01 / MODULE`.
- Vùng an toàn: `st.safe` (cách mép trái/phải 72, trên 140, dưới 220 ở 9:16). Không chữ nào ra ngoài.

## Dựng màn (tư duy đạo diễn)

- **Mở 0–3 s bằng hình gây tò mò** (nghịch lý, con số, xung đột) — không màn chào.
- **Hình nói đúng điều giọng đang nói**: nói "đội quân" → vẽ cả biển người (vòng lặp vẽ hàng trăm hình nhỏ, xa nhỏ dần); nói "thành phố" → cả dãy
  nhà nhiều lớp xa gần; nói "giảm 30%" → thanh / vật co lại đúng 30%. Đếm đúng số lượng khi lời có số.
- **Đổi tiêu điểm mỗi 2–3 s** (vào nhân vật mới, zoom, lia, đổi góc, vật biến đổi) — dùng `st.useCamera({zoom, x, y, t}, () => …)`;
  chuyển màn có lý do (cắt theo câu, wipe giấy, mực loang…) — xem `/core/runtime/cinema.js`, `sketch-fx.js`.
- **MÁY QUAY THEO LỜI (bắt buộc — người dùng chê "đơ, để yên một hình chạy")**: trước khi sửa code, lập bảng cú máy từ script.json —
  mỗi câu (và mỗi từ khoá trong câu) một cú máy riêng, đổi khung ĐÚNG mốc chữ trong `data.words` (không chỉ mốc câu):
  nói "camera" → lật / bay tới cụm ống kính, cận; "zoom" → đẩy sát vào ống kính; "màn hình" → kéo lùi thấy trọn màn + vạch đo; "chip" →
  chip nhấc ra / soi vào trong, máy tiến vào; "pin" → cận vòng / thanh pin đầy dần; "viền / cạnh / chất liệu" → lia sát mép; câu chốt → kéo xa.
  Cảnh 3D: dùng **khoá máy theo thời gian** (vị trí + điểm nhìn + fov, chuyển 0,6–0,9 s easeInOut, giữ khung vẫn trôi nhẹ) — không để máy
  đứng một chỗ hay chỉ xoay đều cả phim. Cảnh 2D: `st.useCamera({zoom, x, y})` đẩy tới vật đang nói. Vật mẫu thiếu chi tiết cần cận
  (vd. mặt lưng trơn, không ống kính) → thêm mesh / hình CÙNG chất liệu, màu của mẫu. Chữ / nhãn cận cảnh to rõ (≥ 30 px ở 9:16), phụ đề
  có nền giấy / thẻ của mẫu khi đè lên vật tối. Soát ảnh tĩnh ĐÚNG các mốc từ khoá (`check {pdir} t1,t2,…`), không chỉ giữa câu.
- Xây dần theo lời: nền → vật chính → chi tiết → chữ, không dồn hết ở đầu màn. Nhân vật có thở / chớp mắt / tay chân động nhẹ.
- Bản đồ thấy rõ Việt Nam → **phải có Hoàng Sa, Trường Sa** (nhãn "Hoàng Sa (Việt Nam)", "Trường Sa (Việt Nam)"); zoom ra châu lục thì không bắt buộc.
- Không dùng tên / logo / nhân vật / nhạc của kênh hay thương hiệu có thật; người thật → nhân vật cách điệu, không giả chân dung.
- Chỉ vẽ cái lên hình; không dựng thừa vật / đèn / bối cảnh không thấy.

## Tiếng hiệu ứng (`events`)

`{t, sfx, gain}` — app trộn bằng **kho tiếng thật của người dùng** (`assets/sfx_v2m`, cùng nguồn Talking Head; đỉnh âm đặt đúng `t`, tự lọc
tiếng gần nhau < 0,32 s). Tên dùng được: `whoosh` / `swoosh` (máy quay bay, chuyển cảnh), `swish` (vật trượt vào), `click` (bộ phận khớp,
callout), `pop` / `blip` (thẻ, nhãn bật ra), `tick` / `data_tick` (liệt kê, số chạy), `riser` (dâng trước cú đập), `impact` / `stamp` / `boom`
(câu chốt), `chime` / `success` (hoàn tất, pin đầy), `shutter` / `camera` (chụp ảnh, camera), `glitch`, `transition`, `flash`, `paper`,
`write`, `typing`, `money`, `data`. Mỗi cú máy bay → 1 whoosh/swoosh; vật bật ra → pop/click; câu chốt → impact. gain mặc định 0.72.

## Tham khảo thêm

- `assets/explainer/ccut/catalog.json` (thư viện app: mục, tên / mô tả tiếng Việt), `styles/<id>/STYLE.md` + `demo/index.html` — 132 mẫu.
- `references/director-playbook.md` (tư duy hình vật lý, ngân sách chữ), `references/retention-hooks.md` (mở đầu giữ người xem),
  `references/style-catalog.md`. Các lệnh TTS / build-film / readcheck trong tài liệu gốc KHÔNG dùng trong app (app có giọng + lệnh check riêng).
- API sân khấu: `assets/explainer/core/runtime/stage.js` (`drawText`, `drawParagraph`, `drawChip`, `useCamera`, `safe`, `isPortrait`, `W`, `H`),
  `motion.js` (easing, spring, rng, noise), `primitives.js`, `sketch-fx.js`, `cinema.js`, `cinema-fx.js`, `physical-world.js`, `three-helpers.js`.
