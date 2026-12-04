---
name: minh-hoa
description: Style Cartoon (skill minh-hoa) — PHIM HOẠT HÌNH minh họa VẼ HOÀN TOÀN BẰNG CODE (không lấy ảnh / video ở nơi khác) theo giọng đọc. 3 phong cách có bộ đồ nghề + ảnh mẫu (Đảo Diorama, Giấy Cắt, Bóng Rối) và 99 phong cách thử nghiệm trong danh mục 15 nhóm. Một thế giới liên tục, camera chuyển động liền mạch, nhân vật đi lại, ngày đêm / thời tiết đổi theo chuyện, chi tiết hiện đúng chữ đang đọc, phụ đề cả dòng trên thanh sáng + chữ nhấn nằm trong cảnh; xuất dọc 9:16. Dùng khi người dùng chọn style Cartoon hoặc việc Text to Video có style "minh-hoa" / "cartoon".
---
# Style Cartoon (skill minh-hoa) — phim hoạt hình vẽ bằng code

Gửi qua `POST /api/ccut/t2v/add` với `"style": "minh-hoa"`, `"look": "<mã phong cách>"` (tuỳ chọn `music_id` = "mixkit:<mã>").
Giao diện: Style → **Cartoon** → chọn phong cách bằng ảnh mẫu (`web/styles/<mã>.jpg` — cùng một cảnh làng nhỏ vẽ theo từng phong cách) hoặc video mẫu 5 giây.

> **PHONG CÁCH CHỈ LÀ CÁCH VẼ — NỘI DUNG LÀ KỊCH BẢN.** Với BẤT KỲ phong cách nào (3 phong cách chính hay 99 phong cách danh mục), thời đại, đất nước, bối cảnh, nhân vật, đồ vật lấy từ kịch bản; ảnh mẫu / video mẫu / ví dụ trong skill này chỉ minh họa cách vẽ, không phải nội dung mặc định.

## Phong cách
| mã (`look`) | tên | bộ đồ nghề | hợp với |
|---|---|---|---|
| `dao-diorama` | **Đảo Diorama** | isometric `K.iso…` (filmkit) | mọi đề tài; đẹp nhất khi đi qua nhiều thời kỳ / địa điểm, giải thích cấu tạo |
| `giay-cat` | **Giấy Cắt** | `PAPER(K, {mode:'paper'})` | mọi đề tài: chuyện đời thường, lịch sử, truyện cổ, hành trình |
| `bong-roi` | **Bóng Rối** | `PAPER(K, {mode:'shadow'})` | mọi đề tài; đẹp nhất với chuyện cảm xúc, huyền thoại |

**Danh mục 99 phong cách thử nghiệm** (`thagent/iso/catalog.py`, 15 nhóm, tên + mô tả Việt / Anh; `GET /api/ccut/t2v/looks`). Mỗi mục có `kit`:
`iso` → dùng bộ isometric · `paper` / `shadow` → `PAPER(K,{mode})` · `free` → tự vẽ bằng `K.g` (canvas 2D 1080×1920) theo mô tả chất liệu, có thể viết hàm vẽ riêng trong film.js.
App gửi tên + mô tả phong cách trong lời dặn — bám đúng CHẤT LIỆU đó (màu, nét, ánh sáng, khung hình), vẫn giữ mọi nguyên tắc đạo diễn dưới đây. Đồ vật / đề tài nhắc trong mô tả (tin tức, sân bóng, thành phố…) chỉ để tả chất liệu — chỉ vẽ khi kịch bản nói tới.
(`phan-bang` / `ban-ve` = PAPER chalk / blueprint vẫn chạy nhưng đã ẩn khỏi giao diện.) Thêm phong cách có bộ đồ nghề: `thagent/iso/styles.py` + `python -m thagent.iso.styles previews`.

