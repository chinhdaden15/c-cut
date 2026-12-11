---
name: minh-hoa
version: 2.0.1
description: Style Cartoon (skill minh-hoa) — PHIM HOẠT HÌNH 3D (Three.js, dựng trong Chrome của app) theo giọng đọc. Một phong cách duy nhất - nhân vật 2D nét đen đầu tròn (thiết kế C-Cut) sống trong bối cảnh 3D thật (phòng, phố, thiên nhiên, phông trơn, hầm mỏ…) với vân / đồ đạc CC0 Poly Haven; camera đẩy / lia / quay quanh có mờ hậu cảnh, cắt theo từng câu, biểu tượng cảm xúc nảy trên đầu, bảng chữ / con số hiện đúng chữ đang đọc, phụ đề 1–3 chữ to viền đen; xuất dọc 9:16. Bối cảnh, nhân vật, đồ vật rút đúng từ kịch bản. Dùng khi người dùng chọn style Cartoon hoặc việc Text to Video có style "minh-hoa" / "cartoon".
---
# Style Cartoon — Hoạt hình 3D (Three.js)

Gửi qua `POST /api/ccut/t2v/add` với `"style": "cartoon"` (hoặc `"minh-hoa"`), tuỳ chọn `music_id` = "mixkit:<mã>". Trường `look` cũ được bỏ qua.
Không cần cài gì thêm: bộ dựng chạy bằng Node + Chrome của HyperFrames đi kèm app. Agent CHỈ viết `<dự-án>/plan.json`; app tự tải tài nguyên, vẽ nhân vật, dựng, ghép giọng + phụ đề.

> **NỘI DUNG LÀ KỊCH BẢN.** Ai, ở đâu, làm gì, lúc nào — rút từ lời đọc. Phong cách chỉ là cách kể bằng hình (nhân vật 2D trong cảnh 3D, máy động, cắt theo câu). Không bê thợ mỏ / chim / hầm của phim mẫu vào chuyện không nói tới.

## Nguyên tắc đạo diễn
- **Mỗi câu 1–2 shot (2–5 giây)**, cắt đúng đầu chữ (đầu câu hoặc sau dấu phẩy). Cỡ cảnh đổi liên tục: wide giới thiệu nơi chốn → medium / full khi kể → close khi cảm xúc / câu chốt. Dùng ≥ 3 cỡ và ≥ 3 kiểu máy trong phim.
- **Máy luôn động nhẹ**: push vào lúc nhấn, pull ra lúc kể rộng / kết, orbit khi giới thiệu nhân vật, truck khi nhân vật đi ngang, crane_up cho cảnh kết. Góc low cho khoảnh khắc "ngầu" / quyết tâm, high cho buồn / nhỏ bé.
- **Nhân vật diễn bằng nét mặt + tư thế**: đổi eyes / brows / mouth theo cảm xúc từng câu; `talk: true` khi nhân vật đang nói (miệng nhép theo giọng); pose (point, wave, shrug, think, facepalm, cheer…) đúng ý câu.
- **Khoảnh khắc nhấn**: emote nảy trên đầu (exclaim, question, heart, sweat, idea, anger…), bảng chữ / con số (`signs`) và biểu tượng (`icon`) hiện ra ĐÚNG mốc chữ trong transcript.json (`show: [t0, t1]`). Chữ trên bảng ≤ 20 ký tự.
- **Bối cảnh ít mà chất**: 1–4 bối cảnh cho cả phim, dùng lại nhiều lần với góc khác. Đồ đạc đúng chuyện (mô hình Poly Haven). Giờ trong ngày đúng chuyện (`time` / `sky`).
- **Tiết kiệm**: không đặt thứ không lên hình; app tự tắt vật / đèn ngoài khung từng shot.

