# Ảnh vệ tinh cho dữ liệu mẫu Palm River (src/duan.json của khuôn) — chạy trong <pdir>/rmap nếu muốn dựng lại bản mẫu.
# Tên / toạ độ / zoom đúng như bản đã duyệt (lấy từ meta.json gốc); dòng cuối tải 3 lớp nét cao pr2_city z15, pr2_near z17, pr2_fine z19.
PY="${PY:-python}"
"$PY" tools/plate.py pr_wide 10.79 106.735 16 24 14
"$PY" tools/plate.py pr_mid 10.788 106.74 6.5 9 16
"$PY" tools/plate.py pr_lot 10.7933 106.7619 1 1 18
"$PY" "$(dirname "$0")/hd_plates.py"
