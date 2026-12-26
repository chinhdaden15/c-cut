# Motion Maps 3D: tìm mặt bằng tầng thật, rồi mới dựng

Lệnh chạy trong app luôn có dạng `.venv/bin/python {pdir}/rmap/tools/<lệnh>.py …`. Ra ngoài app thì thay bằng `python`.
Dữ liệu của một dự án nằm ở `{pdir}/rmap/public/khu3d/<du_an>/` (gồm `site.json`, `plan.json`, `diem.json`).
Ví dụ đầy đủ, đã duyệt: `vi-du-palm-heights/` (`plan_cfg.json`, `site_cfg.json`, ảnh mặt bằng, `video.json`).

## 1. Luật (người dùng chốt 2026-12-25): CHỈ dựng 3D khi có MẶT BẰNG TẦNG THẬT
- **Có** mặt bằng tầng điển hình thật (ảnh / PDF chủ đầu tư, brochure, trang đại lý) với đường bao từng căn + diện tích công bố, và số tầng có nguồn
  → dựng 3D: tháp mọc, tiện ích, mở tầng `mat_bang`, chọn căn `can_ho`, đêm, tổng quan. Ghi nguồn mặt bằng vào result.json `"mat_bang"`.
- **Không có** (chỉ có đường bao toà trên sơ đồ / OSM / ảnh vệ tinh cũng tính là KHÔNG có) → KHÔNG dựng 3D: làm Motion Maps 2D (`DuAn`, SKILL.md §1–5),
  ghi vào result.json `"blocked"` đã tìm những đâu. Bộ soát `kiem` chặn plan.json không có tường + căn.
- Trong dự án đã có mặt bằng thật: toà khác của dự án không có mặt bằng riêng thì dựng theo đường bao riêng (`foot`) hoặc dùng chung mặt bằng khi chủ đầu tư
  ghi các toà giống nhau. Toà của dự án lân cận (`near`) chỉ là khối minh hoạ. Không bịa hình toà, số tầng hay mặt bằng căn.
Luôn giữ dòng "Mô hình 3D minh hoạ" (khuôn tự ghi).

## 2. Tìm mặt bằng: làm ĐỦ các bước theo thứ tự, ghi từng nguồn đã thử vào result.json `"checked"`
0. **Tư liệu người dùng gửi kèm**: `{pdir}/tu_lieu/` (app chép mặt bằng, brochure, sơ đồ vào đây). Có thì dùng trước tiên.
   PDF: Read từng trang để tìm trang mặt bằng. Cần ảnh để dò mà chỉ có PDF → tìm bản ảnh của đúng trang đó trên web (bước 1–2).
   Không có bản ảnh thì báo người dùng xuất trang đó ra ảnh (chụp màn hình) và gửi lại.
1. **Trang chính thức** (chủ đầu tư, trang dự án): WebFetch, tìm mục "Mặt bằng", "Mặt bằng tầng điển hình", "Layout", "Floor plan", "Mặt bằng tổng thể".
   Tải ảnh lớn nhất: `.venv/bin/python -m thagent.tools img {pid} <url> mb_t1.jpg "<nguồn>"` → `{pdir}/assets_web/mb_t1.jpg`
   (bỏ đuôi `-300x200`, `thumb` trong link để lấy ảnh gốc).
2. **WebSearch** lần lượt, mỗi câu thử cả tên có dấu, không dấu và tên tiếng Anh, thêm tên toà nếu có:
   `mặt bằng tầng điển hình <tên>` · `mặt bằng <tên> tháp <T1>` · `layout căn hộ <tên>` · `<tên> floor plan` · `<tên> brochure pdf` ·
   `mặt bằng tổng thể <tên>` · `<tên> site plan` · `sơ đồ phân lô <tên>`.
   Nguồn hay có: trang đại lý phân phối, batdongsan.com.vn (trang dự án, mục Mặt bằng), cafeland.vn, rever.vn, onehousing.vn, homedy.com, meeyland.com;
   báo (VnExpress, CafeF, Tuổi Trẻ) thường có mặt bằng tổng thể. Tìm thẳng ảnh: `.venv/bin/python -m thagent.tools imgsearch {pid} "mặt bằng tầng điển hình <tên>"` (in danh sách `#số` → `img {pid} #số …`).
   Trang có ảnh mà WebFetch không thấy link → `.venv/bin/python -m thagent.tools imgpage {pid} <url>`.