## Nguyên tắc đạo diễn (phim, không phải trang trình chiếu)
- **Mọi hình vẽ bằng code.** Không tìm / tải ảnh, video, icon, logo.
- **Một thế giới liên tục**: các địa điểm / thời kỳ đặt nối nhau (2D: dọc trục x; isometric: các đảo dọc đường chéo), camera đi liền mạch từ chặng này sang chặng kia — chuyển cảnh là chuyển động máy, không cắt trang.
- **Luôn có chuyển động** (chọn cái hợp chuyện): người đi / xe chạy / lá bay / khói bếp / sóng / mây / mưa / đèn bật; camera đẩy vào lúc nhấn, lùi ra lúc kể rộng; ≥ 4 kiểu máy trong video.
- **Thời gian & thời tiết kể chuyện**: `K.light(giờ)` nội suy theo t (sáng → trưa → hoàng hôn → đêm, đêm thì cửa sổ sáng đèn), giông / mưa khi chuyện căng.
- **Đúng chữ**: mỗi hành động gắn mốc `K.at("cụm từ đúng chính tả trong lời")` (app kiểm có thật). Số liệu, năm, tên phải đúng lời đọc.
- **Đỉnh & kết**: một khoảnh khắc cận cảnh mạnh nhất (zoom sâu); cảnh kết lùi ra thấy toàn bộ hoặc một hình biểu tượng + tiêu đề lớn.
- Tem thời đại (`K.stamp`) 1 dòng to + 1 dòng nhỏ ≤ 24 ký tự; nhãn (`K.tag`) ≤ 20 ký tự. Phông mặc định `K.FONT = 'Be Vietnam Pro'` (không chân, vuông vắn) — đừng đổi sang phông tròn / có chân.
- **Phụ đề** app tự làm: cả dòng trên thanh sáng ở vùng dưới (y ≈ 1500–1700), ngắt theo nghĩa, đổi hẳn trang theo câu — chừa trống vùng đó.
- **Chữ nhấn ý** (5–8 lần / phim): cụm ≤ 4 từ NẰM TRONG cảnh, hiện đúng lúc đọc, một từ tô màu nhấn: 2D `P.word(x, y, 'Không lùi', a, {hi:'lùi', size:120, maxw:760})` (đặt x theo camera hiện tại `P.cam.x` để luôn trọn khung); isometric `K.floor('3 tuần', x, y, z, a, {hi:'3'})` nằm trên mặt đất. Không bao giờ để chữ bị cắt mép.

## Đúng NỘI DUNG kịch bản (quan trọng nhất)
Phong cách chỉ là CÁCH VẼ; cái được vẽ phải là chuyện trong kịch bản — không bê lại cảnh của phim mẫu / phim trước.
1. Trước khi viết code, ghi chú ngắn (comment đầu film.js): **thời đại · đất nước · bối cảnh · dàn nhân vật** (ai, tuổi, nghề, trang phục, đồ cầm) rút ra từ kịch bản.
2. Nhân vật, trang phục, kiến trúc, cờ, vũ khí, phương tiện phải đúng thời đại + đất nước đó: lịch sử Việt Nam → áo giáp / mũ trụ / cờ hiệu Đại Việt, thuyền, cọc Bạch Đằng, thành Thăng Long; chuyện gia đình hiện đại → nhà phố, phòng khách, mâm cơm, điện thoại — KHÔNG lính, súng, cờ, chiến trận.
3. Không có hàm dựng sẵn khớp → tự vẽ bằng `P.poly` / `P.cut` / `P.ellipse` (hoặc `K.g`) — hơn là dùng tạm một hình sai thời / sai nước.
4. Chiến tranh, vũ khí, cờ nước ngoài chỉ xuất hiện khi kịch bản nói tới.
5. **Bản đồ quốc gia / lãnh thổ là chuyện nhạy cảm:** KHÔNG tự vẽ hình bản đồ một nước bằng tay (hình chữ S ước lượng, đường biên phỏng đoán). Bản đồ Việt Nam: CHỈ dùng `P.mapVN(cx, top, h, a)` / `K.mapVN(...)` — dữ liệu thật (Natural Earth, góc nhìn Việt Nam) có đất liền, các đảo và **quần đảo Hoàng Sa, Trường Sa**, kèm tấm giấy nền + nhãn. Nước khác chưa có dữ liệu → đừng vẽ bản đồ, dùng biểu tượng khác: cờ, cột mốc, cảnh đặc trưng, tên địa danh bằng chữ. **Lãnh thổ thay đổi theo từng thời kỳ** (Văn Lang, Bắc thuộc, Đại Việt các triều, Nam tiến…): `P.mapVN` là lãnh thổ NGÀY NAY (tự ghi nhãn «Việt Nam ngày nay») — chỉ dùng khi nói về hiện tại / sau thống nhất; KHÔNG dùng để minh họa một thời kỳ lịch sử. App chưa có bản đồ lịch sử đã kiểm chứng → các chặng lịch sử không vẽ bản đồ.
6. **Chữ không đè chữ, không rời khung:** lời thoại dùng `P.bubble(x, y, 'dòng 1|dòng 2', a)` (tự co theo chữ, luôn nằm trọn trong khung). Không đặt bong bóng / chữ nhấn trùng vùng tem năm (trên cùng, y màn hình < 260) hay vùng phụ đề (dưới). Chữ trên cờ tự thu nhỏ cho vừa lá cờ.

