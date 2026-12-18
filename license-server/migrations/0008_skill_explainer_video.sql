-- skill mới lần đầu lên app → hiện trên trang admin. Giá 0 = chưa mở bán (chỉ dùng thử) tới khi chủ app đặt giá hoặc tick Miễn phí.
INSERT OR IGNORE INTO products (id, name, price, sort) VALUES ('explainer-video', 'Skill Cartoon', 0, (SELECT COALESCE(MAX(sort), 0) + 1 FROM products WHERE id != 'all'));
-- người dùng chốt 2026-12-18: Cartoon mới để Miễn phí trước, chủ app chỉnh giá sau ở trang admin
UPDATE products SET free = 1 WHERE id = 'explainer-video';
