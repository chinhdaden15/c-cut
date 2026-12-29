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

## 2. TỰ TÌM mặt bằng (người dùng không phải gửi): làm ĐỦ theo thứ tự, ghi từng nguồn đã thử vào result.json `"checked"`
0. **Tư liệu người dùng gửi kèm** (nếu có): `{pdir}/tu_lieu/` → dùng trước tiên. PDF: Read từng trang để tìm trang mặt bằng; cần ảnh để dò mà chỉ có PDF
   → tìm bản ảnh của đúng trang đó trên web (bước 1–2).
1. **WebSearch** 3–4 câu cùng lúc, đọc danh sách LINK (chưa cần mở từng trang):
   `mặt bằng tầng <tên> tháp / block / tòa` · `<tên> mặt bằng tầng điển hình diện tích từng căn` · `dự án <tên> layout căn hộ` · `<tên> floor plan`.
   Thử cả tên thương mại, tên tiếng Anh, tên cũ, "<khu đô thị> + mã phân khu" (vd "CT2 The Global City").
   Để TÊN DỰ ÁN trong ngoặc kép. WebSearch có tham số `mode` → dùng `"extended"` cho bước này (đã đo 12/2026: kiểu thường hay chỉ ra báo và tin rao, kiểu kỹ ra đúng trang "Mặt bằng tòa…").
   Lời tóm tắt nói "không tìm thấy mặt bằng" KHÔNG phải kết luận: nó không xem được ảnh; cứ lấy link có chữ "mặt bằng / layout" đem lục ở bước 2.
2. **Một lệnh lục hết các trang đó** (6–10 link: trang chủ đầu tư, trang dự án, trang đại lý, blog có chữ "mặt bằng"):
   `.venv/bin/python -m thagent.mat_bang tim {pid} "<tên>" "<tên khác>" <link1> <link2> …`
   → Read `{pdir}/work/mat_bang/bang.jpg`: tìm ảnh MẶT BẰNG TẦNG (nhiều căn quanh lõi thang, có mã căn), mặt bằng tổng thể, và layout từng căn (có diện tích).
   Trang chủ đầu tư hay chỉ có phối cảnh; trang đại lý / blog mới có đủ mặt bằng tầng. Trang bị chặn (403…) → bỏ qua, tìm trang khác, không vượt chặn.
   Chưa có mặt bằng tầng → WebSearch câu khác, chạy lại lệnh với link mới (kết quả cộng dồn), tối đa 3 lượt.
   Chọn được: `.venv/bin/python -m thagent.mat_bang lay {pid} <số> mb_t1.jpg` → `{pdir}/assets_web/mb_t1.jpg` (bản gốc nét nhất, kèm nguồn). Read bản gốc để đọc mã căn, diện tích.
   Mặt bằng tầng không ghi diện tích từng căn → lấy ở ảnh layout / bảng diện tích cùng bộ (cùng mã căn).
3. **Đường bao chân toà** (để đặt toà đúng chỗ trên bản đồ): OSM (`site3d.py` tự tải nhà OSM + Overture quanh khu) → mặt bằng tổng thể ghép lên bản đồ
   (mục 4) → chân toà thấy trên ảnh vệ tinh `<du_an>_lot` z19 (toà đã xây / đang xây: đặt theo CHÂN, ảnh chụp nghiêng nên mái lệch ~10–20 m).
4. **Số tầng**: trang chính thức hoặc báo. Hai nguồn lệch nhau → dùng số của chủ đầu tư, ghi "khoảng".
5. **Đối chiếu trước khi dùng** (lỗi hay gặp):
   - Trang môi giới hay gắn nhầm ảnh của dự án khác cùng chủ đầu tư (vd ảnh CafeLand ghi Palm River nhưng là T1 Palm Heights). So hình chân toà trong mặt bằng
     với ảnh vệ tinh / flycam; không khớp thì không dùng.
   - Ảnh môi giới hay bị kéo méo (ảnh T3 Palm River bị kéo cao 8%): so tỷ lệ rộng / cao tường với bản gốc chủ đầu tư, bù bằng `KY`.
   - `plan3d.py` in sai số diện tích từng căn: lệch > 3% là đọc sai bản vẽ, dò lại.
   - Mặt bằng của một toà dùng cho toà khác chỉ khi chủ đầu tư ghi các toà giống nhau; không thì toà kia chỉ dựng khối theo đường bao riêng (`foot`).
6. **Ghi kết luận** (app kiểm trước khi xuất): có → `.venv/bin/python -m thagent.mat_bang ket_luan {pid} co mb_t1.jpg "<nguồn, toà nào, đã đối chiếu gì>"`.
   Không → `… ket_luan {pid} khong "<đã tìm gì>" <link> <link> <link>` (≥ 3 trang đã mở) rồi dựng 2D. Đất nền, hạ tầng, cả khu đô thị → `… khong_can "<lý do>"`.
   Báo người dùng một câu: lấy mặt bằng ở đâu, hoặc đã tìm ở đâu mà không có. KHÔNG bảo người dùng gửi mặt bằng khi chưa làm đủ các bước trên.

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
