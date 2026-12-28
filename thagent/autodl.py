"""Tự tải nền hai bộ lớn không kèm bộ cài: giọng đọc (thagent/voice.py) và chép lời (Whisper). Người dùng không phải bấm gì.

Mở app → start(): tải lần lượt giọng đọc rồi chép lời; mất mạng thì tự thử lại (30 s → tối đa 10 phút một lần), tắt app giữa chừng
thì lần sau tải tiếp. Video cần bộ nào mà chưa tải xong thì need() chờ, báo phần trăm vào nhật ký việc. Tắt: CCUT_NO_AUTO_DL=1.
"""
from __future__ import annotations

import os
import shutil
import threading
import time
from pathlib import Path

from .paths import ROOT

ORDER = ("voice", "whisper")
NAME = {"voice": "bộ giọng đọc", "whisper": "bộ chép lời"}
BYTES = {"voice": 637_000_000, "whisper": 3_090_835_702}
SPARE = 1_500_000_000                       # chừa ổ đĩa sau khi tải
GIVE_UP_S = 300                             # video đang chờ mà tải lỗi liên tục chừng này giây → báo lỗi rõ thay vì chờ mãi
STATE = {k: {"running": False, "error": None, "full": False, "fresh": False} for k in ORDER}
_LOCK, _WAKE = threading.Lock(), threading.Event()
_TH: threading.Thread | None = None


def _hub() -> Path:
    from .setup_api import _hub as h
    return h()


def _have(k: str) -> bool:
    if k == "voice":
        from . import voice as V
        return V.ready()
    from .setup_api import whisper_ready
    return whisper_ready()


def _complete(k: str) -> bool:
    """không còn gì phải tải (giọng đọc: máy cũ có bản nén vẫn tải tiếp bản đầy đủ)."""
    if k == "voice":
        from . import voice as V
        return V.ready() and V.full_ready()
    return _have(k)


def _dir_bytes(k: str) -> int:
    if k == "voice":
        from . import voice as V
        m, c = V._model_paths()
        fs = [f for d in (m, c) if d.exists() for f in d.rglob("*") if "onnx_int8" not in f.parts]
    else:
        from .setup_api import _whisper_dir
        d = _whisper_dir()
        fs = list((d / "blobs").glob("*")) if (d / "blobs").exists() else []
        fs += [f for f in d.glob("snapshots/*/*") if not f.is_symlink()]      # Windows không tạo được symlink: file nằm thẳng ở đây
    n = 0
    for f in fs:
        try:
            if f.is_file():
                n += f.lstat().st_size
        except OSError:
            pass
    return n


def ready(k: str) -> bool:
    """dùng được chưa. Đang tải lần đầu thì phải đợi tải xong hẳn (file cần thiết có thể hiện ra trước vài file phụ)."""
    return _have(k) and not (STATE[k]["running"] and STATE[k]["fresh"])


def pct(k: str) -> int:
    return 100 if ready(k) else min(99, int(100 * _dir_bytes(k) / BYTES[k]))


def status(k: str) -> dict:
    return {"ready": ready(k), "running": STATE[k]["running"], "error": STATE[k]["error"], "pct": pct(k), "size_mb": round(BYTES[k] / 1e6)}


def _space(k: str) -> str | None:
    d = ROOT / "models" if k == "voice" else _hub()
    while not d.exists():
        d = d.parent
    need_b = max(0, BYTES[k] - _dir_bytes(k)) + SPARE
    free = shutil.disk_usage(d).free
    return None if free >= need_b else f"Ổ đĩa còn trống {free / 1e9:.1f} GB, cần khoảng {need_b / 1e9:.1f} GB để tải {NAME[k]} — dọn bớt rồi app tự tải tiếp"


def _fetch(k: str):
    if k == "voice":
        from . import voice as V
        V.download()
    else:
        from huggingface_hub import snapshot_download
        from .setup_api import WHISPER_REPO
        snapshot_download(WHISPER_REPO)


def _one(k: str) -> bool:
    st = STATE[k]
    full = _space(k)
    if full:
        st.update(error=full, full=True)
        return False
    st.update(running=True, fresh=not _have(k), full=False)
    try:
        _fetch(k)
        st["error"] = None
    except Exception as e:
        st["error"] = f"Chưa tải được {NAME[k]} ({type(e).__name__}) — kiểm tra mạng, app sẽ tự thử lại"
    finally:
        st["running"] = False
    return st["error"] is None and _complete(k)


def _loop():
    delay = 30
    while True:
        _WAKE.clear()
        ok = [_one(k) for k in ORDER if not _complete(k)]
        if all(ok):
            return
        delay = 30 if any(ok) else delay
        if _WAKE.wait(delay):                # người dùng bấm "Tải lại" / có video đang chờ
            delay = 30
        else:
            delay = min(delay * 2, 600)


def start() -> None:
    """chưa đủ → tải nền (mỗi lúc chỉ một luồng). Đang chờ thử lại thì thử lại ngay."""
    global _TH
    with _LOCK:
        if all(_complete(k) for k in ORDER):
            return
        if _TH and _TH.is_alive():
            if not any(STATE[k]["running"] for k in ORDER):
                _WAKE.set()
            return
        _TH = threading.Thread(target=_loop, daemon=True, name="autodl")
        _TH.start()


def start_background() -> None:
    if not (os.environ.get("CCUT_NO_AUTO_DL") or os.environ.get("CCUT_NO_AUTO_HF")):
        start()


def need(log, *packs: str, tick=lambda: None, poll: float = 2.0) -> None:
    """video cần các bộ này: chưa có thì tải và chờ. log(dòng) báo phần trăm; tick() mỗi nhịp — ném lỗi = người dùng bấm Dừng."""
    for k in packs:
        if ready(k) or (k == "whisper" and os.environ.get("CCUT_ASR_MODEL")):      # bộ kiểm tự động dùng model nhỏ
            continue
        start()
        last, bad = None, None
        while not ready(k):
            err = STATE[k]["error"] if not STATE[k]["running"] else None
            if STATE[k]["full"]:
                raise RuntimeError(STATE[k]["error"])
            bad = (bad or time.time()) if err else None
            if bad and time.time() - bad > GIVE_UP_S:
                raise RuntimeError(f"Chưa tải được {NAME[k]} — kiểm tra mạng rồi chạy lại video này")
            wait_for = next((x for x in ORDER if STATE[x]["running"]), k)     # đang tải bộ kia trước
            msg = err or f"Đang tải {NAME[wait_for]} (lần đầu dùng app): {pct(wait_for)}%"
            if msg != last:
                log(msg)
            last = msg
            tick()
            time.sleep(poll)