## plan.json
```json
{
 "outfits": { "<mã>": {"col": [r,g,b 0–255], "kind": "...", "acc": [r,g,b], "hat": "...", "hat_col": [...], "hair": "...", "hair_col": [...], "beard": "beard|mustache", "glasses": true} },
 "signs":   [ {"id": "gia", "text": "50.000đ", "bg": [250,215,80], "fg": [25,25,30]} ],
 "sets":    [ {"id": "nha", "kind": "room", "at": [0,0,0], ...} ],
 "actors":  [ {"id": "A", "outfit": "<mã>", "scale": 1.0, "keys": [ {"t": 0, "at": [x,y,0], ...}, ... ]} ],
 "props":   [ {...} ],
 "emotes":  [ {"actor": "A", "icon": "sweat", "t0": 1.0, "t1": 2.4} ],
 "fx":      [ {"kind": "smoke", "at": [x,y,0], "size": [4,6], "col": [.8,.8,.85], "show": [t0,t1]} ],
 "shots":   [ {"t0": 0, "t1": 2.5, "frame": {"actor": "A", "size": "medium", "move": "push", "angle": "front"}, "sky": "dusk"} ]
}
```
Đơn vị mét; trục **y = hướng camera nhìn vào** (mặc định), z lên. Nhân vật cao ~1,75 m (scale 0,7 cho trẻ em). **Các bối cảnh đặt cách nhau ≥ 40 m** theo trục x (vd `[0,0,0]`, `[40,0,0]`, `[80,0,0]`). Nhân vật không có mặt trong shot thì dời ra xa (vd `y = 60`) bằng một khoá `at`.

**Trang phục** — `kind`: shirt · tshirt · overall (quần yếm) · coat · suit (vest + cà vạt màu acc) · dress (váy, acc = thắt lưng) · uniform (đồng phục, acc = thắt lưng) · apron (tạp dề màu acc) · robe (áo dài / áo truyền thống) ·
`hat`: none · cap · miner · helmet (công trường) · conical (nón lá) · top · beanie · chef · crown · grad (tốt nghiệp) · `hair`: none · short · spiky · long · bun · ponytail · bald_side (hói, tóc hai bên). Mỗi vai một màu áo dễ phân biệt.

**Bối cảnh (`sets[].kind`)** — `at` = tâm / điểm gốc:
| kind | là gì | khoá tuỳ chọn |
|---|---|---|
| `room` | phòng trong nhà mở phía camera (-y): sàn, vách sau + 2 vách bên, trần, cửa sổ phát sáng theo giờ, đèn trần rọi xuống | `size` [rộng, sâu, cao] (mặc định 7×6×3), `floor` (mã vân sàn: wood_floor, laminate_floor, floor_tiles_02, brown_floor_tiles…), `wall` (vân vách), `wall_col`, `windows` [x…], `rug` {col,w,d,x,y}, `time` day/night |
| `street` | phố chạy dọc +y từ `at`: đường nhựa, vỉa hè, hai dãy nhà ống nhiều màu (cửa sổ, cửa hàng, mái hiên), cột đèn | `length`, `road` (bề rộng), `colors` [[r,g,b] 0–1…], `side` both/left/right, `time` (night: cửa sổ + đèn đường sáng), `seed` |
| `nature` | nền + cây / bụi / đá / hoa rải ngẫu nhiên, chừa lối trống `clear` [x0,x1,y0,y1] (toạ độ tương đối) quanh nhân vật | `ground` (leafy_grass, forest_ground_04, coast_sand_02, dirt…), `size`, `trees` / `shrubs` / `rocks` / `flowers` (mã mô hình), `n_trees`…, `seed` |
| `studio` | phông cong một màu + đèn studio — giải thích trừu tượng, con số, so sánh | `col` [r,g,b 0–1] |
| `mine_tunnel` | hầm mỏ dọc +y: vòm đá, khung gỗ, đường ray, đèn lồng | `length`, `lanterns` [y…], `lamp_w` |
| `mine_entrance` | cửa hầm trên sườn đồi đá | `boulders` |
Phòng: đặt nhân vật trong khoảng y ∈ [-1, 1,5] (cách vách sau ≥ 1,5 m), đồ đạc sát vách sau / hai bên. Phố: nhân vật đi trên lòng đường gần tim đường (x ≈ at.x ± 2), y từ at.y + 2 trở đi.

