-- skill mới lần đầu lên app → hiện trên trang admin. Giá 0 = chưa mở bán (chỉ dùng thử) tới khi chủ app đặt giá hoặc tick Miễn phí.
INSERT OR IGNORE INTO products (id, name, price, sort) VALUES ('motion-maps', 'Skill Motion Maps', 0, (SELECT COALESCE(MAX(sort), 0) + 1 FROM products WHERE id != 'all'));
-- Motion Maps trước giờ dùng tự do (app chưa kiểm bản quyền) → giữ Miễn phí cho tới khi chủ app đặt giá
UPDATE products SET free = 1 WHERE id = 'motion-maps';