## Khung film.js
```js
FILM(function (K) {
  const P = PAPER(K, { mode: 'paper' });          // 2D · bỏ dòng này với Đảo Diorama
  const T = { a: K.at("cụm từ"), b: K.at("cụm khác") };
  const cam = [{ t: 0, x: 0, y: -220, z: 1.4 }, { t: T.a, x: 1800, y: -160, z: 2.2 }];   // 2D: x,y điểm giữa khung, z zoom (1.2–1.8 thường, 2.2–2.8 cận)
  return function (t) {
    K.light(lerpGiờ(t)); P.camera(cam, t); P.sky(t, { storm: 0 });
    P.layer(.35, () => { /* núi xa */ }); P.layer(.6, () => { /* đồi giữa */ });
    P.layer(1, () => { /* mặt đất y = 0, nhà, người, cờ… */ });
    P.flushGlow(); K.rain(t, mưa); K.stamp('Năm / nơi', 'Dòng nhỏ', K.inout(t, a, b)); P.grain(.12); K.vignette(.3);
  };
});
```
Tất định theo `t` (cấm Math.random / Date — dùng `K.hash(n)`). Thời gian: `K.dur` (tổng giây của phim — KHÔNG dùng `K.end` làm thời lượng), `K.at`, `K.end` (giây kết thúc một cụm từ), `K.sent(i)` {s,e}, `K.u(t,a,b)` 0→1, `K.inout(t,a,b)` hiện trong [a,b].
Chữ / phủ: `K.stamp(to, nhỏ, a)` `K.title([dòng…], a)` `K.tag(x,y,z, chữ, a)` (isometric) `P.quote('“…”', a)` `K.iris(u)` `K.flash(a)` `K.rain(t,a)` `K.vignette()`; phông giữ mặc định `K.FONT` (Be Vietnam Pro) — không gán lại.

### Bộ 2D `P` (Giấy Cắt · Bóng Rối · Phấn Bảng · Bản Vẽ) — x sang phải, mặt đất y = 0, vật đứng có y âm
`P.camera(keys,t)` · `P.layer(f, fn)` (f < 1 = lớp xa trôi chậm) · `P.sky(t,{storm})` · `P.hills(x0,x1,y,cao,màu,seed,{snow,peak})` · `P.ground(x0,x1,0,màu)` · `P.sea(x0,x1,y,t)`
Cảnh: `P.tree(x,0,s,{kind:'pine'})` · `P.bamboo(x,0,s,n)` (khóm tre) · `P.field(x,0,w,s,{water})` (ruộng lúa) · `P.house(x,0,s,{kind:'tile|thatch|stilt|modern',w,h,floors,win,smoke,lit})` (ngói · nhà tranh · nhà sàn · nhà phố) · `P.pagoda(x,0,s,{tiers,gate})` (chùa / đình / cổng làng) · `P.rock(x,y,w,h)` · `P.boat(x,y,s,t,{men,flag})` · `P.room(x0,x1,0,{windows:[x…],lamp:x})` (trong nhà) · `P.table(x,0,s,{w,h})` · `P.stool(x,0,s)` · `P.buffalo(x,0,s,{ph,face})`
Cờ: `P.flag(x,0,s,'plain',{color,text,star,rise,h})` (cờ trơn / cờ hiệu có chữ — dùng cho mọi thời xưa) · `'vn'` (cờ đỏ sao vàng — chỉ từ 1945, khi kịch bản nói tới) · `'fr|uk|prussia|austria|russia|bourbon'` (chỉ khi kịch bản nói tới nước đó).
**Nhân vật chung — dùng cho MỌI chuyện:** `P.person(x,0,s,{top,bottom,skin,hair,hairStyle:'short|long|bun|bald',beard:true|'long', dress:'pants|aodai|skirt|robe|armor', hat:'none|nonla|khandong|mucanh|crown|helmet|cap|straw|scarf|hood|tophat', hatColor, age:'adult|child|old', face:±1, ph:t*8 (đi), sit, cheer 0–1, point, wave, bow 0–1, hold:'stick|cane|sword|spear|banner|torch|hoe|book|basket|bag|bowl|fan|phone|baby', holdColor, mood:'happy|sad|angry|shock'})` · `P.crowd(x,0,n,s,{cols,hats,each,cheer,ph,seed})` (đám đông)
  Ví dụ: vua Hùng `{dress:'robe',top:'#C9A64A',hat:'crown',beard:'long'}` · tướng Đại Việt `{dress:'armor',top:'#8C3A2A',hat:'helmet',hold:'sword'}` · nông dân `{hat:'nonla',top:'#6B5A44',hold:'hoe'}` · cô gái áo dài `{dress:'aodai',top:'#E9E2D2',hairStyle:'long',hat:'nonla'}` · ông đồ `{dress:'robe',top:'#2A2A30',hat:'khandong',beard:'long',hold:'book'}` · mẹ chồng `{age:'old',top:'#7A5A8C',hairStyle:'bun',mood:'angry'}` · dân văn phòng `{top:'#3F6E95',bottom:'#2B3244',hold:'phone'}`.