**Khoá nhân vật (`actors[].keys`)** — thuộc tính giữ tới khi đổi:
`at` [x,y,z] (khoá sau có `at` khác + `walk: true` / `run: true` / `move: true` → đi / chạy tới đó từ khoá trước; không có → dịch chuyển tức thì, dùng khi đổi cảnh) ·
`eyes`: open · closed · wide · half · happy · dead — `brows`: none · neutral · angry · sad · raised — `mouth`: closed · smile · grin · open_s · open_l · frown · o · smug ·
`talk`: true (nhép theo giọng) · `pose`: none · point · wave · shrug · think · hands_up · sit · jump · shake (run sợ) · dance · cheer · swing (vung tay cầm đồ) · facepalm · hold (cầm đồ trước người) · `arms`: [trái, phải] độ (8 = buông, 90 = ngang, 160 = giơ cao).
Mắt tự chớp.

**Đạo cụ (`props`)** — một trong:
- `{"model": "<mã Poly Haven>", "at": [x,y,z], "rot": độ, "scale": 1}` — đồ đạc thật (đúng tỉ lệ mét). Mã hay dùng: sofa_02, ArmChair_01, WoodenChair_01, SchoolChair_01, SchoolDesk_01, WoodenTable_01, CoffeeTable_01, metal_office_desk, classic_laptop, Television_01, Shelf_01, potted_plant_01, desk_lamp_arm_01, CashRegister_01, outdoor_table_chair_set_01, tea_set_01, wooden_crate_01, Barrel_02, street_lamp_01, painted_wooden_bench, food_apple_01, croissant, vintage_suitcase, wooden_lantern_01, picke_dirty_01. Mã khác: `.venv/bin/python -m thagent.b3d.assets search <từ tiếng Anh>` (check báo nếu mã sai).
- `{"box": [sx,sy,sz], "at", "col": [r,g,b 0–1] | "tex": "<mã vân>", "glow": độ sáng}` / `{"cyl": [bán kính, cao], ...}` — khối tự dựng (quầy, bục, bảng, xe đơn giản).
- `{"icon": "<mã>", "at", "size": 0.45}` — biểu tượng 2D luôn quay về camera: exclaim, question, heart, anger, sweat, idea, zzz, star, sparkle, money, coin, check, cross, arrow_up, arrow_down, chart_up, chart_down, clock, phone, house, fire, music, speech, warning.
- `{"sign": "<id trong signs>", "at", "size": 0.5}` — bảng chữ (chiều cao m). Đặt cạnh nhân vật (x ± 0,6–1,0, z 1,8–2,2) để lọt khung medium / full; không che mặt.
  Bộ dựng TỰ giữ bảng chữ đọc đủ ở mọi khung của các shot cùng bối cảnh: tràn mép / lọt xuống vùng phụ đề → dời vào và thu vừa vùng an toàn; nhỏ quá ở cảnh rộng → phóng tới cỡ đọc được; bị vật / nhân vật / emote che → kéo bảng ra trước (cỡ trên màn hình giữ nguyên). Log in `SIGNFIT …`. Vẫn nên đặt gần đúng chỗ để bảng ít phải dời. Muốn bảng nằm yên như vật trong cảnh (chấp nhận bị cắt) thì ghi `"keep": false`. Trên ảnh tĩnh có 2 vạch đỏ đứt = vùng phụ đề: không để mặt nhân vật / chữ quan trọng nằm giữa 2 vạch.
