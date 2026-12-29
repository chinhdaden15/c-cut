# Khuôn Motion Maps 3D: chỉ viết `video.json`, KHÔNG viết mã
Phong cách gốc: clip Palm Heights (ban ngày sáng, sông xanh ngọc, cây tươi). Bộ dựng tự lo máy quay, chỗ đặt thẻ, tiếng hiệu ứng, cỡ chữ.
Việc của bạn: chia lời thành cảnh, điền đúng chữ và số. Có 41 kiểu chuyển động (8 nhóm) và 100 bộ màu; `chon` tự chọn để không lặp các video trước.
Lệnh: `.venv/bin/python {pdir}/rmap/tools/m3d.py <lệnh> …` (gọi tắt `m3d` dưới đây). Ví dụ: `vi-du-palm-heights/video.json`.

## Các bước (đúng thứ tự)
1. Đọc lời (`script.txt` / `transcript.json`) và dữ liệu dự án: `m3d du_lieu <du_an>` in toà, tầng, căn, diện tích, tiện ích, toạ độ.
2. Viết `{pdir}/video.json` theo mẫu dưới. `dai` = độ dài giọng (`voice.wav`), tối đa dài hơn 1 giây.
3. `m3d chon {pdir}/video.json --mau-du-an "#rrggbb"` (màu nhận diện chủ đầu tư) → tự điền `mau` và `kieu`. Không tự chọn tay, trừ khi người dùng yêu cầu.
4. `m3d kiem {pdir}/video.json` → sửa tới khi báo ĐẠT.
5. `m3d xem {pdir}/video.json {pdir}/xem3d.jpg` → MỞ ẢNH RA XEM. Soát: thẻ có che toà / đè chữ không, căn có đúng không, chữ có cắt dấu không,
   nhà có mọc lên rõ không. Sai thì sửa JSON (thời gian, bớt thẻ, đổi chữ, `huong`) rồi xem lại (`--giay 3,7.5` để xem đúng các giây cần).
6. Trong app: `m3d chot {pdir}/video.json` → soát lần cuối, chép vào `rmap/src/video3d.json`, tiếng hiệu ứng trộn giọng → `{pdir}/voice_sfx.wav`, ghi lịch sử.
   Rồi ghi `{pdir}/plan_ready.json` = `{"ready": true, "comp": "Khu3D", "audio": "voice_sfx.wav", "formats": ["9x16"], "summary": "<1 câu>"}`. App tự xuất.
   Ngoài app: `m3d dung video.json ra.mp4 --giong voice.wav`.

## Mẫu
```json
{"du_an":"palm_river","mau":"","kieu":{},"dai":30,"nguon":["tên nguồn của các con số"],
 "canh":[
  {"loai":"vi_tri","tu":0,"dan":["Men theo","sông Giồng Ông Tố"],"chinh":"PALM RIVER","duoi":"nằm ngay bên bờ"},
  {"loai":"lo_dat","tu":4.5,"dan":["Khu đất","sát bờ sông"],"chinh":"{1,9} HA"},
  {"loai":"thap","tu":7.5,"dan":["Mỗi tháp","cao 36 tầng"],"chinh":"{4} THÁP"},
  {"loai":"tien_ich","tu":12,"dan":["Ngay dưới","chân tháp"],"chinh":"TIỆN ÍCH NỘI KHU","the":[{"o":[2,-274,1],"dan":"Giữa bốn toà","chinh":"HỒ BƠI","xa":"≈ 50 m","nhan":true}]},
  {"loai":"mat_bang","tu":16.5,"toa":2,"tang":15,"can":["01","02"],"dan":["Mặt bằng thật","tháp T3"],"chinh":"6 CĂN / TẦNG"},
  {"loai":"can_ho","tu":21,"can":["05"],"dan":["Căn góc","3 phòng ngủ"]},
  {"loai":"ngay_dem","tu":24,"dan":["Khi","đêm xuống"],"chinh":"RỰC SÁNG"},
  {"loai":"tong_quan","tu":27.5,"dan":["Tổng quan","dự án"],"chinh":"PALM RIVER","goc":"Quy mô","so":[{"v":1.9,"le":1,"don_vi":"ha","nhan":"Diện tích"}]}],
 "loi":[{"tu":0.2,"den":2.4,"chu":"Bên bờ *Giồng Ông Tố*"}]}
```