Đồ nghề riêng châu Âu 1700–1900 (CHỈ khi kịch bản nói đúng thời / nước đó): `P.soldier(…,{hat:'shako|bearskin|helmet|bicorne|cap',aim,cheer,kneel,fire})` · `P.napoleon` · `P.rider` · `P.cannon` · `P.paris`. App chặn khi kịch bản không nhắc tới.
Lời thoại: `P.bubble(x,y,'dòng|dòng',a,{size,tail})` · Khói / ánh sáng: `P.puff(x,y,s,tuổi)` `P.smoke(x,y,s,t)` `P.glow(x,y,r,a)` · hình tự do: `P.poly(pts,màu)` `P.rect` `P.circle` `P.ellipse` `P.cut(path,màu)` (tự đổi theo phong cách).

### Bộ isometric (Đảo Diorama) — x xuống-phải, y xuống-trái, z lên, đơn vị ≈ mét
Mỗi chặng = một đảo 12×12 đặt ở (21·i, 21·i); `iso.push(cx,cy,0)` … `iso.pop()`; đảo: hai `iso.box` (đất + mặt) với `{layer:-1}`.
`K.camera([{t, at:[x,y,z], k}], t)` (k ≈ 45–60 toàn đảo, 70–80 cận) · `K.sky(t)` · `K.house` `K.tree(kind round|pine|palm)` `K.torch` `K.smoke` `K.flow(pts,t)` `K.water` `K.wisp` `K.splash`
`K.walk(path,t,t0,speed)` → `K.person(x,y,z,{...w, body, hair, hat:'nonla|khandong|crown|laurel|hood|cap|ruff', sit, robe, say, hold})` · `K.drop` / `K.grow` + `K.pop` · `K.birds` · khối: `K.iso.box/cyl/cone/roof/sphere/prism/line3/flat/bill/text3` màu `K.T('#hex')`.

## Tiếng động — film.json
`{"sfx": [["cụm từ" | giây, "whoosh|land|pop|tick|check|hit", lệch_giây?], …], "music_volume": .16}` — whoosh khi camera chuyển chặng, hit khi va chạm / sập cửa, pop khi vật hiện, check lúc chốt ý.

## Quy trình (≤ 22 lượt công cụ)
1. Đọc `script.json`, `kich_ban_goc.txt` nếu có, SKILL.md này một lần.
2. Dàn cảnh: thế giới, đường camera, giờ / thời tiết theo chuyện, khoảnh khắc đỉnh, cảnh kết.
3. Ghi `film.js` + `film.json` → `.venv/bin/python -m thagent.iso check <dự-án>` (cú pháp + chạy thử toàn phim + kiểm cụm từ).
4. `… stills <dự-án>` → Read `iso_stills.jpg` MỘT lần: vật chính đủ to (người ≥ 1/6 chiều cao khung lúc nhấn), không đè tem / phụ đề → sửa tối đa 2 vòng.
5. Ghi `plan_ready.json` = `{"ready": true, "formats": ["9x16"], "summary": "<1 câu>"}`. Không dừng chờ duyệt.

(Kiểu cũ `iso_plan.json` — trang giấy kem + hình isometric từng cảnh — vẫn chạy khi dự án không có film.js.)