Khoá chung: `"show": [t0, t1]` (bật ra / thu lại — t1 bỏ trống = giữ tới hết phim, NHỚ đặt t1 khi rời cảnh), `"bob": 0.04` (nhấp nhô), `"spin": độ/giây`,
`"attach": {"actor": "A", "to": "hand" | "hand_l" | "head" | "root", "off": [x,y,z], "rot": [độ…]}` (cầm trên tay / đội trên đầu — vật theo nhân vật), `"light": {"w": 40, "col": [...]}` (đèn kèm vật, vd đèn bàn).

**Shot (`shots`)** — nối liền 0 → hết giọng, không hở. Cách viết khuyên dùng — `frame` (app tự tính camera):
`{"actor": "A"}` hoặc `{"actors": ["A","B"]}` (giữ cả nhóm trong khung) hoặc `{"at": [x,y,z]}` ·
`size`: close · medium · full · wide · xwide · `angle`: front · low · high · top · `move`: static · push · pull · orbit_l · orbit_r · truck_l · truck_r · crane_up · crane_down · follow (bám nhân vật đang đi) ·
`yaw` (độ, quay hướng nhìn quanh trục z; 0 = nhìn theo +y), `span` (m: bề ngang cần lọt khung — khi có bảng / đồ vật cạnh nhân vật), `dist_k` (nhân khoảng cách), `z` (độ cao điểm nhìn).
Ánh sáng tự theo bối cảnh + giờ; ghi đè từng shot: `sky`: day · overcast · dusk · night · indoor; `world`, `sun`, `fill`, `tint` [r,g,b], `fstop`, `lens`, `focus` (id nhân vật).
(Cách viết tay: `cam` / `cam_to` / `look` / `look_to` [x,y,z] — chỉ khi `frame` không làm được.)

**Hiệu ứng (`fx`)**: `smoke` / `cloud` / `gas` (mây khói trôi; `col`, `size` [rộng, sâu], `height`, `density`, `show`) · `notes` (nốt nhạc bay; `t0`, `t1`, `at`). Đạo cụ riêng của phim mẫu: `cage` (lồng chim hoàng yến).

## Quy trình
1. Đọc `script.json`, `transcript.json` (mốc từng chữ), `kich_ban_goc.txt` nếu có. Chốt: dàn nhân vật · bối cảnh · mỗi câu → shot nào, cỡ / máy gì, nhân vật làm gì, emote / bảng / đạo cụ nào hiện ở chữ nào.
2. Viết `plan.json`.
3. `.venv/bin/python -m thagent.b3d.build check <dự-án>` → hết `errors`; xem `warnings` (shot dài, ít cỡ cảnh, cắt giữa chữ).
4. `.venv/bin/python -m thagent.b3d.build stills <dự-án>` → Read `<dự-án>/b3d_stills.jpg` MỘT lần (ảnh giữa mỗi shot, đánh số). Soát: nhân vật chính lọt khung và đủ lớn · bảng chữ đọc được, không tràn mép / che mặt · đúng ý câu · không lộ khoảng trống ngoài bối cảnh · đủ sáng. Sửa → stills lại (tối đa 2 vòng; xem riêng vài mốc: thêm `t1,t2,…` sau tên dự án).
5. Ghi `plan_ready.json` = `{"ready": true, "formats": ["9x16"], "summary": "<1 câu>"}`. App tự `render` (~0,05 giây / khung — video 20 giây dựng ~35 giây ở máy Intel i9).

Lệnh tay khi cần: `.venv/bin/python -m thagent.b3d.build render <dự-án>` → `<dự-án>/b3d_9x16.mp4`. Mã nguồn: `thagent/b3d/` (kinds.py bảng loại cảnh / trời / cỡ cảnh · chars.py vẽ nhân vật · build.py soát / chuẩn bị / ghép · assets.py tải Poly Haven) + `assets/b3d/` (scene.js dựng cảnh Three.js · render.mjs chạy Chrome, nén H.264 · vendor/three = Three.js 0.187).
