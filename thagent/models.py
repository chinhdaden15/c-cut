"""Danh sách model Claude + mức suy nghĩ (effort) người dùng chọn được trong app.
Model mới ra: thêm một dòng ở MODELS là giao diện, API và phiên Claude dùng được ngay.
levels = các mức model đó nhận (theo tài liệu Claude); rec = mức chọn sẵn khi người dùng chưa chọn."""

ALL = ["low", "medium", "high", "xhigh", "max"]
OLD46 = ["low", "medium", "high", "max"]          # đời 4.6 không có mức "Rất cao"
DEFAULT_MODEL = "claude-sonnet-5-6"

MODELS = [
    {"id": "claude-sonnet-5-6", "name": "Sonnet 5.6", "note": "nhanh và tốt, khuyên dùng", "levels": ALL, "rec": "high", "group": "new"},
    {"id": "claude-opus-5-6", "name": "Opus 5.6", "note": "kỹ hơn, tốn giới hạn hơn", "levels": ALL, "rec": "medium", "group": "new"},
    {"id": "claude-fable-5-2", "name": "Fable 5.2", "note": "mạnh nhất, có thể cần mua thêm credit", "levels": ALL, "rec": "high", "group": "new"},
    {"id": "claude-haiku-5-5", "name": "Haiku 5.5", "note": "nhanh nhất, ít tốn nhất", "levels": ALL, "rec": "high", "group": "new"},
    {"id": "claude-sonnet-5-5", "name": "Sonnet 5.5", "note": "", "levels": ALL, "rec": "high", "group": "old"},
    {"id": "claude-sonnet-5", "name": "Sonnet 5", "note": "", "levels": ALL, "rec": "high", "group": "old"},
    {"id": "claude-sonnet-4-6", "name": "Sonnet 4.6", "note": "", "levels": OLD46, "rec": "medium", "group": "old"},
    {"id": "claude-opus-5-5", "name": "Opus 5.5", "note": "", "levels": ALL, "rec": "medium", "group": "old"},
    {"id": "claude-opus-5", "name": "Opus 5", "note": "", "levels": ALL, "rec": "high", "group": "old"},
    {"id": "claude-opus-4-8", "name": "Opus 4.8", "note": "", "levels": ALL, "rec": "high", "group": "old"},
    {"id": "claude-opus-4-7", "name": "Opus 4.7", "note": "", "levels": ALL, "rec": "high", "group": "old"},
    {"id": "claude-opus-4-6", "name": "Opus 4.6", "note": "", "levels": OLD46, "rec": "high", "group": "old"},
    {"id": "claude-fable-5-1", "name": "Fable 5.1", "note": "có thể cần mua thêm credit", "levels": ALL, "rec": "high", "group": "old"},
    {"id": "claude-fable-5", "name": "Fable 5", "note": "có thể cần mua thêm credit", "levels": ALL, "rec": "high", "group": "old"},
    {"id": "claude-haiku-4-5", "name": "Haiku 4.5", "note": "không có mức suy nghĩ", "levels": [], "rec": None, "group": "old"},
]
BY_ID = {m["id"]: m for m in MODELS}
# cài đặt / phần mềm ngoài (CN.AI) còn ghi tên ngắn → bản mới nhất của dòng đó
ALIAS = {"sonnet": "claude-sonnet-5-6", "opus": "claude-opus-5-6", "fable": "claude-fable-5-2", "haiku": "claude-haiku-5-5"}
# model đã chọn không dùng được (chưa mua credit, tài khoản chưa có) → lần lượt thử các model này
FALLBACK = [DEFAULT_MODEL, "sonnet"]


def resolve(mid: str | None) -> str | None:
    """tên trong cài đặt → mã model; None nếu app không biết model này."""
    mid = ALIAS.get((mid or "").strip().lower(), (mid or "").strip())
    return mid if mid in BY_ID else None


def effort_for(mid: str, effort: str | None) -> str | None:
    """mức suy nghĩ dùng được với model này: đúng mức đã chọn, không có thì mức chọn sẵn của model."""
    m = BY_ID.get(ALIAS.get(mid, mid))
    if not m or not m["levels"]:
        return None
    return effort if effort in m["levels"] else m["rec"]


def unavailable(txt: str) -> bool:
    """lỗi Claude báo vì MODEL không dùng được (khác với hết giới hạn 5 giờ / 7 ngày)."""
    t = (txt or "").lower()
    return "requires usage credits" in t or "issue with the selected model" in t or "may not have access to it" in t