3. **Đường bao chân toà** (để đặt toà đúng chỗ trên bản đồ): OSM (`site3d.py` tự tải nhà OSM + Overture quanh khu) → mặt bằng tổng thể ghép lên bản đồ
   (mục 4) → chân toà thấy trên ảnh vệ tinh `<du_an>_lot` z19 (toà đã xây / đang xây: đặt theo CHÂN, ảnh chụp nghiêng nên mái lệch ~10–20 m).
4. **Số tầng**: trang chính thức hoặc báo. Hai nguồn lệch nhau → dùng số của chủ đầu tư, ghi "khoảng".
5. **Đối chiếu trước khi dùng** (lỗi hay gặp):
   - Trang môi giới hay gắn nhầm ảnh của dự án khác cùng chủ đầu tư (vd ảnh CafeLand ghi Palm River nhưng là T1 Palm Heights). So hình chân toà trong mặt bằng
     với ảnh vệ tinh / flycam; không khớp thì không dùng.
   - Ảnh môi giới hay bị kéo méo (ảnh T3 Palm River bị kéo cao 8%): so tỷ lệ rộng / cao tường với bản gốc chủ đầu tư, bù bằng `KY`.
   - `plan3d.py` in sai số diện tích từng căn: lệch > 3% là đọc sai bản vẽ, dò lại.
   - Mặt bằng của một toà dùng cho toà khác chỉ khi chủ đầu tư ghi các toà giống nhau; không thì toà kia chỉ dựng khối theo đường bao riêng (`foot`).
6. Làm hết 0–5 mà vẫn không có mặt bằng tầng thật → dựng 2D. "Không tìm thấy" mà chưa qua đủ các bước là LỖI.
   Báo người dùng một câu: đã tìm ở đâu, và gửi kèm mặt bằng tầng / brochure (nút "+ Mặt bằng / brochure") thì lần sau dựng được 3D.

## 3. Dựng dữ liệu
1. **Ảnh vệ tinh**: `rmap/tools/plate.py <du_an>_city|_near|_lot <lat> <lon> <nửa rộng km> <nửa cao km> <zoom>` (zoom 15 / 17 / 19).
2. **Mặt bằng tầng**: ghi `rmap/input/<du_an>/plan_cfg.json` (ảnh, vùng cắt, đường bao + diện tích công bố từng căn, lõi, ban công, nội thất;
   xem `vi-du-palm-heights/plan_cfg.json`) → `plan3d.py <cfg> rmap/public/khu3d/<du_an>/plan.json`. Tường và sàn gỗ tự tách, tỷ lệ tự tính từ diện tích.
   Mở `plan.check.jpg` cạnh plan.json để soát. Thêm khi cần: `k` (độ phóng), `arc` (giữ cung bo góc), `neutral` (bản vẽ tô màu), `wall_min` (m),
   `wood` (phòng sàn gỗ khai tay), `erase` (xoá chữ đè lên bản vẽ).
3. **Khu đất**: ghi `rmap/input/<du_an>/site_cfg.json` (toạ độ gốc, ranh lô, từng toà: vị trí `c`, hướng `b`, số tầng, `base` = đường bao chân toà toạ độ mét;
   hồ, sân, vùng) → `site3d.py <cfg> rmap/public/khu3d/<du_an>/site.json`. Sông, đường, nhà quanh khu, cây tự lấy (OSM + Overture + tán xanh trên ảnh vệ tinh).
   Toà có hình riêng: `foot` / `body` / `bal`; khác: `style: "glass"`, `sky` (tầng vườn treo), `podium`, `sign`, `near` (toà dự án bên cạnh).
   `extra`: `bridges`, `marina`, `flow` (đường giữa sông), `palms`; khu `prom`, `plaza`.
4. `duong_dan.py rmap/public/khu3d/<du_an>/site.json` (đường vàng dẫn về dự án) và `diem.json` = điểm quanh dự án `[{"ten","o":[x,y,cao],"xa"}]`
   (toạ độ mét lấy từ `osm.py find`, khoảng cách đo thật).
5. `m3d.py du_lieu <du_an>` → in toà, căn, tiện ích (báo lỗi nếu chưa có mặt bằng tầng thật). Từ đây làm theo `khuon.md`.

Ghép sơ đồ lô / mặt bằng tổng thể vào bản đồ: lấy 3 cạnh song song với 3 con đường OSM + diện tích công bố → ra tỷ lệ và vị trí.
Kiểm chéo: một vật thứ tư (bến thuyền, quảng trường) phải rơi đúng chỗ thật.
