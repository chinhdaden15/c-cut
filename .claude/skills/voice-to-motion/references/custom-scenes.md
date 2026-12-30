# Cảnh tự thiết kế (`s.mg("custom")`), chữ hai tầng, bản đồ Việt Nam — luật rút từ lỗi thật

Áp cho Voice to Motion, Text to Video, Talking Head (cảnh MG phủ khung), mọi cảnh HyperFrames tự viết.
Nguồn: video El Niño (2026-12-11) — các lỗi dưới đây đều đã lọt tới bản render, người dùng phải chỉ ra.

## 1. Chữ dẫn + chữ chính (chữ hai tầng)
- Chữ dẫn (Playfair nghiêng) đứng **SÁT** chữ chính (Anton gradient): khoảng hở ≈ 0,1 cỡ chữ dẫn — đọc thành MỘT cụm, không hai dòng rời.
- Chữ chính có `padding-top: .26em` để chừa dấu chồng (Ẩ, Ổ, Ặ) — KHÔNG bỏ padding (dấu bị cắt). Bù bằng `margin-top` ÂM trên
  **khối div** chữ chính (≈ −0,2 × cỡ chữ chính), chữ dẫn `position:relative; z-index:2` để nằm trên (checker không báo che chữ).
  Không đặt margin âm lên span chữ (gây `text_occluded`).
- Bộ m_* (`thagent/minimal.py`: `m_title`, `m_object`) đã tự làm; cảnh custom tự làm theo cùng công thức.

## 2. Cảnh custom phải đúng CẢ 9:16 LẪN 16:9
- Một html dùng cho cả hai khổ → bố cục **flex** (cột dọc ở 9:16; ngang có thể chuyển hàng), KHÔNG đặt toạ độ `top: x%` rời rạc
  cho từng khối (sang 16:9 chữ dẫn đè chữ chính, khối tràn mép).
- Trong `content(K)` lấy `K.V` (True = dọc) để chỉnh cỡ: khổ ngang chỉ cao 1080 px → thu khối nội dung (~0,6–0,8), chữ chính ~0,8.
- Chừa vùng phụ đề: dọc padding dưới ~27 %, ngang ~19 %; trên ~9 % / ~5 %.
- Soát ảnh tĩnh **cả hai khổ** (`verify <dự-án> 9x16 …` và `verify <dự-án> 16x9 …`) trước khi render.
- `v2m stills` dùng timeline ĐÃ dựng — sửa `build_timeline.py` xong phải chạy lại builder (hoặc `verify`) rồi mới chụp.

## 3. SVG / GSAP
- Thuộc tính SVG luôn có ngoặc kép khi đứng sát `/>`: `stroke-linejoin="round"/>`. Viết `stroke-linejoin=round/>` → HTML đọc giá trị
  "round/", thẻ KHÔNG đóng, mọi phần tử sau bị lồng vào trong `<path>` và **không vẽ** (từng làm mất Hoàng Sa, Trường Sa trên mọi bản đồ mapdraw).
- Không tween `scale` cho phần tử SVG con (`circle`, `text`) — dùng `opacity`. Cần nảy thì bọc trong div HTML.
- Đường vẽ dần (biểu đồ, giá, tuyến): đo độ dài thật `p.getTotalLength()` rồi `strokeDasharray = strokeDashoffset = L`, tween offset → 0.
  KHÔNG dùng `pathLength="1"` + `vector-effect="non-scaling-stroke"` + `preserveAspectRatio="none"` (nét bị gãy khúc, đứt đoạn).
  SVG giữ đúng tỉ lệ (`height:auto`), nét tròn đầu (`stroke-linecap="round"`), chấm tròn ở điểm cuối cho biết chiều đi.
- Lint chặn tween `left/top/width/box-shadow` → dùng `xPercent`, `scaleX`, `opacity`.

## 4. Bản đồ Việt Nam — Hoàng Sa, Trường Sa THEO TỶ LỆ
- Thấy RÕ bản đồ Việt Nam (cấp quốc gia, Đông Dương) → BẮT BUỘC chấm đảo + nhãn "QĐ. Hoàng Sa", "QĐ. Trường Sa".
  Zoom ra xa (châu lục, thế giới — Việt Nam nhỏ, khó nhận ra) → KHÔNG cần (người dùng chốt 2026-12-11: "phải phù hợp theo tỷ lệ").
- `mapdraw` tự quyết theo cỡ đất liền Việt Nam trên vùng vẽ: ≥ 25 % chiều cao → chấm đảo; ≥ 40 % → thêm nhãn; nhỏ hơn → không vẽ.
  Ép bằng `islands=True/False`. Nhãn tự lật sang trái khi gần mép phải. (`region` / `map`: `islands_lod` trong maps.md, cùng ý.)
- Soát ảnh tĩnh: thấy rõ Việt Nam mà thiếu hai quần đảo = lỗi, không xuất.
- `mapdraw` có **một ghim** (mọi ghim trong ≤ 2,5°) → kit đổi sang bản đồ ĐƯỜNG PHỐ cận cảnh (nhãn tên thành phố nước bạn, không còn
  hình Việt Nam). Nói cả nước → không ghim (hoặc ≥ 2 ghim xa nhau); nói một vùng → để cảnh ảnh / b-roll thật của vùng đó đi sau.

## 5. Lỗi đã biết của kit
- Lớp nền dựng sẵn (hfbake) trước đây trùng id giữa các clip → chữ nhấn kiểu gạch chân / thẻ mất chữ, còn khung rỗng. Đã sửa
  (id có tiền tố theo clip). Thấy chữ nhấn rỗng → báo lỗi kit, không lách.
- `m_object` CÓ ẢNH ở khổ 16:9: Chrome vẽ bóng ma chữ chính cắt ở góc trên trái. Khổ ngang dùng `m_title` không ảnh
  (`if K.V: m_object … else: m_title …`) cho tới khi sửa gốc.

## Đầu cảnh và nét trang trí (30/12/2026, app chặn xuất)
- 0,7 giây đầu cảnh phải có chữ hoặc hình thật: cho chữ khoá / vật chính hiện ngay từ giây 0 của lớp (`tl.fromTo(..., 0)`), chi tiết mới chờ từ khoá. Không để cảnh chỉ còn nền chờ lời.
- Đường lượn, sợi chỉ, sóng trang trí KHÔNG chạy cắt qua chữ hay thẻ, kể cả lúc chữ đang trôi đi: đặt ở dải riêng, hoặc nằm hẳn phía sau với `opacity` ≤ 0.3.