## Quy tắc
- **`tu`** = giây bắt đầu cảnh; cảnh kéo dài tới `tu` của cảnh sau. `tu` sớm hơn câu nói tương ứng khoảng 0,2 giây (mốc chữ trong `transcript.json`).
- **Loại cảnh, dài tối thiểu**: `vi_tri` 3,4 · `lo_dat` 2,2 · `thap` 4 · `tien_ich` 3,4 (1–4 thẻ) · `mat_bang` 4 · `can_ho` 2,4 · `ngay_dem` 3,4 · `tong_quan` 3,4 (tối đa 5 số).
  Không cảnh nào quá 9 giây.
- **Lời dài (45–90 giây)**: `tien_ich`, `mat_bang`, `can_ho` dùng được nhiều lần — mỗi ý một cảnh, đổi thẻ / tầng / căn. Vd: `vi_tri` → `lo_dat` → `thap` → `tien_ich` (trong khu)
  → `tien_ich` (quanh khu, dưới 900 m) → `mat_bang` → `can_ho` (căn nhỏ) → `can_ho` (căn lớn) → `ngay_dem` → `tong_quan`. Khúc nói chuyện khác hẳn (hạ tầng xa, thị trường) → ghép, SKILL.md §7b.
- **Thứ tự**: `vi_tri` → `lo_dat` → `thap` → (`tien_ich`) → `mat_bang` → `can_ho` → `ngay_dem` → `tong_quan`. Bỏ cảnh không có trong lời, TRỪ `thap`:
  video từ 20 giây luôn phải có cảnh `thap` (nhà mọc lên, cảnh đắt nhất của kiểu này) dù lời không nhắc; chữ lấy số tháp hoặc số tầng ở câu mở đầu,
  lúc đó `vi_tri` khỏi nhắc lại số ấy. Mặt bằng luôn trước cảnh đêm.
- **`dan`** (chữ dẫn nghiêng, tối đa 2 mảnh, đọc liền thành một câu, không lặp lại ý của `chinh`) · **`chinh`** (chữ to, dưới ~18 ký tự) ·
  **`duoi`** (chữ nghiêng dưới, không bắt buộc). `{35}` = số chạy từ 0 lên 35. `can_ho` bỏ trống `chinh` thì tự lấy diện tích thật.
- **Thẻ** `o`: `[x,y,cao]` mét (lấy từ `du_lieu`), hoặc `"can:05"`, `"toa:0"`. `nhan:true` = thẻ màu nhấn, mỗi cảnh tối đa một.
  `mat_bang` tự sinh thẻ diện tích cho các căn trong `can`.
- **Lời lệch dữ liệu** (diện tích, số căn, tiện ích không có trong `du_lieu`): hiện số của `du_lieu`, tiện ích không có thì không gắn thẻ,
  và BÁO người dùng từng chỗ lệch.
- **Mã căn** gõ đúng như `du_lieu` in ra (`"2"` khác `"02"`).
- **Số liệu**: chỉ dùng số có trong lời hoặc `du_lieu`; không có thì bỏ, không đoán. Ghi nguồn vào `nguon`. Giữ dòng "Mô hình 3D minh hoạ".
- **`tang`** = đúng số tầng nói trong lời (tầng 15 → `15`); **`toa`** = số thứ tự toà theo `du_lieu` (đếm từ 0).
- **`so`**: `nhan` là danh từ đủ nghĩa đứng một mình được ("Số căn (khoảng)", không ghi "Khoảng"). `dan` hai ý rời thì thêm dấu phẩy ở cuối mảnh đầu
  ("Căn góc số 5," + "3 phòng ngủ").
- Góc nhìn: máy tự xoay để tháp không che nhau và điểm ghim không bị khuất. Xem ảnh vẫn chưa ưng mới chỉnh: `"huong":<độ>` (hướng nhìn chung),
  hoặc trong cảnh `"may":{"d":…,"pitch":…,"bearing":…}`.
- Phụ đề `loi`: theo đúng lời đọc và mốc trong `transcript.json`, mỗi câu tối đa 2 dòng, `*từ*` = từ nhấn.
- Không sửa `rmap/src/`. Tháp mọc và bóc tầng luôn theo khối lớn (5 khối mỗi tháp); không thêm kiểu xếp từng tầng rời.
