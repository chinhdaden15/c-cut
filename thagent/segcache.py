"""Kho đoạn video đã dựng — "sửa đâu dựng lại đó" cho mọi bộ dựng xuất theo khung (Text to Video, Voice to Motion, Giá Trị, Review, Cartoon).

Video chia thành nhiều đoạn; mỗi đoạn là một mp4 câm + số đo (.pkl), tên = dấu vân tay của MỌI THỨ ảnh hưởng tới hình trong đoạn.
Xuất lại: đoạn trùng dấu → dùng nguyên file cũ (không nén lại), chỉ dựng đoạn khác, rồi nối không mã hoá lại.
Đang dựng mà dừng / tắt app: đoạn đã xong vẫn còn, lần sau dựng tiếp."""
from __future__ import annotations

import hashlib
import json
import os
import pickle
import shutil
import subprocess
from pathlib import Path

import numpy as np

KEEP = 3                                  # số lần xuất gần nhất còn giữ đoạn (quay lại bản trước cũng nhanh)


def digest(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()[:20]


def file_sig(p) -> list | None:
    try:
        st = os.stat(p)
        return [st.st_size, st.st_mtime_ns]
    except (OSError, ValueError):
        return None


def code_sig(*files) -> str:
    """đổi bản app / đổi mã vẽ → dựng lại hết (bản đóng gói không có file .py → chỉ còn số phiên bản)."""
    from .ccut_api import APP_VERSION
    h = hashlib.sha256(APP_VERSION.encode())
    for f in files:
        try:
            h.update(Path(f).read_bytes())
        except OSError:
            pass
    return h.hexdigest()[:12]


class Store:
    def __init__(self, d: Path):
        self.dir = Path(d)
        self.dir.mkdir(parents=True, exist_ok=True)

    def mp4(self, key: str) -> Path:
        return self.dir / f"{key}.mp4"

    def stat(self, key: str) -> dict:
        return pickle.loads((self.dir / f"{key}.pkl").read_bytes())

    def has(self, key: str, frames: int) -> bool:
        try:
            s = self.stat(key)
            return s["frames"] == frames and self.mp4(key).stat().st_size == s["_size"]
        except Exception:                  # thiếu / hỏng → dựng lại đoạn đó
            return False

    def put(self, key: str, tmp_mp4: Path, stat: dict):
        """.mp4 trước, .pkl sau cùng → tắt ngang giữa chừng thì đoạn dở không bao giờ bị coi là xong."""
        (self.dir / f"{key}.pkl").unlink(missing_ok=True)
        os.replace(tmp_mp4, self.mp4(key))
        t = self.dir / f"{key}.pkl.tmp"
        t.write_bytes(pickle.dumps({**stat, "_size": self.mp4(key).stat().st_size}))
        os.replace(t, self.dir / f"{key}.pkl")

    def drop(self, key: str):
        (self.dir / f"{key}.pkl").unlink(missing_ok=True)
        self.mp4(key).unlink(missing_ok=True)

    def used(self, keys: list[str]):
        """ghi lần xuất này; xoá đoạn không thuộc KEEP lần xuất gần nhất."""
        f = self.dir / "lan_xuat.json"
        try:
            runs = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            runs = []
        runs = ([list(keys)] + [r for r in runs if r != list(keys)])[:KEEP]
        f.write_text(json.dumps(runs), encoding="utf-8")
        live = {k for r in runs for k in r}
        for p in [*self.dir.glob("*.mp4"), *self.dir.glob("*.pkl")]:
            if p.stem not in live:          # gồm cả đoạn dựng dở (tam_*) của lần bị tắt ngang
                p.unlink(missing_ok=True)

    def concat(self, keys: list[str], out: Path):
        lst = Path(out).with_suffix(".list.txt")
        esc = lambda p: Path(p).resolve().as_posix().replace("'", "'\\''")
        lst.write_text("".join(f"file '{esc(self.mp4(k))}'\n" for k in keys), encoding="utf-8")
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                            "-movflags", "+faststart", str(out)], capture_output=True, text=True)
        lst.unlink(missing_ok=True)
        if r.returncode:
            raise RuntimeError(f"nối các đoạn dựng lỗi: {r.stderr[-800:]}")

    def frame(self, key: str, i: int, w: int, h: int) -> np.ndarray | None:
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(self.mp4(key)), "-vf", f"select=eq(n\\,{i})", "-frames:v", "1",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
        return np.frombuffer(r.stdout, np.uint8).reshape(h, w, 3) if len(r.stdout) == w * h * 3 else None


def same_picture(a: np.ndarray, b: np.ndarray | None) -> bool:
    """giống nhau ngoài sai số nén H.264. So trên ảnh thu nhỏ 6 lần: viền chữ màu bị nén lệch vài điểm ảnh thì tan đi,
    chữ / hình / màu đổi thật thì vẫn lộ."""
    if b is None or a.shape != b.shape:
        return False
    import cv2
    h, w = a.shape[0] // 6, a.shape[1] // 6
    x, y = (cv2.resize(v, (w, h), interpolation=cv2.INTER_AREA).astype(np.int16) for v in (a, b))
    d = np.abs(x - y).max(axis=2)
    return float((d > 20).mean()) <= 0.0002


def spans(segs, fps: float) -> str:
    """[(a, b), …] khung → "3.0–6.5s, 12.0–14.0s" (gộp đoạn liền nhau)."""
    out: list[list[int]] = []
    for a, b in sorted(segs):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return ", ".join(f"{a / fps:.1f}–{b / fps:.1f}s" for a, b in out)


def balance(jobs: list, k: int) -> list[list]:
    """chia các đoạn (a, b, …) theo thứ tự thời gian thành k phần gần bằng số khung."""
    total = sum(j[1] - j[0] for j in jobs)
    out, cur, acc = [], [], 0
    for j in jobs:
        cur.append(j); acc += j[1] - j[0]
        if acc >= total * (len(out) + 1) / k and len(out) < k - 1:
            out.append(cur); cur = []
    return [x for x in (*out, cur) if x]
