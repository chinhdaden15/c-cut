-- Miễn phí: tick "free" → mọi máy dùng không giới hạn, không trừ lượt thử, không bán (khác giá 0 = chưa mở bán, chỉ cho dùng thử)
ALTER TABLE products ADD COLUMN free INTEGER NOT NULL DEFAULT 0;
-- skill mới Cartoon (style riêng, skill minh-hoa): giá 0 = chưa mở bán tới khi chủ app đặt giá hoặc tick Miễn phí; combo "all" mở cả skill này
INSERT OR IGNORE INTO products (id, name, price, sort) VALUES ('minh-hoa', 'Skill Cartoon', 0, 5);
