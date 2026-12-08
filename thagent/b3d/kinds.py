"""Bảng dùng chung (build.py soát plan + chép vào plan.full.json cho bộ dựng assets/b3d/scene.js): loại bối cảnh, bầu trời, cỡ cảnh, chuyển động máy.
Mọi mã vân / mô hình / bầu trời là tài nguyên CC0 Poly Haven (thagent.b3d.assets tự tải lần đầu)."""

# loại bối cảnh → vân / mô hình mặc định (plan có thể ghi đè từng khoá)
SET_KINDS = {
    "room": {        # phòng trong nhà: sàn + 3 vách (mở phía camera) + cửa sổ + đèn trần
        "desc": "phòng trong nhà (nhà ở, văn phòng, lớp học, quán, cửa hàng…) — đặt đồ đạc bằng props",
        "tex": {"floor": "wood_floor", "wall": "painted_plaster_wall"},
        "size": [7, 6, 3.0], "time": "day"},
    "street": {      # phố: đường nhựa, vỉa hè, hai dãy nhà nhiều màu có cửa sổ, cột đèn
        "desc": "đường phố / khu phố (đi bộ, mua bán, xe cộ ngoài phố)",
        "tex": {"road": "asphalt_02", "walk": "patterned_paving", "wall": "painted_plaster_wall"},
        "models": ["street_lamp_01"], "length": 40, "time": "day"},
    "nature": {      # thiên nhiên: nền cỏ / đất, cây, bụi, đá rải ngẫu nhiên, chừa lối đi giữa
        "desc": "ngoài trời thiên nhiên (công viên, rừng, đồng quê, vườn, bãi biển với ground=coast_sand_02)",
        "tex": {"ground": "leafy_grass"},
        "models": ["island_tree_01", "jacaranda_tree", "shrub_01", "shrub_02", "shrub_04", "boulder_01", "flower_gazania"],
        "size": [60, 60], "time": "day"},
    "studio": {      # phông nền một màu cong (cyclorama) — giải thích trừu tượng, so sánh, số liệu
        "desc": "phông nền trơn một màu, ánh sáng studio — cảnh giải thích trừu tượng / so sánh / con số",
        "tex": {}, "col": [0.93, 0.78, 0.45], "time": "indoor"},
    "mine_tunnel": {
        "desc": "hầm mỏ (vòm đá, khung gỗ, đường ray, đèn lồng)",
        "tex": {"wall": "rock_wall_08", "floor": "brown_mud_rocks_01", "wood": "brown_planks_05"},
        "models": ["wooden_lantern_01"], "length": 40, "time": "indoor"},
    "mine_entrance": {
        "desc": "cửa hầm mỏ trên sườn đồi đá",
        "tex": {"floor": "rocky_trail", "rock": "rock_wall_08", "wood": "brown_planks_05"},
        "models": ["boulder_01"], "time": "day"},
}
SET_KINDS["outdoor"] = SET_KINDS["mine_entrance"]          # tên cũ

# bầu trời / giờ trong ngày → HDRI + mặt trời + ánh màu nhân vật
SKIES = {
    "day":      {"hdri": "kloofendal_43d_clear_puresky", "world": 1.0, "sun": 3.5, "sun_col": [1, .95, .86], "tint": [1, 1, 1], "fill": 0},
    "overcast": {"hdri": "kloofendal_overcast_puresky", "world": 1.2, "sun": 0.6, "sun_col": [1, 1, 1], "tint": [.95, .97, 1], "fill": 0},
    "dusk":     {"hdri": "belfast_sunset_puresky", "world": 0.9, "sun": 2.2, "sun_col": [1, .62, .38], "tint": [1, .88, .76], "fill": 20},
    "night":    {"hdri": None, "bg": [.008, .012, .03], "world": 1.0, "sun": 0.25, "sun_col": [.55, .65, 1], "tint": [.72, .78, 1], "fill": 45},
    "indoor":   {"hdri": "kloofendal_43d_clear_puresky", "world": 0.25, "sun": 0, "sun_col": [1, 1, 1], "tint": [1, .96, .9], "fill": 45},
}

# cỡ cảnh → khoảng cách camera tới nhân vật (m), độ cao điểm nhìn, ống kính, khẩu
SIZES = {
    "close":  {"dist": 1.55, "z": 1.38, "lens": 38, "fstop": 1.8},   # cận mặt (nét mặt, câu thoại chính)
    "medium": {"dist": 2.6,  "z": 1.2,  "lens": 32, "fstop": 2.2},   # trung (nửa người, cầm đồ)
    "full":   {"dist": 3.9,  "z": 1.0,  "lens": 30, "fstop": 2.8},   # toàn thân
    "wide":   {"dist": 7.0,  "z": 1.05, "lens": 26, "fstop": 4.0},   # toàn cảnh (giới thiệu nơi chốn)
    "xwide":  {"dist": 13.0, "z": 1.6,  "lens": 24, "fstop": 6.0},   # rất rộng (mở đầu / kết)
}
ANGLES = {"front": 0.12, "low": -0.75, "high": 1.5, "top": 4.0}   # độ cao camera so với điểm nhìn (× cỡ cảnh)
MOVES = ("static", "push", "pull", "orbit_l", "orbit_r", "truck_l", "truck_r", "crane_up", "crane_down", "follow")

POSES = ("none", "point", "wave", "shrug", "think", "hands_up", "sit", "jump", "shake", "dance", "cheer", "swing", "facepalm", "hold")
