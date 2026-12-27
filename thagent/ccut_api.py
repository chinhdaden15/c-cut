"""API cho giao diện C-Cut: cài đặt, chọn file/thư mục (hộp thoại hệ thống), style, hàng chờ,
chạy dựng theo hàng chờ, tiến trình có %, tóm tắt dự án (ảnh tĩnh, dòng thời gian, nguồn, xác nhận)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
import unicodedata
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from . import pipeline as P
from . import license as L
from . import models as M
from . import schemadocs as SD

APP_VERSION = "3.1.0"
ROOT = P.ROOT
SETTINGS = ROOT / "ccut_settings.json"
VIDEO_EXT = {".mov", ".mp4", ".m4v", ".mkv", ".avi", ".mts"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"}   # style Voice to Motion nhận cả file âm thanh
V2M = "voice-to-motion"
T2V = "text-to-video"
REVIEW = "review-editor"
EV = "explainer-video"    # style Cartoon (thư viện 132 mẫu): video giải thích / hoạt hình vẽ bằng code (thagent.explainer + assets/explainer)
MM = "motion-maps"        # style Motion Maps: video dự án BĐS trên bản đồ vệ tinh (Remotion) — nhận kịch bản HOẶC file voice
REF_DIRS = {"tham_khao", "tham khao", "thamkhao", "reference", "references", "ref", "refs"}   # thư mục con = video tham khảo phong cách
router = APIRouter(prefix="/api/ccut")
WINDOW = None   # cửa sổ webview của bản cài đặt (app_main gán) → dùng hộp thoại gốc của nó

# trọng số % cho 6 bước hiển thị
STAGES = [("ingest", "Nhập", 8), ("transcribe", "Chép lời", 22), ("matting", "Tách nền", 25),
          ("plan", "Kế hoạch", 10), ("preflight", "Kiểm tra", 5), ("render", "Xuất", 30)]
# Voice to Motion: voice (âm thanh, hoặc tiếng tách từ video) → motion graphic, xuất cả dọc lẫn ngang
STAGES_REVIEW = [("analyze", "Phân tích", 22), ("select", "Chọn cảnh", 28), ("build", "Dựng", 22), ("finish", "Hoàn thiện", 20),
                 ("check", "Kiểm tra", 4), ("export", "Xuất", 4)]
STAGES_GT = [("script", "Kịch bản", 8), ("voice", "Giọng + nhạc", 25), ("plan", "Chọn hình", 25), ("render", "Xuất dọc", 42)]
STAGES_EV = [("script", "Kịch bản", 5), ("voice", "Giọng đọc", 8), ("plan", "Dựng theo mẫu Cartoon", 52), ("render", "Xuất video", 35)]
STAGES_MM = [("script", "Kịch bản", 5), ("voice", "Giọng đọc", 8), ("plan", "Bản đồ + motion", 45), ("render", "Xuất dọc", 42)]
STAGES_MM_V = [("ingest", "Nhập", 3), ("transcribe", "Chép lời", 12), ("plan", "Bản đồ + motion", 43), ("render", "Xuất dọc", 42)]
STAGES_T2V = [("script", "Kịch bản", 8), ("voice", "Giọng đọc", 15), ("plan", "Kế hoạch", 32), ("render", "Xuất dọc + ngang", 45)]
STAGES_V2M = [("ingest", "Nhập", 3), ("transcribe", "Chép lời", 20), ("clean", "Làm sạch voice", 5),
              ("plan", "Kế hoạch", 25), ("render", "Xuất dọc + ngang", 47)]
# TH2 (nhiều đoạn → 1 video): thêm 2 bước đầu
STAGES_MULTI = [("analyze", "Phân tích đoạn", 15), ("edl", "Ghép", 10), ("ingest", "Nhập", 5),
                ("transcribe", "Chép lời", 2), ("matting", "Tách nền", 20), ("plan", "Kế hoạch", 10),
                ("preflight", "Kiểm tra", 3), ("render", "Xuất", 35)]

DEFAULTS = {"project_name": "", "project_dir": str(ROOT / "projects"),
            "export_dir": str(Path.home() / "Videos" / "C-Cut"), "style": "talking-head-style",
            "build_model": M.DEFAULT_MODEL, "build_effort": None,
            "notify_sound": True, "notify_system": True,
            "review": {"category": "san_pham", "style": "truc_tiep", "intensity": "can_bang", "formats": ["9x16", "16x9"],
                       "duration": "", "subtitles": True, "notes": "", "keep": "", "remove": "", "font": ""}}

STATE = {"queue": [], "job": None, "notifications": []}
WS: dict = {}     # dự án đang mở trong lần chạy app này: {"name", "dir", "export_dir"?, "source"?, "rev"}; mở app lại = dự án mới
CLIENT = {"name": None, "at": 0.0}   # app khác điều khiển C-Cut qua API (header X-CCut-Client), lần gọi gần nhất
_WS_REV = [0]


def _info_path() -> Path | None:
    return Path(WS["dir"]) / "project_info.json" if WS else None


def _read_info(d: Path) -> dict:
    try:
        return json.loads((d / "project_info.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def _write_info(d: Path, **kw) -> dict:
    info = _read_info(d)
    info.setdefault("name", d.name); info.setdefault("created", time.strftime("%Y-%m-%d %H:%M")); info.setdefault("app", APP_VERSION)
    info.update({k: v for k, v in kw.items() if v is not None})
    (d / "project_info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    return info


def export_dir(settings: dict | None = None) -> Path:
    """thư mục xuất: của dự án đang mở (project_info.json → export_dir) nếu có, không thì cài đặt chung.
    Chấp nhận {date} trong đường dẫn → ngày hôm nay (YYYY-MM-DD)."""
    raw = WS.get("export_dir") or (settings or load_settings())["export_dir"]
    d = Path(str(raw).replace("{date}", time.strftime("%Y-%m-%d"))).expanduser()
    d.mkdir(parents=True, exist_ok=True)
    return d


def client_active(window: float = 600) -> bool:
    return bool(CLIENT["name"]) and time.time() - CLIENT["at"] < window


def _qfile() -> Path:
    """hàng chờ lưu TRONG thư mục dự án → mở lại dự án cũ là có lại đủ video + trạng thái."""
    if WS:
        return Path(WS["dir"]) / "queue.json"
    return Path(load_settings()["project_dir"]).expanduser() / "queue.json"


def save_queue():
    try:
        _qfile().write_text(json.dumps(STATE["queue"], ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


def load_queue():
    try:
        STATE["queue"] = json.loads(_qfile().read_text(encoding="utf-8"))
        for q in STATE["queue"]:
            if q["status"] in ("running", "limit", "claude", "waiting_claude"):
                q["status"] = "wait"        # app bị tắt giữa chừng → chạy lại từ checkpoint
    except Exception:
        STATE["queue"] = []
LOCK = threading.Lock()


# ---------------- cài đặt ----------------
def load_settings() -> dict:
    s = dict(DEFAULTS)
    if SETTINGS.exists():
        s.update(json.loads(SETTINGS.read_text(encoding="utf-8")))
    s["build_model"] = M.resolve(s.get("build_model")) or M.DEFAULT_MODEL      # "sonnet" / "opus" bản cũ → 5.6
    s["build_effort"] = M.effort_for(s["build_model"], s.get("build_effort"))
    if s.get("style") == "minh-hoa":                  # Cartoon cũ (3D, đã gỡ 2026-12) → Cartoon mới (thư viện mẫu explainer-video)
        s["style"] = "explainer-video"
    if WS.get("export_dir"):
        s["export_dir_global"] = s["export_dir"]
        s["export_dir"] = str(WS["export_dir"]).replace("{date}", time.strftime("%Y-%m-%d"))
    P.PROJECTS = Path(WS["dir"]) if WS else Path(s["project_dir"])
    os.environ["CCUT_ASR_LANG"] = s.get("asr_language") or "auto"     # chép lời (app + lệnh Claude chạy) theo cài đặt
    return s


class SettingsIn(BaseModel):
    project_name: str | None = None
    project_dir: str | None = None
    export_dir: str | None = None
    style: str | None = None
    build_model: str | None = None          # mã model trong models.MODELS (hoặc tên ngắn sonnet / opus / haiku / fable)
    build_effort: str | None = None         # mức suy nghĩ: low | medium | high | xhigh | max (tuỳ model)
    th_formats: list[str] | None = None     # Talking Head: ["9x16"], ["16x9"] hoặc cả hai
    ui_lang: str | None = None            # ngôn ngữ giao diện: vi | en (Claude trao đổi bằng ngôn ngữ này)
    google_maps_key: str | None = None    # Map Tiles API — nền vệ tinh cho cảnh bản đồ
    asr_language: str | None = None        # ngôn ngữ nói trong clip: "auto" (Whisper tự nhận) hoặc mã ngôn ngữ
    notify_sound: bool | None = None
    notify_system: bool | None = None
    review: dict | None = None


@router.put("/settings")
def put_settings(body: SettingsIn):
    if body.build_model is not None and not M.resolve(body.build_model):
        raise HTTPException(400, f"Không có model “{body.build_model}”. Chọn một trong: " + ", ".join(M.BY_ID))
    if body.build_effort is not None and body.build_effort not in M.ALL:
        raise HTTPException(400, f"Không có mức suy nghĩ “{body.build_effort}”. Chọn một trong: " + ", ".join(M.ALL))
    s = load_settings()
    if "export_dir_global" in s:
        s["export_dir"] = s.pop("export_dir_global")
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    if WS and upd.get("export_dir"):              # đang mở dự án → thư mục xuất của riêng dự án này (và làm mặc định cho dự án sau)
        WS["export_dir"] = upd["export_dir"]; _write_info(Path(WS["dir"]), export_dir=upd["export_dir"])
    s.update(upd)
    for k in ("project_dir", "export_dir"):
        Path(str(s[k]).replace("{date}", time.strftime("%Y-%m-%d"))).expanduser().mkdir(parents=True, exist_ok=True)
    old = load_settings(); old = (old["build_model"], old["build_effort"])
    SETTINGS.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    s = load_settings()
    j = STATE.get("job")
    if upd.get("style") and not (j and j.get("state") == "running"):
        # chưa dựng: đổi kiểu = đổi cho mọi việc đang chờ (thả file trước, chọn kiểu sau rồi bấm Bắt đầu).
        # ĐANG dựng: việc đã thêm giữ đúng kiểu lúc thêm (CN.AI đổi kiểu cho việc sau không làm việc trước dựng sai).
        for q in STATE["queue"]:
            if q.get("status") in ("wait", "failed") and q.get("kind") not in ("t2v", "review", "multi"):
                q["style"] = upd["style"]
        save_queue()
    if (s["build_model"], s["build_effort"]) != old:      # đổi model / mức suy nghĩ → phiên đang rảnh khởi động lại
        from . import agent as A
        for x in A.SESSIONS.values():
            x.reset_model()
            if not x.busy:
                x.stop()
    return s


# ---------------- dự án (mỗi lần mở app) ----------------
def _ws_name(parent: Path, base="Dự Án Mới") -> str:
    n, name = 1, base
    while (parent / name).exists():
        n += 1; name = f"{base} {n}"
    return name


@router.get("/workspace")
def ws_get(parent: str | None = None):
    s = load_settings()
    par = Path(parent or s["project_dir"]).expanduser()
    return {"current": WS or None, "parent": str(par), "suggest": _ws_name(par)}


class WsIn(BaseModel):
    name: str
    parent: str
    export_dir: str | None = None     # thư mục xuất riêng của dự án (lưu project_info.json); có thể chứa {date}
    source: str | None = None         # ai tạo: "CN.AI"… (bỏ trống = người dùng bấm trong app)


def _clean_name(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*]', "", name).strip().rstrip(".") or "Dự Án Mới"


def _busy_guard():
    if STATE["job"] and STATE["job"]["state"] in ("running", "paused"):
        raise HTTPException(409, "Đang dựng — dừng trước khi đổi dự án")


def _activate(d: Path, source: str | None, export: str | None, new: bool):
    """đặt d làm dự án đang mở (dùng chung cho Dự án mới / Mở dự án cũ / ensure)."""
    from . import agent as A
    A.reset_all()
    info = _write_info(d, export_dir=export, **({"created_by": source} if new and source else {}))
    _WS_REV[0] += 1
    WS.clear()
    WS.update(name=d.name, dir=str(d), rev=_WS_REV[0], source=source or None)
    if info.get("export_dir"):
        WS["export_dir"] = info["export_dir"]
    os.environ["CCUT_PROJECTS"] = str(d)          # các lệnh Claude chạy (design, preflight, tools…) tìm đúng dự án
    STATE.update(job=None, notifications=[])
    raw = json.loads(SETTINGS.read_text(encoding="utf-8")) if SETTINGS.exists() else {}
    raw.update(project_dir=str(d.parent), project_name=d.name)
    SETTINGS.write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding="utf-8")
    load_settings()
    if new:
        STATE["queue"] = []
        save_queue()
    else:
        load_queue()
        if not STATE["queue"]:                    # dự án tạo bằng bản cũ: hàng chờ chưa lưu riêng / đã bị ghi đè → dựng lại từ các thư mục video
            STATE["queue"] = _rebuild_queue(d)
            save_queue()


def _ws_out(created: bool | None = None) -> dict:
    out = {"current": WS, "videos": len(STATE["queue"]), "export_dir": str(export_dir())}
    if created is not None:
        out["created"] = created
    return out


@router.post("/workspace")
def ws_create(body: WsIn):
    """“＋ Dự án mới”: luôn tạo thư mục mới (trùng tên → thêm số)."""
    _busy_guard()
    par = Path(body.parent).expanduser()
    base = _clean_name(body.name)
    try:
        par.mkdir(parents=True, exist_ok=True)
        name = base if not (par / base).exists() else _ws_name(par, base)
        d = par / name
        d.mkdir()
    except OSError as e:
        raise HTTPException(400, f"Không tạo được thư mục: {e}")
    _activate(d, body.source, body.export_dir, True)
    return _ws_out(True)


@router.post("/workspace/ensure")
def ws_ensure(body: WsIn):
    """như khung “Dự án”: đã có dự án tên này trong parent → mở lại (Mở dự án cũ), chưa có → tạo (＋ Dự án mới).
    Đang mở đúng dự án đó → giữ nguyên (không reset Claude/hàng chờ). Không bao giờ sinh “… 2”, “… 3”."""
    par = Path(body.parent).expanduser()
    d = par / _clean_name(body.name)
    if WS and d.is_dir() and Path(WS["dir"]).resolve() == d.resolve():
        if body.export_dir and body.export_dir != WS.get("export_dir"):
            WS["export_dir"] = body.export_dir; _write_info(d, export_dir=body.export_dir)
        if body.source:
            WS["source"] = body.source
        return _ws_out(False)
    _busy_guard()
    if d.exists() and not d.is_dir():
        raise HTTPException(400, f"“{d}” là file, không phải thư mục")
    created = not d.exists()
    try:
        d.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise HTTPException(400, f"Không tạo được thư mục: {e}")
    _activate(d, body.source, body.export_dir, created)
    return _ws_out(created)


class ExportIn(BaseModel):
    dir: str | None = None     # None/"" → bỏ thư mục riêng, dùng cài đặt chung


@router.put("/workspace/export_dir")
def ws_export(body: ExportIn):
    if not WS:
        raise HTTPException(400, "Chưa mở dự án")
    d = Path(WS["dir"])
    info = _read_info(d)
    if body.dir:
        WS["export_dir"] = info["export_dir"] = body.dir
    else:
        WS.pop("export_dir", None); info.pop("export_dir", None)
    (d / "project_info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    return _ws_out()


@router.get("/workspace/list")
def ws_list(parent: str | None = None):
    """dự án đã có trong thư mục lưu dữ liệu (mới nhất trước): tên, ngày, số video, đã xong."""
    par = Path(parent or load_settings()["project_dir"]).expanduser()
    out = []
    for d in (x for x in par.iterdir() if x.is_dir()) if par.exists() else []:
        if not (d / "project_info.json").exists():
            continue
        try:
            q = json.loads((d / "queue.json").read_text(encoding="utf-8")) if (d / "queue.json").exists() else []
        except Exception:
            q = []
        mt = max([d.stat().st_mtime] + [p.stat().st_mtime for p in d.glob("*/chat.json")] + [p.stat().st_mtime for p in d.glob("queue.json")])
        out.append({"name": d.name, "dir": str(d), "modified": int(mt), "videos": len(q),
                    "done": sum(1 for x in q if x.get("status") == "done"), "current": bool(WS) and Path(WS["dir"]) == d})
    return {"parent": str(par), "projects": sorted(out, key=lambda x: -x["modified"])[:50]}


class WsOpenIn(BaseModel):
    dir: str
    source: str | None = None


@router.post("/workspace/open")
def ws_open(body: WsOpenIn):
    """mở lại dự án cũ: hàng chờ, trạng thái từng video, chat với Claude, video đã xuất."""
    _busy_guard()
    d = Path(body.dir).expanduser()
    if not d.is_dir():
        raise HTTPException(400, "Không thấy thư mục dự án")
    _activate(d, body.source, None, False)
    return _ws_out()


def _rebuild_queue(d: Path) -> list[dict]:
    """đọc lại các video đã làm trong thư mục dự án (mỗi thư mục con = một video): tên, nguồn, trạng thái, video đã xuất."""
    out = []
    for sub in sorted((x for x in d.iterdir() if x.is_dir()), key=lambda x: x.stat().st_mtime):
        item = None
        try:
            pj = sub / "project.json"
            if pj.exists():                                              # Talking Head / nhiều đoạn
                p = json.loads(pj.read_text(encoding="utf-8"))
                src = (p.get("source") or {}).get("path") or str(sub)
                files = [r["file"] for r in p.get("renders", []) if r.get("file")]
                files = [str(ROOT / f) if not Path(f).is_absolute() else f for f in files]
                files = [f for f in files if Path(f).is_file()]
                dur = (p.get("source") or {}).get("duration") or 0
                item = {"name": Path(src).name if src else sub.name, "path": src, "kind": "multi" if (sub / "edl.json").exists() else None,
                        "files": files[-1:], "meta": f"{int(dur // 60)}:{int(dur % 60):02d} · dự án cũ"}
            elif (sub / "script.json").exists():                          # Text to Video
                files = sorted((sub / "versions").glob("*/*.mp4"), key=lambda x: x.stat().st_mtime) if (sub / "versions").exists() else []
                item = {"name": sub.name, "path": f"t2v:old:{sub.name}", "kind": "t2v", "files": [str(x) for x in files[-2:]], "meta": "Text to Video · dự án cũ"}
            elif (sub / "transcript.json").exists():                      # Voice to Motion
                files = sorted((sub / "versions").glob("*/*.mp4"), key=lambda x: x.stat().st_mtime) if (sub / "versions").exists() else []
                item = {"name": sub.name, "path": str(next(sub.glob("voice.*"), sub)), "kind": None, "files": [str(x) for x in files[-2:]],
                        "meta": "Voice to Motion · dự án cũ"}
            elif (sub / "review" / "edit.json").exists():                 # Review
                files = sorted((sub / "review" / "versions").glob("*/review_*.mp4"), key=lambda x: x.stat().st_mtime) if (sub / "review" / "versions").exists() else []
                item = {"name": sub.name, "path": str(sub), "kind": "review", "files": [str(x) for x in files[-2:]], "meta": "Review · dự án cũ"}
        except Exception:
            item = None
        if item:
            files = item.pop("files")
            q = {"status": "done" if files else "wait", "project": sub.name, "script": None, **item}
            if files:
                q["output"], q["outputs"] = files[0], files
            out.append(q)
    return out


class RenameIn(BaseModel):
    name: str


@router.put("/workspace/name")
def ws_rename(body: RenameIn):
    """đổi tên dự án đang mở = đổi tên thư mục + sửa đường dẫn cũ ghi trong các file json/py của dự án."""
    from . import agent as A
    if not WS:
        raise HTTPException(400, "Chưa mở dự án")
    if (STATE["job"] and STATE["job"]["state"] == "running") or any(x.busy for x in A.SESSIONS.values()):
        raise HTTPException(409, "Đang dựng hoặc Claude đang làm — chờ xong rồi đổi tên")
    name = re.sub(r'[<>:"/\\|?*]', "", body.name).strip().rstrip(".")
    if not name:
        raise HTTPException(400, "Tên không hợp lệ")
    old = Path(WS["dir"])
    new = old.parent / name
    if new == old:
        return {"current": WS}
    if new.exists() and new.resolve() != old.resolve():     # cho phép chỉ đổi hoa/thường trên ổ không phân biệt
        raise HTTPException(409, f"Đã có thư mục “{name}” — chọn tên khác")
    A.reset_all()                                 # Claude giữ đường dẫn cũ → mở lại phiên (lịch sử chat vẫn còn)
    try:
        old.rename(new)
    except OSError as e:
        raise HTTPException(400, f"Không đổi được tên thư mục (có file đang mở?): {e}")
    pairs = {json.dumps(str(old), ensure_ascii=a)[1:-1]: json.dumps(str(new), ensure_ascii=a)[1:-1] for a in (False, True)}
    pairs[str(old)] = str(new)
    for f in [*new.rglob("*.json"), *new.rglob("*.py")]:
        try:
            t = f.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        t2 = t
        for a, b in pairs.items():
            t2 = t2.replace(a, b)
        if t2 != t:
            f.write_text(t2, encoding="utf-8")
    pj = new / "project_info.json"
    if pj.exists():
        info = json.loads(pj.read_text(encoding="utf-8"))
        info["name"] = name
        pj.write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    for q in STATE["queue"]:
        for k in ("path", "output", "final"):
            if isinstance(q.get(k), str) and q[k].startswith(str(old)):
                q[k] = str(new) + q[k][len(str(old)):]
        if q.get("clips"):
            q["clips"] = [str(new) + c[len(str(old)):] if c.startswith(str(old)) else c for c in q["clips"]]
    WS.update(name=name, dir=str(new))
    os.environ["CCUT_PROJECTS"] = str(new)
    s = load_settings()
    s["project_name"] = name
    SETTINGS.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    load_settings()
    save_queue()
    return {"current": WS}


# ---------------- hộp thoại chọn file/thư mục của hệ điều hành ----------------
class PickIn(BaseModel):
    kind: str = "folder"     # folder | video | zip | script | docs (mặt bằng / brochure: ảnh + PDF)


def _job_running() -> bool:
    j = STATE.get("job")
    return bool(j and j.get("state") == "running")


try:
    from . import agent as _A0
    _A0.LIMITS_HOLD = _job_running       # đang dựng thì không gọi Claude đo giới hạn nền
except Exception:
    pass


@router.post("/usage/refresh")
def usage_refresh():
    from . import agent as A
    A.refresh_limits()
    return A.claude_status()


@router.post("/pick")
def pick(body: PickIn):
    if WINDOW is not None:
        import webview
        if body.kind == "folder":
            r = WINDOW.create_file_dialog(webview.FileDialog.FOLDER)
        else:
            types = {"zip": ("Zip (*.zip)",), "script": ("Kịch bản (*.txt;*.srt;*.docx;*.md)",),
                     "docs": ("Mặt bằng / brochure (*.jpg;*.jpeg;*.png;*.webp;*.pdf)",)}.get(
                body.kind, ("Video và âm thanh (*.mov;*.mp4;*.m4v;*.mkv;*.avi;*.mts;*.MOV;*.MP4;*.mp3;*.wav;*.m4a;*.aac;*.flac;*.ogg)",)
                if load_settings().get("style") in (V2M, REVIEW, MM) else ("Video (*.mov;*.mp4;*.m4v;*.mkv;*.avi;*.mts;*.MOV;*.MP4)",))
            r = WINDOW.create_file_dialog(webview.FileDialog.OPEN, file_types=types)
        return {"path": (r[0] if isinstance(r, (list, tuple)) else r) if r else None}
    if sys.platform == "darwin":
        if body.kind == "folder":
            script = 'POSIX path of (choose folder with prompt "Chọn thư mục")'
        else:
            types = {"zip": '{"zip"}', "script": '{"txt","srt","docx","md"}', "docs": '{"public.image","com.adobe.pdf"}'}.get(
                body.kind, '{"public.movie","public.audio"}' if load_settings().get("style") in (V2M, REVIEW, MM) else '{"public.movie"}')
            script = f'POSIX path of (choose file with prompt "Chọn file" of type {types})'
        r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    elif os.name == "nt":
        if body.kind == "folder":
            ps = ("Add-Type -AssemblyName System.Windows.Forms;$d=New-Object System.Windows.Forms.FolderBrowserDialog;"
                  "if($d.ShowDialog() -eq 'OK'){$d.SelectedPath}")
        else:
            flt = {"zip": "Zip (*.zip)|*.zip", "script": "Kịch bản|*.txt;*.srt;*.docx;*.md", "docs": "Mặt bằng / brochure|*.jpg;*.jpeg;*.png;*.webp;*.pdf"}.get(
                body.kind, "Video/âm thanh|*.mov;*.mp4;*.m4v;*.mkv;*.avi;*.mts;*.mp3;*.wav;*.m4a;*.aac;*.flac;*.ogg"
                if load_settings().get("style") in (V2M, REVIEW, MM) else "Video|*.mov;*.mp4;*.m4v;*.mkv;*.avi;*.mts")
            ps = (f"Add-Type -AssemblyName System.Windows.Forms;$d=New-Object System.Windows.Forms.OpenFileDialog;"
                  f"$d.Filter='{flt}';if($d.ShowDialog() -eq 'OK'){{$d.FileName}}")
        r = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", ps], capture_output=True, text=True)
    else:
        raise HTTPException(501, "Hệ điều hành chưa hỗ trợ hộp thoại")
    path = r.stdout.strip()
    return {"path": path or None}


# ---------------- video đã xuất: lưu về / mở thư mục (giống nhau trên Mac và Windows) ----------------
class OutIn(BaseModel):
    path: str


def _video_path(raw: str) -> Path:
    p = Path(raw).expanduser()
    if not p.is_file() or p.suffix.lower() not in VIDEO_EXT:
        raise HTTPException(404, "Không thấy file video")
    return p


@router.post("/output/save")
def output_save(body: OutIn):
    src = _video_path(body.path)
    dest = None
    if WINDOW is not None:
        import webview
        r = WINDOW.create_file_dialog(webview.FileDialog.SAVE, save_filename=src.name,
                                      directory=str(export_dir()))
        dest = (r[0] if isinstance(r, (list, tuple)) else r) if r else None
    elif sys.platform == "darwin":
        r = subprocess.run(["osascript", "-e", f'POSIX path of (choose file name with prompt "Lưu video" default name "{src.name}")'],
                           capture_output=True, text=True)
        dest = r.stdout.strip() or None
    elif os.name == "nt":
        ps = ("Add-Type -AssemblyName System.Windows.Forms;$d=New-Object System.Windows.Forms.SaveFileDialog;"
              f"$d.FileName='{src.name}';$d.Filter='Video|*.mp4';if($d.ShowDialog() -eq 'OK'){{$d.FileName}}")
        dest = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", ps], capture_output=True, text=True).stdout.strip() or None
    if not dest:
        return {"saved": None}
    dest = Path(dest)
    if dest.suffix.lower() != src.suffix.lower():
        dest = dest.with_name(dest.name + src.suffix)
    if dest.resolve() != src.resolve():
        shutil.copy2(src, dest)
    return {"saved": str(dest)}


@router.post("/output/reveal")
def output_reveal(body: OutIn):
    p = _video_path(body.path)
    if sys.platform == "darwin":
        subprocess.Popen(["open", "-R", str(p)])
    elif os.name == "nt":
        subprocess.Popen(["explorer", "/select,", str(p)])
    else:
        subprocess.Popen(["xdg-open", str(p.parent)])
    return {"ok": True}


# ---------------- trạng thái công cụ ----------------
def frozen_check():
    """bản cài đặt: python/thư viện/ffmpeg/font/SFX đã nhúng sẵn — chỉ kiểm phần cần có trên máy."""
    from .paths import RES
    items = []
    add = lambda item, ok, detail="", miss="missing": items.append({"item": item, "status": "ok" if ok else miss, "detail": detail})
    ff = shutil.which("ffmpeg")
    add("ffmpeg (đi kèm)", bool(ff), ff or "")
    add("model tách nền RVM", (ROOT / "models" / "rvm_mobilenetv3_fp32.onnx").exists())
    add("font Montserrat", (ROOT / "assets" / "fonts" / "Montserrat-VF.ttf").exists())
    add("bộ SFX", any((ROOT / "assets" / "sfx").glob("*")))
    hf = Path(os.environ.get("HF_HOME") or Path.home() / ".cache" / "huggingface") / "hub"
    add("model chép lời Whisper", any(hf.glob("models--Systran--faster-whisper-large-v3/snapshots/*/model.bin")),
        "tải ~3 GB ở lần chép lời đầu tiên", miss="warn")
    cl = shutil.which("claude")
    add("Claude Code", bool(cl), cl or "chưa cài — xem Hướng dẫn sử dụng")
    if os.name == "nt":
        add("Git for Windows (Claude Code cần)", bool(shutil.which("bash") or Path(r"C:\Program Files\Git\bin\bash.exe").exists()))
    (ROOT / "kit").mkdir(exist_ok=True)
    (ROOT / "kit" / ".installed.json").write_text(json.dumps(
        {"ok": all(i["status"] != "missing" for i in items), "items": items}, ensure_ascii=False, indent=1), encoding="utf-8")


@router.post("/syscheck")
def syscheck():
    from .paths import FROZEN
    if FROZEN:
        frozen_check()
        return system_status()
    py = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    subprocess.run([str(py if py.exists() else sys.executable), str(ROOT / "kit" / "install.py"), "--check"],
                   capture_output=True, text=True, cwd=ROOT)
    return system_status()


def system_status() -> dict:
    f = ROOT / "kit" / ".installed.json"
    if not f.exists():
        return {"level": "warn", "label": "Chưa kiểm tra công cụ", "items": []}
    d = json.loads(f.read_text(encoding="utf-8"))
    missing = [i for i in d["items"] if i["status"] == "missing"]
    warn = [i for i in d["items"] if i["status"] == "warn"]
    if missing:
        return {"level": "error", "label": f"Thiếu {len(missing)} công cụ", "items": d["items"]}
    if warn:
        return {"level": "warn", "label": f"{len(warn)} mục cần chú ý", "items": d["items"]}
    return {"level": "ok", "label": "Công cụ đủ", "items": d["items"]}


# ---------------- style ----------------
def list_styles() -> list[dict]:
    reg = json.loads((ROOT / "styles.json").read_text(encoding="utf-8")) if (ROOT / "styles.json").exists() else {}
    out = []
    for skill in sorted((ROOT / ".claude" / "skills").glob("*/style.json")):
        st = json.loads(skill.read_text(encoding="utf-8"))
        slug = skill.parent.name
        if st.get("hidden") and not os.environ.get("CCUT_SHOW_HIDDEN"):      # skill đang làm, chưa phát hành
            continue
        md = (skill.parent / "SKILL.md").read_text(encoding="utf-8")
        desc = re.search(r"description:\s*(.+)", md)
        out.append({"slug": slug, "name": reg.get(slug, {}).get("name", st.get("name", slug)),
                    "version": st.get("version") or reg.get(slug, {}).get("version", "?"),   # số thật trong skill (styles.json cũ ghi cứng 1.2.0)
                    "summary": st.get("summary") or (desc.group(1)[:90] + "…" if desc else "")})
    return out


class PathIn(BaseModel):
    path: str


@router.post("/styles/import")
def import_style(body: PathIn):
    from .stylepack import install
    p = Path(body.path).expanduser()
    if not p.exists() or p.suffix.lower() != ".zip":
        raise HTTPException(400, "Chọn file style dạng .zip")
    try:
        res = install(p, ROOT, run_installer=True)
    except Exception as e:
        raise HTTPException(400, f"Không cài được style: {e}")
    notify("ok", f"Đã thêm {res['name']} v{res['version']}")
    return {"result": res, "styles": list_styles()}


# ---------------- hàng chờ ----------------
class PathsIn(BaseModel):
    paths: list[str]
    docs: list[str] | None = None   # Motion Maps: mặt bằng / brochure / sơ đồ gửi kèm (ảnh, PDF) → <pdir>/tu_lieu


DOC_EXT = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}


def _docs(paths: list[str] | None) -> list[str]:
    """tư liệu dự án gửi kèm việc Motion Maps: chỉ ảnh + PDF có thật trên máy."""
    out = []
    for x in paths or []:
        f = Path(x).expanduser()
        if not f.is_file():
            raise HTTPException(400, f"không có file tư liệu: {x}")
        if f.suffix.lower() not in DOC_EXT:
            raise HTTPException(400, f"tư liệu chỉ nhận ảnh (jpg, png, webp) hoặc PDF: {f.name}")
        out.append(str(f.resolve()))
    return out


def _media_ext() -> set:
    st = load_settings().get("style")
    return VIDEO_EXT | (AUDIO_EXT if st in (V2M, REVIEW, MM) else set()) | (IMG_EXT if st == REVIEW else set())


def _review_files(paths: list[Path]) -> tuple[list[str], list[str]]:
    """Review: cả thư mục = MỘT review. Tư liệu dựng = mọi video/ảnh/âm thanh; thư mục con tham_khao/reference/ref = chỉ tham khảo."""
    clips, refs = [], []
    ext = VIDEO_EXT | AUDIO_EXT | IMG_EXT
    for p in paths:
        if p.is_dir():
            for x in sorted(p.rglob("*")):
                if x.is_file() and x.suffix.lower() in ext and not x.name.startswith("."):
                    (refs if any(part.lower() in REF_DIRS for part in x.relative_to(p).parts[:-1]) else clips).append(str(x))
        elif p.is_file() and p.suffix.lower() in ext:
            clips.append(str(p))
    return clips, refs


def _add_review(paths: list[Path], script: str | None = None) -> list[str]:
    clips, refs = _review_files(paths)
    if not clips:
        return []
    root = paths[0] if paths[0].is_dir() else paths[0].parent
    name = root.name if paths[0].is_dir() else Path(clips[0]).stem
    item = next((q for q in STATE["queue"] if q.get("kind") == "review" and q["path"] == str(root) and q["status"] == "wait"), None)
    if item:     # thêm tư liệu vào review đang chờ
        item["clips"] = sorted(set(item["clips"]) | set(clips)); item["refs"] = sorted(set(item.get("refs", [])) | set(refs))
        item["script"] = script or item.get("script")
    else:
        item = {"path": str(root), "name": name, "kind": "review", "clips": clips, "refs": refs, "status": "wait", "project": None, "script": script}
        STATE["queue"].append(item)
    item["meta"] = f"{len(item['clips'])} tư liệu" + (f" · {len(item['refs'])} tham khảo" if item.get("refs") else "")
    return [name]


def _add_video(f: Path, script: str | None = None) -> bool:
    if f.suffix.lower() not in _media_ext() or not f.exists() or str(f) in [q["path"] for q in STATE["queue"]]:
        return False
    try:
        if f.suffix.lower() in AUDIO_EXT:
            d = float(json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(f)],
                                                capture_output=True, text=True).stdout)["format"]["duration"])
            meta = f"{int(d // 60)}:{int(d % 60):02d} · âm thanh"
        else:
            info = P.probe_source(str(f))
            meta = f"{int(info.duration // 60)}:{int(info.duration % 60):02d} · {min(info.width, info.height)}p" + \
                (" · chỉ lấy tiếng" if load_settings().get("style") in (V2M, MM) else "")
    except Exception:
        meta = "không đọc được"
    STATE["queue"].append({"path": str(f), "name": f.name, "meta": meta, "status": "wait", "project": None,
                           "script": script or None, "style": load_settings().get("style")})
    return True


def _item_style(item: dict, settings: dict) -> str:
    """kiểu dựng của MỘT việc: kiểu lúc thêm vào hàng chờ (item["style"]), không theo cài đặt chung lúc bấm chạy —
    CN.AI / người dùng đổi kiểu cho việc sau trong khi hàng chờ đang chạy thì việc trước không bị dựng sai kiểu.
    File chỉ có tiếng (việc cũ chưa ghi kiểu) không bao giờ đi Talking Head (cần hình) → Voice to Motion."""
    kind = item.get("kind")
    if kind == "review":
        return REVIEW
    if kind == "t2v":
        return T2V
    st = item.get("style") or settings.get("style")
    if kind != "multi" and Path(str(item.get("path", ""))).suffix.lower() in AUDIO_EXT and st not in (V2M, REVIEW, MM):
        st = V2M
    return st


@router.post("/queue/add")
def queue_add(body: PathsIn):
    if load_settings().get("style") == REVIEW:     # mọi file/thư mục thả cùng lúc = một review
        added = _add_review([Path(x).expanduser() for x in body.paths]); save_queue()
        return {"added": added, "queue": STATE["queue"]}
    added = []
    for raw in body.paths:
        p = Path(raw).expanduser()
        mats = _materials(p) if p.is_dir() and load_settings().get("style") in (V2M, MM) else []
        docs = _docs(body.docs) if load_settings().get("style") == MM else []
        for f in (_videos(p) if p.is_dir() else [p]):
            if _add_video(f):
                if mats:
                    STATE["queue"][-1]["materials"] = mats
                if docs:
                    STATE["queue"][-1]["docs"] = docs
                added.append(f.name)
    save_queue()
    return {"added": added, "queue": STATE["queue"]}


# ---------------- thư mục: đoán loại + gán kịch bản ----------------
SCRIPT_EXT = {".txt", ".docx", ".srt", ".md"}
CAMERA_NAME = re.compile(r"^(img|dsc|dscf|mvi|vid|pxl|gx|gopr|c)[_-]?\d+$", re.I)


def _videos(d: Path) -> list[Path]:
    return sorted((x for x in d.iterdir() if x.suffix.lower() in _media_ext() and not x.name.startswith(".")),
                  key=lambda x: [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", x.name)])


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower()).replace("đ", "d")
    return re.sub(r"[^a-z0-9]+", "", "".join(c for c in t if unicodedata.category(c) != "Mn"))


IMG_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def _materials(d: Path) -> list[str]:
    """tư liệu dùng chung cho Voice to Motion: ảnh ở thư mục gốc + mọi ảnh/video trong thư mục con (b-roll, ảnh trám)."""
    ext = IMG_EXT | ({".pdf"} if load_settings().get("style") == MM else set())     # Motion Maps: brochure / mặt bằng PDF
    out = [x for x in d.iterdir() if x.is_file() and x.suffix.lower() in ext and not x.name.startswith(".")]
    for sub in (x for x in d.iterdir() if x.is_dir() and not x.name.startswith(".")):
        out += [x for x in sub.rglob("*") if x.is_file() and not x.name.startswith(".")
                and x.suffix.lower() in ext | VIDEO_EXT]
    return [str(x) for x in sorted(out)]


def _guess_mode(vids: list[Path]) -> tuple[str, str]:
    if load_settings().get("style") == REVIEW:
        return "review", "Review: cả thư mục là MỘT video review (thư mục con tham_khao/ = video tham khảo)"
    if load_settings().get("style") in (V2M, MM):
        return "separate", "Mỗi file âm thanh/video là một video riêng (chỉ lấy tiếng)"
    if len(vids) < 2:
        return "separate", "chỉ có 1 video"
    stems = [v.stem for v in vids]
    if all(CAMERA_NAME.match(s) for s in stems):
        return "one", "tên file mặc định của máy quay — thường là các đoạn quay cho 1 video"
    bases = {re.sub(r"(take|tk|part|phan|doan|clip|cut)?\d+$", "", _norm(s)) for s in stems}
    if len(bases) == 1 and next(iter(bases)):
        return "one", f"các file cùng tên “{stems[0]}…” đánh số liên tiếp"
    return "separate", "tên các file khác nhau"


HEADING = re.compile(r"^\s*(#+\s*.+|(video|clip|kịch bản|kich ban|kb|phần|phan|bài|bai)\s*\d+.*|\d+\s*[.)]\s*\S.{0,60})$", re.I)


def _split_shared(text: str, vids: list[Path]) -> dict[str, tuple[str, str]]:
    """Tách 1 kịch bản chung thành từng mục theo dòng tiêu đề → {tên video: (nội dung, nhãn mục)}."""
    lines = text.splitlines()
    keys = {v.name: _norm(v.stem) for v in vids}
    heads = [i for i, l in enumerate(lines) if l.strip() and (HEADING.match(l) or any(k and k in _norm(l) for k in keys.values()))
             and len(l.strip()) <= 80]
    if not heads:
        return {}
    secs = []
    for a, b in zip(heads, heads[1:] + [len(lines)]):
        body = "\n".join(lines[a + 1:b]).strip()
        if body:
            secs.append((lines[a].strip().lstrip("#").strip(), body))
    out, rest = {}, []
    for title, body in secs:
        hit = next((n for n, k in keys.items() if k and k in _norm(title) and n not in out), None)
        (out.__setitem__(hit, (body, title)) if hit else rest.append((title, body)))
    for v in vids:                       # mục không nêu tên video → gán theo thứ tự
        if v.name not in out and rest:
            title, body = rest.pop(0)
            out[v.name] = (body, title + " (theo thứ tự)")
    return out


class FolderIn(BaseModel):
    path: str


@router.post("/folder/inspect")
def folder_inspect(body: FolderIn):
    d = Path(body.path).expanduser()
    if not d.is_dir():
        raise HTTPException(400, "Không phải thư mục")
    vids = _videos(d)
    if not vids:
        raise HTTPException(400, "Thư mục không có video")
    scripts = sorted(x for x in d.iterdir() if x.suffix.lower() in SCRIPT_EXT and not x.name.startswith((".", "~$")))
    mode, reason = _guess_mode(vids)
    assign, used = {}, set()
    for v in vids:                       # 1) trùng tên file
        k = _norm(v.stem)
        sc = next((x for x in scripts if _norm(x.stem) == k), None) or \
             next((x for x in scripts if x not in used and k and (k in _norm(x.stem) or _norm(x.stem) in k)
                   and len(_norm(x.stem)) >= 3), None)
        if sc:
            used.add(sc)
            assign[v.name] = {"text": read_script(str(sc)), "source": f"theo tên file · {sc.name}"}
    shared = [x for x in scripts if x not in used]
    left = [v for v in vids if v.name not in assign]
    if left and len(shared) == 1:        # 2) một file kịch bản chung
        full = read_script(str(shared[0]))
        parts = _split_shared(full, left) if len(left) > 1 or len(vids) > 1 else {}
        for n, (txt, title) in parts.items():
            assign[n] = {"text": txt, "source": f"tách từ {shared[0].name} · mục “{title}”"}
        if not parts and len(left) == 1:
            assign[left[0].name] = {"text": full, "source": f"theo file {shared[0].name}"}
    return {"folder": str(d), "mode": mode, "reason": reason, "scripts": [x.name for x in scripts],
            "materials": len(_materials(d)) if load_settings().get("style") in (V2M, MM) else 0,
            "whole_script": read_script(str(scripts[0])) if len(scripts) == 1 else None,
            "videos": [{"name": v.name, "path": str(v), "script": assign.get(v.name, {}).get("text"),
                        "source": assign.get(v.name, {}).get("source")} for v in vids]}


class FolderAddIn(BaseModel):
    path: str
    mode: str                     # separate | one
    scripts: dict[str, str | None] = {}


@router.post("/folder/add")
def folder_add(body: FolderAddIn):
    d = Path(body.path).expanduser()
    if load_settings().get("style") == REVIEW:
        if body.mode == "one":           # cả thư mục = 1 video review
            added = _add_review([d], body.scripts.get("__whole__") or next((v for v in body.scripts.values() if v), None))
        else:                            # mỗi file video = 1 video review riêng (tham_khao/ dùng chung)
            _, refs = _review_files([d])
            added = []
            for f in _videos(d):
                if f.suffix.lower() not in VIDEO_EXT or any(q["path"] == str(f) for q in STATE["queue"]):
                    continue
                STATE["queue"].append({"path": str(f), "name": f.stem, "kind": "review", "clips": [str(f)], "refs": refs,
                                       "status": "wait", "project": None, "script": body.scripts.get(f.name),
                                       "meta": "1 tư liệu" + (f" · {len(refs)} tham khảo" if refs else "")})
                added.append(f.name)
        save_queue()
        return {"added": added}
    if load_settings().get("style") == V2M:      # không có trường hợp nhiều file = 1 nội dung
        mats = _materials(d)
        added = []
        for f in _videos(d):
            if _add_video(f, body.scripts.get(f.name)):
                STATE["queue"][-1]["materials"] = mats
                added.append(f.name)
        save_queue()
        return {"added": added}
    if body.mode == "one":
        vids = _videos(d)
        if not vids or str(d) in [q["path"] for q in STATE["queue"]]:
            return {"added": []}
        dur = 0.0
        for f in vids:
            try:
                dur += P.probe_source(str(f)).duration
            except Exception:
                pass
        script = body.scripts.get("__whole__") or next((v for v in body.scripts.values() if v), None)
        STATE["queue"].append({"path": str(d), "name": d.name, "kind": "multi", "clips": [str(f) for f in vids],
                               "meta": f"{len(vids)} đoạn · {int(dur // 60)}:{int(dur % 60):02d}",
                               "status": "wait", "project": None, "script": script})
        save_queue()
        return {"added": [d.name]}
    added = [f.name for f in _videos(d) if _add_video(f, body.scripts.get(f.name))]
    save_queue()
    return {"added": added}


def read_script(path: str) -> str:
    f = Path(path).expanduser()
    if f.suffix.lower() == ".docx":
        import zipfile
        xml = zipfile.ZipFile(f).read("word/document.xml").decode("utf-8")
        xml = re.sub(r"</w:p>", "\n", xml)
        import html
        return html.unescape(re.sub(r"<[^>]+>", "", xml)).strip()
    t = f.read_text(encoding="utf-8-sig", errors="replace")
    if f.suffix.lower() == ".srt":
        t = "\n".join(l for l in t.splitlines() if l.strip() and not l.strip().isdigit() and "-->" not in l)
    return t.strip()


class ScriptIn(BaseModel):
    text: str | None = None
    path: str | None = None


@router.post("/queue/{idx}/script")
def queue_script(idx: int, body: ScriptIn):
    if not 0 <= idx < len(STATE["queue"]):
        raise HTTPException(404, "Không có video này")
    text = read_script(body.path) if body.path else (body.text or "").strip()
    item = STATE["queue"][idx]
    item["script"] = text or None
    if item.get("project"):
        _write_script(item["project"], text)
        if item.get("status") in ("claude", "failed", "cancelled", "limit") and text:
            item["status"] = "wait"          # đã đổi kịch bản → bấm Bắt đầu dựng tiếp: app tự đọc lại giọng rồi dựng
    save_queue()
    return {"chars": len(text)}


class RereadIn(BaseModel):
    voice: str
    speed: float = 1.1
    formats: list[str] = ["9x16", "16x9"]


@router.post("/queue/{idx}/reread")
def queue_reread(idx: int, body: RereadIn):
    """Voice to Motion → “Đọc lại bằng giọng AI”: bỏ file giọng, lấy link / nội dung bài (hoặc kịch bản) đã gắn làm lời,
    đọc bằng giọng đã chọn rồi dựng như Text to Video (khuôn tin tức nếu là bài báo)."""
    from . import t2v as TV
    from . import voice as V
    if not 0 <= idx < len(STATE["queue"]):
        raise HTTPException(404, "Không có video này")
    item = STATE["queue"][idx]
    if item.get("status") == "running":
        raise HTTPException(400, "Video đang dựng — dừng trước rồi chọn đọc lại")
    if body.voice not in [v["id"] for v in V.voices()]:
        raise HTTPException(400, "chọn giọng đọc")
    text = (item.get("script") or "").strip()
    if not text:
        raise HTTPException(400, "Gắn link bài báo hoặc nội dung / kịch bản vào video này trước (nút + kịch bản)")
    new = _article_item(text, ART.looks_like_article(text))
    if not new:
        sp = TV.spoken(text)
        new = {"name": item["name"], "script": sp}
    words = len((new.get("script") or "").split())
    vname = next(v["name"] for v in V.voices() if v["id"] == body.voice)
    meta = (f"bài báo {new['article'].get('source') or ''} · đọc lại giọng AI" if new.get("article")
            else f"kịch bản {words} từ · đọc lại giọng AI") + f" · giọng {vname}"
    new.update(kind="t2v", path=f"t2v:{int(time.time() * 1000)}:{idx}", status="wait", project=None, voice=body.voice,
               speed=body.speed, formats=[f for f in body.formats if f in ("9x16", "16x9")] or ["9x16", "16x9"], meta=meta,
               replaced_audio=item["path"])
    STATE["queue"][idx] = new
    save_queue()
    return {"queue": STATE["queue"], "name": new["name"]}


def _write_script(pid: str, text: str | None):
    f = P.PROJECTS / pid / "script.txt"
    if text:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    elif f.exists():
        f.unlink()


class ChannelIn(BaseModel):
    channel: str = ""      # "" = Claude tự nhận, "none" = không kênh (nền xanh), còn lại = id kênh


@router.put("/queue/{idx}/channel")
def queue_channel(idx: int, body: ChannelIn):
    from . import channels as CH
    if not 0 <= idx < len(STATE["queue"]):
        raise HTTPException(404, "Không có video này")
    item = STATE["queue"][idx]
    item["channel"] = body.channel if body.channel in CH.NAMES or body.channel == "none" else ""
    if item.get("project"):
        _apply_channel(item)
    save_queue()
    return {"ok": True}


def _apply_channel(item: dict):
    """lựa chọn của người dùng → <dự án>/channel.json (nền khóa lúc gán)."""
    from . import channels as CH
    pdir = P.PROJECTS / item["project"]
    if item.get("channel"):
        CH.assign(pdir, item["channel"], "user")
    else:
        CH.release(pdir)


@router.delete("/queue/{idx}")
def queue_remove(idx: int):
    if 0 <= idx < len(STATE["queue"]) and STATE["queue"][idx]["status"] != "running":
        STATE["queue"].pop(idx)
        save_queue()
    return {"queue": STATE["queue"]}


# ---------------- chạy dựng theo hàng chờ ----------------
def _slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "_", s).strip("_").lower() or "video"


def notify(level: str, text: str):
    STATE["notifications"].append({"t": time.time(), "level": level, "text": text})
    STATE["notifications"] = STATE["notifications"][-50:]


def _flush_stage(job: dict) -> None:
    """ghi thời gian bước đang đo vào timing.log (đổi bước / hết một video / hết hàng chờ) — bước cuối không còn bị
    cộng cả thời gian máy rảnh tới lần dựng sau."""
    st, t0 = job.get("_st"), job.get("_st_t0")
    job["_st"] = None
    if not st or not t0:
        return
    try:
        with open(ROOT / "timing.log", "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M')}\t{job.get('project')}\t{st}\t"
                    f"{time.time() - t0:.0f}s\t{load_settings()['build_model']} {load_settings()['build_effort'] or ''}\n")
    except Exception:
        pass


def _progress(job: dict) -> None:
    """Cập nhật % và thời gian còn lại từ bước hiện tại + log thật của engine."""
    stages = job.get("stages") or STAGES
    done_w = sum(w for k, _, w in stages if k in job["done"])
    cur = next((x for x in stages if x[0] == job["stage"]), None)
    frac = 0.0
    if cur:
        for line in reversed(job["log"][-20:]):
            m = re.search(rf"{job['stage']} frame (\d+)(?:/(\d+))?", line)   # chỉ log của bước hiện tại
            if m:
                tot = int(m.group(2)) if m.group(2) else job.get("frames", 0)
                frac = min(int(m.group(1)) / tot, 1) if tot else 0
                break
            m = re.search(r"ASR ([\d.]+)s / ([\d.]+)s", line)
            if m:
                frac = float(m.group(1)) / float(m.group(2))
                break
            if job["stage"] == "voice":                    # giọng đọc: "Đọc câu i/n" chiếm ~85% bước, phần còn lại là kiểm tra / chia mốc chữ
                m = re.search(r"Đọc câu (\d+)/(\d+)", line)
                if m:
                    frac = 0.85 * int(m.group(1)) / max(int(m.group(2)), 1)
                    job["detail"] = f"Đọc câu {m.group(1)}/{m.group(2)}"
                    break
                if "Kiểm tra giọng" in line or "chia mốc" in line:
                    frac = 0.9
                    job["detail"] = line.strip()[-70:]
                    break
    now = time.time()
    if job.get("_st") != job["stage"]:      # đổi bước → ghi thời gian bước trước vào timing.log
        _flush_stage(job)
        job["_st"], job["_st_t0"] = job["stage"], now
    job["stage_s"] = round(now - job["_st_t0"])
    pct = done_w + (cur[2] * frac if cur else 0)
    job["percent"] = round(pct, 1)
    if "_m0" not in job:                         # đồng hồ đơn điệu: máy chỉnh giờ / đồng bộ giờ không làm ETA âm
        job["_m0"] = time.monotonic() - max(0.0, time.time() - job.get("t0", time.time()))
    el = time.monotonic() - job["_m0"]
    eta = round(el / pct * (100 - pct)) if pct > 3 else None
    job["eta_s"] = eta if eta is not None and eta > 0 else None


def _run_multi(item: dict, pid: str, job: dict, settings: dict, log) -> Path:
    """TH2: phân tích các đoạn → Claude viết edl.json → app kiểm tra (lỗi gửi lại Claude) → ghép bản thô."""
    from . import agent as A, clips as CL
    pdir = P.PROJECTS / pid
    asm = pdir / "work" / "assembled.mov"
    CL.analyze(pid, item["clips"], log); job["done"].append("analyze")
    job["stage"] = "edl"
    _write_script(pid, item.get("script"))
    sess = A.get(pid, settings["style"])
    edl = CL.load_edl(pid)
    if edl is None:
        if not sess.messages:
            sess._add("claude", f"Đã nhận {len(item['clips'])} đoạn của {item['name']}. Mình chọn take và ghép theo kịch bản.", kind="text")
        sess.send(f"Dự án `{pid}` gồm {len(item['clips'])} đoạn quay của MỘT video (style `{settings['style']}`). "
                  "Đọc skill, clips/index.json, ảnh clips/*_sheet.jpg, clips/<đoạn>.json"
                  + (", và script.txt (kịch bản gốc — là chuẩn thứ tự + chính tả)" if item.get("script") else "")
                  + ". Viết edl.json (bước GHÉP NHIỀU ĐOẠN trong hướng dẫn hệ thống), đặt \"ready\": true khi xong. Không dừng chờ duyệt.\n"
                  "ĐỊNH DẠNG edl.json (đầy đủ, không cần tìm thêm):\n" + SD.text("edl.md"), show=False)
    tries = 0
    while True:
        item["status"] = "claude"
        while (edl := CL.load_edl(pid)) is None:
            _pause_wait(job)
            if job["cancel"]:
                sess.stop(); raise RuntimeError("cancelled")
            job["activity"] = sess.activity
            time.sleep(2)
        item["status"] = "running"
        errs = CL.validate(pid, edl)
        if not errs:
            break
        tries += 1
        if tries > 3:
            raise RuntimeError("edl.json vẫn lỗi sau 3 lần sửa: " + "; ".join(errs[:3]))
        (pdir / "edl.json").write_text(json.dumps({**edl, "ready": False}, ensure_ascii=False, indent=1))
        sess.send("edl.json có lỗi, sửa rồi đặt lại ready=true:\n- " + "\n- ".join(errs), show=False)
    # ghép lại → bỏ kết quả cũ phụ thuộc bản thô
    if not asm.exists() or asm.stat().st_mtime < (pdir / "edl.json").stat().st_mtime:
        shutil.rmtree(pdir / "proxy", ignore_errors=True)
        for f in ("work/alpha.mp4", "work/anchors.json", "work/transcript.json", "project.json", "plan_ready.json"):
            (pdir / f).unlink(missing_ok=True)
        CL.assemble(pid, edl, log)
    job["done"].append("edl")
    return asm


def _final_path(item: dict, out_dir: Path, multi: bool) -> Path:
    """gốc tên file thành phẩm (chưa có đuôi khung): <YYYY-MM-DD>_<HHMM>_<tên video>. Người gọi thêm _9x16 / _16x9.
    Xuất lại cùng video vào cùng thư mục → ghi đè bản cũ; trùng tên → thêm (2), (3)…"""
    old = Path(item["output"]) if item.get("output") else None
    if old and old.parent == out_dir:
        return old.with_name(re.sub(r"_(9x16|16x9)$", "", old.stem) + ".mp4")
    stem = Path(item["path"]).name if multi else Path(item["path"]).stem
    name = item.get("name") or stem
    name = re.sub(r"\.(mp4|mov|m4v|mkv|avi|mts|txt|docx?|wav|mp3|m4a)$", "", str(name), flags=re.I)
    name = re.sub(r'[<>:"/\\|?*\s]+', " ", name).strip().rstrip(".")[:60].strip() or "video"
    base = f"{time.strftime('%Y-%m-%d_%H%M')}_{name}"
    f, n = out_dir / f"{base}.mp4", 2
    while any((out_dir / f"{f.stem}_{fmt}.mp4").exists() for fmt in ("9x16", "16x9")):
        f, n = out_dir / f"{base} ({n}).mp4", n + 1
    return f


def _wait_limit(sess, job, item):
    """Claude hết giới hạn → chờ tới giờ làm mới (không tính là lỗi), xong thì làm tiếp từ chỗ dở."""
    prev = item["status"]
    item["status"] = "limit"; save_queue()
    while time.time() < sess.limited_until + 30:
        if job["cancel"]:
            sess.stop(); raise RuntimeError("cancelled")
        job["activity"] = "Hết giới hạn Claude — tự làm tiếp lúc " + time.strftime("%H:%M", time.localtime(sess.limited_until + 30))
        time.sleep(5)
    sess.limited_until = 0
    sess.restarts = 0
    item["status"] = prev; save_queue()


def _nudge(sess, job, item, msg: str, err: str):
    """Claude dừng giữa chừng → giao lại việc (tối đa 3 lần); dừng vì hết giới hạn thì chờ làm mới, không tính lần."""
    if sess.limited():
        _wait_limit(sess, job, item)
    elif sess.restarts >= 3:
        raise RuntimeError(err)
    else:
        sess.restarts += 1
    sess.send(msg, show=False)


def _plan_mark(pdir: Path) -> float:
    """mốc sửa file mới nhất trong thư mục dự án (Claude có làm được gì giữa hai lần nhắc không)."""
    m = 0.0
    try:
        for f in pdir.iterdir():
            if f.is_file() and f.name not in ("chat.json", "queue.json") and not f.name.startswith("plan_ready"):
                m = max(m, f.stat().st_mtime)
    except OSError:
        pass
    return m


BG_WAIT_MAX = 45 * 60      # lệnh nền của Claude (check --deep, stills…) chạy quá lâu → coi như Claude dừng


def _on_idle(sess, job, item, st: dict):
    """Claude đã kết thúc lượt mà chưa có plan_ready.json (gọi sau khi chờ 5 s vẫn rảnh). st giữ trạng thái giữa các lần gọi.
    - còn lệnh chạy nền (check sâu, ảnh tĩnh… trên máy chậm có thể > 10 phút) → CHỜ; lệnh xong thì báo Claude làm tiếp;
      KHÔNG tính là "dừng" (trước đây bị nhắc liên tục 10 s/lần → đủ 3 lần → lỗi oan "Claude dừng nhiều lần");
    - vừa sửa được file (có tiến triển) → nhắc làm tiếp, đếm lại từ 0;
    - không làm được gì → nhắc, tối đa 3 lần liền rồi mới báo lỗi."""
    if sess.working_child():
        st["bg"] = st.get("bg") or time.time()
        if time.time() - st["bg"] < BG_WAIT_MAX:
            job["activity"] = "Claude chờ lệnh chạy nền (kiểm tra / ảnh tĩnh) xong"
            sess.last_evt = time.time()                 # chờ lệnh nền là bình thường — watchdog không coi là treo
            return
    if st.get("bg") and time.time() - st["bg"] < BG_WAIT_MAX:
        st["bg"] = None
        sess.send("Lệnh chạy nền đã xong. Đọc kết quả của nó rồi làm tiếp theo quy trình cho tới khi ghi plan_ready.json.",
                  show=False)
        return
    st["bg"] = None
    m = _plan_mark(sess.dir)
    if m > st.setdefault("mark", 0.0):                  # Claude có tiến triển → không tính là dừng
        st["mark"] = m
        sess.restarts = 0
    _nudge(sess, job, item, "Tiếp tục việc đang dở theo quy trình cho tới khi ghi plan_ready.json. Lệnh lâu thì chạy "
           "nền rồi KẾT THÚC lượt — app tự báo khi lệnh xong; đừng trả lời chỉ để báo “vẫn đang chạy”.",
           "Claude dừng nhiều lần chưa xong kế hoạch — xem khung chat")


def _tool_count(sess) -> int:
    try:
        return sum(1 for m in sess.messages if m.get("kind") == "tool")
    except Exception:
        return 0


TOOL_SOFT, TOOL_HARD = 60, 90        # lượt gọi công cụ cho MỘT bước Kế hoạch: mỗi lượt tính lại cả cuộc trò chuyện = tốn giới hạn Claude


TOOL_MM = (110, 150)                 # Motion Maps: tra OSM từng địa danh, ảnh vệ tinh, ảnh thật từng điểm — cần nhiều lượt hơn


def _budget(sess, st: dict, job: dict, item: dict | None = None):
    """ngân sách lượt gọi công cụ: > 60 → nhắc CHỐT; > 90 → ra lệnh dừng sửa, ghi plan_ready.json ngay. Mỗi mức nhắc đúng một lần."""
    n = _tool_count(sess) - st.get("tool0", 0)
    soft, hard = TOOL_MM if (item or {}).get("variant") == MM or (item or {}).get("style") == MM else (TOOL_SOFT, TOOL_HARD)
    if n >= hard and not st.get("hard"):
        st["hard"] = True
        job["log"].append(f"Claude đã dùng {n} lượt công cụ — ra lệnh chốt ngay")
        sess.send(f"ĐÃ DÙNG {n} LƯỢT CÔNG CỤ — QUÁ NHIỀU (tốn giới hạn của người dùng). DỪNG sửa mọi thứ phụ NGAY: cảnh nào còn [error] thì ĐƠN GIẢN HOÁ "
                  "(bỏ khối lỗi, dùng ảnh nền + chữ), chạy verify đúng MỘT lần nữa rồi ghi plan_ready.json bằng bản hiện tại — kể cả còn cảnh báo.", show=False)
    elif n >= soft and not st.get("soft"):
        st["soft"] = True
        job["log"].append(f"Claude đã dùng {n} lượt công cụ — nhắc chốt")
        sess.send(f"Đã dùng {n} lượt công cụ (mục tiêu ≤ 40). CHỐT: sửa nốt các [error] còn lại trong MỘT lần, chạy verify một lần, rồi ghi plan_ready.json. "
                  "Không thêm cảnh / hiệu ứng mới. Ảnh tĩnh: chụp MỘT lượt cả video và Read để soát (không bỏ bước này).", show=False)


def _wait_plan(sess, item, job):
    """chờ Claude ghi plan_ready.json (Claude dừng giữa chừng → _on_idle)."""
    item["status"] = "claude"
    st = {"mark": _plan_mark(sess.dir), "tool0": _tool_count(sess)}
    while not sess.plan_ready():
        _pause_wait(job)
        if job["cancel"]:
            sess.stop(); raise RuntimeError("cancelled")
        job["activity"] = sess.activity
        _budget(sess, st, job, item)
        if not sess.busy and not sess.plan_ready():
            time.sleep(5)
            if not sess.busy and not sess.plan_ready():
                _on_idle(sess, job, item, st)
        sess.watchdog()
        time.sleep(2)
    item["status"] = "running"


def _run_review(item: dict, pid: str, job: dict, settings: dict, log):
    """Review Editor: kiểm kê + phân tích → Claude chọn take/cảnh, viết review/edit.json → dựng dọc/ngang → kiểm file xuất → xuất."""
    from . import agent as A
    from .review import inventory as RI, render as RR
    L.can_start(REVIEW, pid)                    # skill bán: hết lượt thử → báo ngay, không tốn công phân tích/Claude
    _log = log

    def log(m):                 # mọi bước (phân tích, chép lời, dựng) đều báo tiến độ qua đây → bấm Dừng là dừng ngay
        if job["cancel"]:
            raise RuntimeError("cancelled")
        _log(m)
    job["stage"] = "analyze"
    pdir = P.PROJECTS / pid
    pdir.mkdir(parents=True, exist_ok=True)
    rv = {**DEFAULTS["review"], **(settings.get("review") or {})}
    (pdir / "review").mkdir(exist_ok=True)
    (pdir / "review" / "options.json").write_text(json.dumps(rv, ensure_ascii=False, indent=1), encoding="utf-8")
    sess = A.get(pid, REVIEW)
    clips = item.get("clips") or [item["path"]]
    n = len(clips)
    done = [0]

    def alog(m):
        m = str(m)
        if m.startswith("Phân tích F"):
            done[0] += 1
        log(f"analyze frame {min(done[0], n)}/{n} · {m}" if m.startswith("Phân tích") else m)
    RI.inventory(pdir, clips, alog, item.get("refs") or [], cancel=lambda: job["cancel"])
    job["done"].append("analyze"); job["stage"] = "select"
    _write_script(pid, item.get("script"))
    if not sess.plan_ready():
        if not sess.messages:
            sess._add("claude", f"Đã nhận {n} tư liệu của {item['name']}. Mình xem tư liệu, chọn take và dựng mạch review.", kind="text")
        sess.send(f"Dựng video review `{item['name']}` (dự án `{pid}`, thư mục {pdir}) theo skill review-editor. Tư liệu đã kiểm kê + phân tích "
                  f"({pdir}/review/inventory.json, ảnh tổng hợp review/sheets/). Tuỳ chọn của người dùng: {pdir}/review/options.json "
                  + (f"(lĩnh vực {rv['category']}, phong cách {rv['style']}, mức {rv['intensity']}, tỷ lệ {'+'.join(rv['formats'])}, "
                     f"thời lượng {rv['duration'] or 'tự chọn'}, phụ đề {'bật' if rv['subtitles'] else 'tắt'}). ")
                  + (f"Video tham khảo phong cách: {len(item.get('refs') or [])} file (CHỈ học cách dựng). " if item.get("refs") else "")
                  + (f"Có kịch bản người dùng: {pdir}/script.txt — bám mạch, thứ tự và chính tả theo kịch bản. " if item.get("script")
                     else "KHÔNG có kịch bản — tự dựng mạch review từ lời nói và tư liệu (chọn take tốt nhất, sắp thứ tự hợp lý). ")
                  + "Làm theo workflow rồi ghi plan_ready.json.", show=False)
        _wait_plan(sess, item, job)
    job["done"].append("select"); job["stage"] = "build"
    fmts = (sess.plan_ready() or {}).get("formats") or rv.get("formats") or ["9x16", "16x9"]

    def rlog(m):
        m = str(m)
        if m.startswith("build frame"):
            job["stage"] = "build"
        elif m.startswith("finish frame"):
            if "build" not in job["done"]:
                job["done"].append("build")
            job["stage"] = "finish"
        log(m)
    try:
        res = RR.render(pdir, fmts, rlog)
    except SystemExit as e:              # bản dựng còn lỗi → giao Claude sửa (tối đa 3 lần), không dựng lại liên tục
        (pdir / "plan_ready.json").replace(pdir / "plan_ready.rejected.json")
        item["pf_tries"] = item.get("pf_tries", 0) + 1
        if item["pf_tries"] <= 3:
            sess.send(f"App chưa dựng được, sửa review/edit.json rồi chạy check và ghi lại plan_ready.json:\n{e}", show=False)
        raise _self_fix(item, "Kiểm tra bản dựng có lỗi", str(e))
    for x in ("build", "finish"):
        if x not in job["done"]:
            job["done"].append(x)
    job["stage"] = "check"
    bad = [q for q in res if not q["ok"]]
    if bad:
        (pdir / "plan_ready.json").replace(pdir / "plan_ready.rejected.json")
        item["pf_tries"] = item.get("pf_tries", 0) + 1
        msg = "; ".join(f"[{q['format']}] " + " | ".join(q["errors"][:4]) for q in bad)
        if item["pf_tries"] <= 3:
            sess.send(f"File xuất chưa đạt kiểm tra — sửa edit.json, check + stills, ghi lại plan_ready.json:\n{msg}", show=False)
        raise _self_fix(item, "File xuất chưa đạt", msg)
    item["pf_tries"] = 0
    job["done"].append("check"); job["stage"] = "export"
    out_dir = export_dir(settings)
    base = _final_path(item, out_dir, True)
    outs = []
    for q in res:
        f = base.with_name(f"{base.stem}_{q['format']}.mp4")
        shutil.copy2(q["file"], f); outs.append(f)
    job["done"].append("export"); job["percent"] = 100
    item.update(status="done", output=str(outs[0]), outputs=[str(o) for o in outs])
    pr = pdir / "plan_ready.json"
    if pr.exists():
        pr.replace(pdir / "plan_ready.used.json")
    sess.send("Đã xuất xong. Viết review/report.md (đã làm gì, đã kiểm gì kèm kết quả qa_<tỷ lệ>.json, còn thiếu gì, âm thanh chưa nghe kiểm chứng) "
              "và tóm tắt ngắn cho người dùng.", show=False)
    notify("ok", f"Xong {item['name']} → " + ", ".join(o.name for o in outs))
    save_queue()


@router.post("/review/refs")
def review_refs(body: PathsIn):
    """thêm video tham khảo phong cách cho review đang chờ (không dùng để dựng)."""
    item = next((q for q in reversed(STATE["queue"]) if q.get("kind") == "review" and q["status"] in ("wait", "failed")), None)
    if not item:
        raise HTTPException(400, "Thêm tư liệu review trước")
    refs = [str(x) for p in body.paths for x in ([Path(p)] if Path(p).is_file() else sorted(Path(p).rglob("*")))
            if Path(x).suffix.lower() in VIDEO_EXT]
    item["refs"] = sorted(set(item.get("refs", [])) | set(refs))
    item["meta"] = f"{len(item['clips'])} tư liệu · {len(item['refs'])} tham khảo"
    save_queue()
    return {"refs": item["refs"]}


def _run_v2m(item: dict, pid: str, job: dict, settings: dict, log):
    """Voice to Motion: voice (âm thanh / tiếng của video) → chép lời → làm sạch → Claude viết timeline dọc+ngang → xuất cả hai."""
    from . import agent as A
    from .v2m import __main__ as V
    L.can_start(V2M, pid)
    pdir = P.PROJECTS / pid
    sess = A.get(pid, V2M)
    if not (pdir / "transcript.json").exists():
        log("Nhập voice" + (" (chỉ lấy tiếng của video)" if Path(item["path"]).suffix.lower() in VIDEO_EXT else ""))
        job["done"].append("ingest"); job["stage"] = "transcribe"
        V.init(item["path"], pdir, progress=log)   # "ASR x s / y s" → thanh % bước Chép lời chạy
    else:
        job["done"].append("ingest")
    job["done"].append("transcribe"); job["stage"] = "clean"
    art = _v2m_article(item, pdir, log)
    if art is not None and not (pdir / "transcript_asr.json").exists():  # giọng đọc của bài báo → phụ đề theo chữ trong bài
        try:
            ART.retext_audio(pdir, art, log=log)
        except Exception as e:
            log(f"Không đối chiếu được với bài báo: {e}")
    elif item.get("script") and not (pdir / "transcript_raw.json").exists():   # có kịch bản → phụ đề đúng chữ kịch bản (C-Cut, tên riêng…)
        from . import t2v as T2V
        try:
            r = T2V.retext(pdir, T2V.spoken(item["script"]), log=log)
            if r < 0.5 and len(item["script"].split()) >= 120:      # giọng đọc tóm tắt khác văn bản → sửa chữ theo những chỗ khớp
                ART.retext_audio(pdir, ART.from_text(item["script"]), log=log)
        except Exception as e:
            log(f"Không đối chiếu được kịch bản: {e}")
    if not (pdir / "voice_edit.json").exists():
        from .v2m import voiceprep as VP
        r = VP.clean(pdir, log=log)
        log(f"Làm sạch voice: {r['source_s']:.1f}s → {r['clean_s']:.1f}s")
    job["done"].append("clean"); job["stage"] = "plan"
    _write_script(pid, item.get("script"))
    mats = [Path(m) for m in item.get("materials") or [] if Path(m).exists()]
    if mats:   # tư liệu người dùng gửi kèm (b-roll, ảnh trám) → tu_lieu/ + ảnh xem trước cho Claude chọn đúng nội dung
        tl_dir = pdir / "tu_lieu"
        (tl_dir / "_xem").mkdir(parents=True, exist_ok=True)
        for m in mats:
            dst = tl_dir / m.name
            if not dst.exists():
                shutil.copy2(m, dst)
            if m.suffix.lower() in VIDEO_EXT and not (tl_dir / "_xem" / f"{m.stem}.jpg").exists():
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(dst), "-vf", "fps=1/2,scale=320:-1,tile=4x1",
                                "-frames:v", "1", str(tl_dir / "_xem" / f"{m.stem}.jpg")], capture_output=True)
    if not sess.plan_ready():
        if not sess.messages:
            sess._add("claude", f"Đã nhận {item['name']}. Mình dựng Motion Graphic từ voice, xuất cả dọc lẫn ngang.", kind="text")
        sess.send(f"Dựng Motion Graphic cho `{item['name']}` (dự án `{pid}`, thư mục {pdir}) theo skill voice-to-motion. "
                  "Voice đã chép lời và làm sạch. "
                  + (("Đây là giọng đọc của MỘT BÀI BÁO (article.json): phụ đề đã lấy chữ theo bài. " + NEWS_PLAN)
                     if (pdir / "article.json").exists() else "")
                  + (f"Link bài báo không mở được ({item['article_error']}) — dựng như voice thường. " if item.get("article_error") else "")
                  + (f"Người dùng gửi kèm {len(mats)} tư liệu (b-roll, ảnh trám) ở {pdir}/tu_lieu/ — xem trước ở tu_lieu/_xem/*.jpg "
                     "(video: 4 khung cách 2s), ưu tiên dùng khi ĐÚNG nội dung đang nói. " if mats else "")
                  + "Làm theo quy trình rồi ghi plan_ready.json.", show=False)
        _wait_plan(sess, item, job)
    _v2m_render(item, pid, job, settings, log, sess)


NEWS_PLAN = ("DỰNG THEO KHUÔN TIN TỨC (skill text-to-video, mục Video tin tức — thagent/v2m/news.py): s.news_open() thumbnail mở đầu "
             "(ảnh chính + tiêu đề lớn + ngày) trong câu hook; K.news_bar() = 1 dòng nhỏ “Nguồn: <báo>” góc trên trái (không khung / logo / màu báo); thân bài "
             "theo từng ý: ảnh trong bài (assets_web/news_*.jpg) / video thật đúng chủ thể, thẻ số liệu, street_map khi bài có địa điểm, "
             "s.news_page(i, t) ảnh chụp trang báo thật phóng vào ĐÚNG đoạn i đang nói (ít nhất 2 lần); kết s.news_end(t, summary=…) tóm 1 câu + nguồn. "
             "Xem nhanh tư liệu: assets_web/_bao/sheet.jpg. ")


def _v2m_article(item: dict, pdir: Path, log) -> dict | None:
    """Voice to Motion kèm link bài báo (gắn ở ô kịch bản) hoặc nội dung bài có link nguồn → article.json + ảnh trang báo."""
    f = pdir / "article.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    text = item.get("script") or ""
    try:
        if item.get("article"):
            a = item["article"]
        elif ART.find_url(text):
            a = ART.fetch(ART.find_url(text))
        elif ART.looks_like_article(text):
            a = ART.from_text(text)
        else:
            return None
        return ART.prepare(pdir, a=a, log=log)
    except ART.ArticleError as e:
        item["article_error"] = str(e)[:200]
        log(f"Không mở được bài báo: {e}")
        return None


def _run_t2v(item: dict, pid: str, job: dict, settings: dict, log):
    """Text to Video: (yêu cầu → Claude viết kịch bản) → app đọc thành giọng (tốc độ 1.1, mốc từng từ) → Claude dựng bằng kit
    Voice to Motion (video minh hoạ thật + motion graphic) → xuất dọc + ngang."""
    from . import agent as A, t2v as TV
    gt = item.get("variant") == "gia-tri"
    if item.get("variant") == "minh-hoa":            # việc của Cartoon bản cũ (3D, đã gỡ) — Cartoon mới cần chọn mẫu trong thư viện
        raise RuntimeError("Việc này tạo bằng Cartoon bản cũ — thêm lại kịch bản bằng Cartoon mới và chọn một mẫu trong thư viện")
    mm = item.get("variant") == MM                   # style Motion Maps: bản đồ vệ tinh + motion graphic (Remotion, tools/motion_maps)
    ev = item.get("variant") == EV                   # style Hoạt Hình (skill explainer-video): Claude vẽ cảnh bằng code, app xuất (Node + Chrome)
    L.can_start(MM if mm else EV if ev else T2V, pid)
    if mm:
        _mm_ensure(log)
    if ev:                                           # bộ dựng = Node + Chrome của HyperFrames: chưa cài xong thì cài ngay — trước khi tốn giọng / lượt Claude
        from . import explainer as EX
        if not EX.has_engine():
            from .hyper import autoinstall
            autoinstall.run(log=lambda m: log(str(m)))
            if not EX.has_engine():
                raise RuntimeError(EX.HINT)
    pdir = P.PROJECTS / pid
    pdir.mkdir(parents=True, exist_ok=True)
    sess = A.get(pid, "gia-tri" if gt else MM if mm else EV if ev else T2V)       # KHÔNG mở Claude ở đây: bước kịch bản + giọng đọc không dùng Claude, chỉ mở khi vào bước Kế hoạch (send tự mở)
    job["stage"] = "script"
    script = pdir / "script.txt"
    if item.get("script"):
        script.write_text(item["script"], encoding="utf-8")
    if item.get("script_raw"):                        # kịch bản gốc kèm ghi chú dựng cảnh (CN.AI…): KHÔNG đọc, chỉ là gợi ý hình cho Claude
        (pdir / "kich_ban_goc.txt").write_text(item["script_raw"], encoding="utf-8")
    if item.get("article") and not script.exists():   # link bài báo → tư liệu bài + Claude tóm thành lời bản tin
        if not (pdir / "article.json").exists():
            ART.prepare(pdir, a=item["article"], log=log)
        flag = pdir / "script_ready.json"
        a = json.loads((pdir / "article.json").read_text(encoding="utf-8"))
        n = len(ART.body_text(a).split())
        lo, hi = (40, 60) if n < 450 else (55, 75) if n < 900 else (70, 90)
        if not sess.messages:
            sess._add("claude", f"Đã đọc bài “{a.get('title', '')[:80]}” ({a.get('source', '')}). Mình tóm thành lời bản tin "
                                f"{lo}–{hi} giây rồi dựng theo khuôn tin tức.", kind="text")
        sess.send(f"Video TIN TỨC từ bài báo — đọc {pdir}/article.json (tiêu đề, sapo, ngày, nguồn, các đoạn) và xem ảnh "
                  f"{pdir}/assets_web/_bao/sheet.jpg. Viết LỜI ĐỌC kiểu bản tin {lo}–{hi} giây (≈ {int(lo * TV.WPS)}–{int(hi * TV.WPS)} từ): "
                  "câu đầu là HOOK (điều bất ngờ / con số / hệ quả lớn nhất của bài); sau đó các ý chính theo thứ tự bài; giữ ĐÚNG số liệu, "
                  "tên riêng, chức danh, mốc thời gian như trong bài; KHÔNG chép nguyên văn cả đoạn, KHÔNG thêm thông tin ngoài bài, "
                  f"không bình luận chủ quan. Ghi nguồn bằng lời một lần ở câu 1 hoặc 2 (“Theo {a.get('source') or 'báo'}, …”); câu cuối "
                  "tóm 1 câu kết của bài. Không đọc link, không đọc ngày dạng số dài. Số viết bằng chữ số như bài (app tự đọc). "
                  + (f"Người dùng dặn thêm: “{item['note']}”. " if item.get("note") else "")
                  + f"Ghi {script} CHỈ lời đọc (mỗi ý một đoạn, không tiêu đề / ghi chú / emoji), rồi ghi {flag} = {{\"ready\": true}}. "
                  "CHƯA dựng video — app đọc kịch bản thành giọng rồi giao tiếp.", show=False)
        item["status"] = "claude"
        while not (flag.exists() and script.exists()):
            _pause_wait(job)
            if job["cancel"]:
                sess.stop(); raise RuntimeError("cancelled")
            job["activity"] = sess.activity
            if not sess.busy:
                time.sleep(5)
                if not sess.busy and not flag.exists():
                    _nudge(sess, job, item, f"Viết tiếp lời bản tin vào {script} rồi ghi {flag}.",
                           "Claude chưa viết xong lời bản tin — xem khung chat")
            time.sleep(2)
        item["status"] = "running"
    if not script.exists():                 # chỉ có yêu cầu → Claude viết kịch bản đúng độ dài
        secs = int(item.get("seconds") or 60)
        flag = pdir / "script_ready.json"
        if not sess.messages:
            sess._add("claude", f"Đã nhận yêu cầu “{item['name']}”. Mình viết kịch bản khoảng {secs} giây trước rồi dựng video.", kind="text")
        sess.send(f"Viết KỊCH BẢN lời đọc cho video theo yêu cầu: “{item['request']}”. Độ dài khoảng {secs} giây "
                  f"(≈ {int(secs * TV.WPS)} từ ở tốc độ đọc 1.1). Câu đầu là hook (nỗi đau / mong muốn / con số gây tò mò), "
                  "câu cuối là lời kêu gọi hành động. Số liệu, sự kiện có thật → tra web, không bịa; không chắc thì nói chung, không nêu số. "
                  f"Ghi {script} CHỈ lời đọc (không tiêu đề, không ghi chú, không emoji, mỗi ý một đoạn), rồi ghi {flag} = {{\"ready\": true}}. "
                  "CHƯA dựng video — app sẽ đọc kịch bản thành giọng rồi giao tiếp.", show=False)
        item["status"] = "claude"
        while not (flag.exists() and script.exists()):
            _pause_wait(job)
            if job["cancel"]:
                sess.stop(); raise RuntimeError("cancelled")
            job["activity"] = sess.activity
            if not sess.busy:
                time.sleep(5)
                if not sess.busy and not flag.exists():
                    _nudge(sess, job, item, f"Viết tiếp kịch bản vào {script} rồi ghi {flag}.",
                           "Claude chưa viết xong kịch bản — xem khung chat")
            time.sleep(2)
        item["status"] = "running"
    job["done"].append("script"); job["stage"] = "voice"
    try:                  # kịch bản đã đổi sau khi giọng được đọc → bỏ giọng cũ, app TỰ đọc lại (không để Claude chờ)
        sj = pdir / "script.json"
        if sj.exists() and script.exists():
            old = [x["text"] for x in json.loads(sj.read_text(encoding="utf-8")).get("sentences", [])]
            new = [x["text"] for x in TV.sentences(TV.spoken(TV.read_text(str(script))), gt)]
            if old != new:
                log("Kịch bản đã đổi — đọc lại giọng từ đầu")
                for n in ("script.json", "transcript.json", "voice.wav", "plan_ready.json", "script_ready.json"):
                    (pdir / n).unlink(missing_ok=True)
    except Exception as e:
        log(f"Không so được kịch bản với giọng cũ: {e}")
    if not (pdir / "transcript.json").exists() or not (pdir / "script.json").exists():
        if gt:        # Giá Trị: đọc chậm, nghỉ ~0,75s sau câu / ~1,25s giữa đoạn, đuôi lặng 2s cho nhạc nhỏ dần
            TV.prepare(pdir, str(script), item.get("voice") or "nam_huong_dan", float(item.get("speed") or 0.93), progress=log,
                       gap_sent=0.55, gap_para=1.0, by_blank=True, tail_s=2.0)
        else:
            TV.prepare(pdir, str(script), item.get("voice") or "nam_huong_dan", float(item.get("speed") or TV.SPEED), progress=log, tail_s=1.5)   # đuôi lặng 1,5 s: câu kết có thời gian đọc (hết lỗi QA "câu kết chỉ còn … s")
    meta = json.loads((pdir / "script.json").read_text(encoding="utf-8"))
    job["done"].append("voice"); job["stage"] = "plan"
    if gt and not (pdir / "assets_web" / "m_giatri.mp3").exists():
        from . import music_gen as MG
        try:
            mid = item.get("music_id")
            if not mid:               # mặc định: NHẠC THƯ VIỆN (danh mục assets/music_catalog.json) — có nhạc mẫu thì chọn bài gần nhất về giọng / nhịp / cảm xúc
                info = MG.analyze(item["music_ref"]) if item.get("music_ref") else None
                mid = MG.pick_from_catalog(item.get("tone"), item.get("music_seed"), info)
            if mid:
                log(f"Đang tải nhạc thư viện {mid}…")
                try:
                    MG.fit_library(pdir, mid, float(meta["duration_s"]), log=log)
                except Exception as e:                       # tải lỗi → tự sáng tác làm phương án dự phòng
                    log(f"Không tải được nhạc thư viện ({type(e).__name__}) — tự sáng tác nhạc piano")
                    MG.make(pdir, float(meta["duration_s"]), item.get("music_ref"), item.get("tone"), item.get("music_seed"), log=log)
            else:
                log("Đang sáng tác nhạc nền piano…")
                MG.make(pdir, float(meta["duration_s"]), item.get("music_ref"), item.get("tone"), item.get("music_seed"), log=log)
        except Exception as e:         # nhạc lỗi không chặn video: dựng không nhạc, báo rõ
            log(f"Không sáng tác được nhạc nền ({type(e).__name__}: {str(e)[:120]}) — dựng không nhạc")
            notify("warn", f"{item['name']}: không tạo được nhạc nền — {str(e)[:120]}")
    if mm:
        _mm_plan(item, pid, pdir, sess, job, f"Giọng đọc đã xong: voice.wav {meta['duration_s']:.1f}s, {len(meta['sentences'])} câu "
                 "(script.txt = lời, script.json, transcript.json có mốc từng chữ). ")
        return _mm_render(item, pid, job, settings, log, sess)
    if ev:
        return _ev_run(item, pid, pdir, sess, job, settings, log, meta)
    if gt and not sess.plan_ready():
        sess.send(f"Dựng video GIÁ TRỊ cho `{item['name']}` (dự án `{pid}`, thư mục {pdir}) theo skill gia-tri. "
                  f"Giọng đọc + nhạc đã xong: voice.wav {meta['duration_s']:.1f}s, {len(meta['sentences'])} câu (script.json). "
                  + _pending_notes(pdir) + "Chỉ việc chọn hình cho từng câu rồi chạy lệnh giatri — làm theo quy trình rồi ghi plan_ready.json.", show=False)
        _wait_plan(sess, item, job)
    elif not sess.plan_ready():
        weak = [m["i"] + 1 for m in meta["sentences"] if m.get("match", 1) < 0.6 and len(m["text"].split()) >= 3]
        sess.send(f"Dựng video Text to Video cho `{item['name']}` (dự án `{pid}`, thư mục {pdir}) theo skill text-to-video. "
                  f"Giọng đọc đã xong: voice.wav {meta['duration_s']:.1f}s, {len(meta['sentences'])} câu (script.json, transcript.json). "
                  + (NEWS_PLAN if (pdir / "article.json").exists() else "")
                  + (f"Câu {weak} khớp kém — nghe lại trước khi dựng. " if weak else "")
                  + (f"VIDEO DÀI ({meta['duration_s']:.0f}s): TỐI ĐA ~25 CẢNH, mỗi cảnh ≥ 6s (gộp các câu liền ý vào một cảnh; một cảnh có thể dùng nhiều hình nền "
                     "đổi theo lời). Ít cảnh = ít lượt chỉnh sửa = đỡ tốn giới hạn Claude của người dùng. " if meta["duration_s"] > 150 else "")
                  + f"Khổ cần xuất: {', '.join(item.get('formats') or ['9x16', '16x9'])} (plan_ready.json → \"formats\"). "
                  + _pending_notes(pdir) + "Làm theo quy trình rồi ghi plan_ready.json.", show=False)
        _wait_plan(sess, item, job)
    _v2m_render(item, pid, job, settings, log, sess)


def _ev_run(item: dict, pid: str, pdir: Path, sess, job: dict, settings: dict, log, meta: dict):
    """Cartoon: người dùng đã chọn MỘT mẫu trong thư viện (item ev_style) + khung hình (formats). Claude `init` (chép demo của mẫu)
    rồi thay nội dung theo lời, chạy check (có so độ giống mẫu) tới khi sạch, ghi plan_ready.json → app xuất từng khung hình."""
    from . import explainer as EX
    from .license import require
    sid = item.get("ev_style")
    info = EX.style_info(sid or "")
    if not info:
        raise RuntimeError("việc Cartoon chưa chọn mẫu trong thư viện — tạo lại việc và chọn một mẫu")
    fm = [f for f in item.get("formats") or ["9x16"] if f in EX.ASPECT] or ["9x16"]
    EX.prepare(pdir, style=sid, formats=fm)
    asp = " + ".join(EX.ASPECT[f] for f in fm)
    if not sess.plan_ready():
        if not sess.messages:
            sess._add("claude", f"Đã nhận {item['name']}. Mình dựng Cartoon theo đúng mẫu “{info['title']}”, khung {asp}.", kind="text")
        sess.send(f"Dựng video CARTOON cho `{item['name']}` (dự án `{pid}`, thư mục {pdir}) theo skill explainer-video. "
                  f"MẪU NGƯỜI DÙNG ĐÃ CHỌN: `{sid}` — “{info['title']}” ({info['title_en']}): {info['tagline']} "
                  f"KHUNG HÌNH: {asp}. Video phải mang ĐÚNG phong cách của mẫu này (bắt đầu bằng `init`, giữ hệ hình của demo). "
                  f"Giọng đọc đã xong: voice.wav {meta['duration_s']:.1f}s, {len(meta['sentences'])} câu "
                  "(script.json, transcript.json; app đã ghi ev/ccut.json = lời + mốc từng chữ cho cảnh). "
                  + ("Có kịch bản / ghi chú dựng gốc ở kich_ban_goc.txt (gợi ý hình). " if (pdir / "kich_ban_goc.txt").exists() else "")
                  + ("Có bài báo nguồn ở article.json (số liệu, tên riêng lấy đúng theo bài). " if (pdir / "article.json").exists() else "")
                  + _pending_notes(pdir) + "init → viết lại nội dung ev/index.html theo lời, chạy check, Read ảnh tĩnh (so với ảnh demo), sửa tới khi sạch rồi ghi plan_ready.json. KHÔNG render.",
                  show=False)
        _wait_plan(sess, item, job)
    job["done"].append("plan"); job["stage"] = "render"
    require(EV, pdir, log)                           # skill bán theo trang admin: đã mua / miễn phí / còn lượt thử
    try:
        total = [0]

        def prog(u):
            n = int(u * 1000)
            if n - total[0] >= 10 or u >= 1:
                total[0] = n; log(f"render frame {n}/1000")
        videos = EX.render(pdir, log=lambda m: log(str(m)), progress=prog, cancel=lambda: job["cancel"])
    except (ValueError, RuntimeError) as e:
        if "cancelled" in str(e):
            raise
        f = pdir / "plan_ready.json"
        if f.exists():
            f.replace(pdir / "plan_ready.rejected.json")
        item["pf_tries"] = item.get("pf_tries", 0) + 1
        if item["pf_tries"] <= 3:
            sess.send(f"App chưa xuất được video Cartoon — sửa ev/index.html (chạy lại check) rồi ghi lại plan_ready.json:\n{str(e)[-1500:]}", show=False)
        raise _self_fix(item, "Xuất Cartoon có lỗi", str(e)[-600:])
    item["pf_tries"] = 0
    base = _final_path(item, export_dir(settings), False)
    outs = []
    for v in videos:                                   # explainer_9x16.mp4 / explainer_16x9.mp4 → <tên>_9x16.mp4 …
        f = base.with_name(f"{base.stem}_{v.stem.split('_')[-1]}.mp4")
        shutil.copy2(v, f); outs.append(str(f))
    job["done"].append("render"); job["percent"] = 100
    item.update(status="done", output=outs[0], outputs=outs)
    f = Path(outs[0])
    pr_f = pdir / "plan_ready.json"
    if pr_f.exists():
        pr_f.replace(pdir / "plan_ready.used.json")
    notify("ok", f"Xong {item['name']} → {f.name}")
    save_queue()


def _mm_ensure(log):
    """bộ dựng Motion Maps (Remotion + Chrome + bản đồ nền) chưa cài xong → cài ngay, TRƯỚC khi tốn giọng đọc / lượt Claude."""
    from . import motion_maps as MMK
    MMK.ensure(log=lambda m: log(str(m)), log_file=ROOT / "logs" / "motion_maps_setup.log" if (ROOT / "logs").exists() else None)


def _mm_docs(item: dict, pdir: Path) -> list[str]:
    """tư liệu dự án người dùng gửi (mặt bằng, brochure, ảnh trong thư mục voice) → <pdir>/tu_lieu; trả về tên các file đã có."""
    src = [Path(x) for x in (item.get("docs") or []) + [m for m in item.get("materials") or [] if Path(m).suffix.lower() in DOC_EXT]]
    d = pdir / "tu_lieu"
    for f in src:
        if f.is_file() and not (d / f.name).exists():
            d.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, d / f.name)
    return sorted(x.name for x in d.iterdir() if x.is_file() and x.suffix.lower() in DOC_EXT) if d.exists() else []


def _mm_plan(item: dict, pid: str, pdir: Path, sess, job: dict, voice_note: str):
    """giao Claude dựng dự án Remotion <pdir>/rmap theo skill motion-maps (app xuất sau khi có plan_ready.json)."""
    if sess.plan_ready():
        return
    if not sess.messages:
        sess._add("claude", f"Đã nhận {item['name']}. Mình dựng theo Motion Maps: bản đồ vệ tinh dự án + motion graphic, dọc 9:16.", kind="text")
    docs = _mm_docs(item, pdir)
    sess.send(f"Dựng video MOTION MAPS cho `{item['name']}` (dự án `{pid}`, thư mục {pdir}) theo skill motion-maps. " + voice_note
              + (f"Người dùng gửi kèm {len(docs)} tư liệu dự án ở tu_lieu/ ({', '.join(docs[:6])}{'…' if len(docs) > 6 else ''}): "
                 "xem trước tiên để lấy mặt bằng / đường bao toà / số tầng cho kiểu 3D (references/3d/du-lieu.md §2 bước 0). " if docs else "")
              + ("Có kịch bản / ghi chú dựng gốc ở kich_ban_goc.txt (gợi ý hình). " if (pdir / "kich_ban_goc.txt").exists() else "")
              + ("Có bài báo nguồn ở article.json (số liệu, tên riêng lấy đúng theo bài). " if (pdir / "article.json").exists() else "")
              + _pending_notes(pdir) + "Làm theo quy trình (new_project → dữ liệu → composition → ảnh tĩnh mọi cảnh → SFX) rồi ghi plan_ready.json. "
              "KHÔNG render cả video — app tự xuất.", show=False)
    _wait_plan(sess, item, job)


def _run_mm_voice(item: dict, pid: str, job: dict, settings: dict, log):
    """Motion Maps từ file voice / video (chỉ lấy tiếng): chép lời → Claude dựng bản đồ + MG → app xuất dọc."""
    from . import agent as A
    from .v2m import __main__ as V
    L.can_start(MM, pid)
    _mm_ensure(log)
    pdir = P.PROJECTS / pid
    pdir.mkdir(parents=True, exist_ok=True)
    sess = A.get(pid, MM)
    job["done"].append("ingest"); job["stage"] = "transcribe"
    if not (pdir / "transcript.json").exists():
        log("Nhập voice" + (" (chỉ lấy tiếng của video)" if Path(item["path"]).suffix.lower() in VIDEO_EXT else ""))
        V.init(item["path"], pdir, progress=log)
        if item.get("script"):                      # có kịch bản → phụ đề đúng chữ kịch bản (tên dự án, số liệu)
            from . import t2v as TV
            try:
                TV.retext(pdir, TV.spoken(item["script"]), log=log)
            except Exception as e:
                log(f"Không đối chiếu được kịch bản: {e}")
    job["done"].append("transcribe"); job["stage"] = "plan"
    _write_script(pid, item.get("script"))
    dur = json.loads((pdir / "transcript.json").read_text(encoding="utf-8")).get("duration") or 0
    _mm_plan(item, pid, pdir, sess, job, f"Voice đã chép lời: voice.wav{f' {float(dur):.1f}s' if dur else ''}, transcript.json (mốc từng chữ — "
             "soát tên riêng / số liệu trước khi dùng làm chữ trên hình). ")
    _mm_render(item, pid, job, settings, log, sess)


def _mm_render(item: dict, pid: str, job: dict, settings: dict, log, sess):
    """Motion Maps: <pdir>/rmap (Claude dựng) → render.py (chuỗi JPEG → H.264 + giọng / SFX) → file xuất dọc."""
    from . import motion_maps as MMK
    from .license import require
    pdir = P.PROJECTS / pid
    job["done"].append("plan"); job["stage"] = "render"
    require(MM, pdir, log)                          # skill bán theo trang admin: đã mua / miễn phí / còn lượt thử
    pr = sess.plan_ready() or {}
    try:
        total = [0]

        def prog(u):
            job["frames"] = job.get("frames") or 1
            n = int(u * 1000)
            if n - total[0] >= 10 or u >= 1:
                total[0] = n; log(f"render frame {n}/1000")
        video = MMK.render(pdir, comp=str(pr.get("comp") or "DuAn"), audio=pr.get("audio"), log=lambda m: log(str(m)),
                           progress=prog, cancel=lambda: job["cancel"], fix=pr.get("doan_sua"))
    except (ValueError, RuntimeError) as e:
        if "cancelled" in str(e):
            raise
        f = pdir / "plan_ready.json"
        if f.exists():
            f.replace(pdir / "plan_ready.rejected.json")
        item["pf_tries"] = item.get("pf_tries", 0) + 1
        if item["pf_tries"] <= 3:
            sess.send(f"App chưa xuất được video Motion Maps, sửa composition (chạy lại ảnh tĩnh cảnh lỗi) rồi ghi lại plan_ready.json:\n{str(e)[-1500:]}",
                      show=False)
        raise _self_fix(item, "Xuất Motion Maps có lỗi", str(e)[-600:])
    item["pf_tries"] = 0
    base = _final_path(item, export_dir(settings), False)
    f = base.with_name(f"{base.stem}_9x16.mp4")
    shutil.copy2(video, f)
    job["done"].append("render"); job["percent"] = 100
    item.update(status="done", output=str(f), outputs=[str(f)])
    pr_f = pdir / "plan_ready.json"
    if pr_f.exists():
        pr_f.replace(pdir / "plan_ready.used.json")
    notify("ok", f"Xong {item['name']} → {f.name}")
    save_queue()


from . import article as ART  # noqa: E402


@router.get("/ev/catalog")
def ev_catalog():
    """thư viện mẫu Cartoon: nhóm (YouTube Benchmark, 3D nổi bật, 8 mục) + 132 style (tên / mô tả tiếng Việt)"""
    from . import explainer as EX
    return EX.catalog()


@router.get("/ev/card/{sid}.webp")
def ev_card(sid: str):
    from . import explainer as EX
    f = EX.ENGINE / "ccut" / "cards" / f"{Path(sid).name}.webp"
    if not f.is_file():
        raise HTTPException(404)
    return FileResponse(f, media_type="image/webp", headers={"Cache-Control": "max-age=86400"})


_EVX_RE = None


@router.get("/evx/{path:path}")
def ev_static(path: str):
    """bộ dựng Cartoon cho bản xem trước chạy trực tiếp (styles/<id>/demo/index.html?aspect=9:16) — đường dẫn tuyệt đối
    /core/, /node_modules/, /ccut/, /styles/ trong html / js được đổi sang /api/ccut/evx/… để chạy dưới app."""
    import mimetypes
    import re
    from fastapi.responses import Response
    from . import explainer as EX
    global _EVX_RE
    root = EX.ENGINE.resolve()
    f = (root / path).resolve()
    if root not in f.parents or not f.is_file() or path.split("/")[0] not in ("core", "node_modules", "ccut", "styles"):
        raise HTTPException(404)
    mt = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
    if f.suffix in (".html", ".js", ".mjs"):
        _EVX_RE = _EVX_RE or re.compile(r"""(["'`(])/(core|node_modules|ccut|styles)/""")
        body = _EVX_RE.sub(r"\1/api/ccut/evx/\2/", f.read_text(encoding="utf-8"))
        return Response(body, media_type="text/javascript" if f.suffix != ".html" else "text/html")
    return FileResponse(f, media_type=mt)


class T2VIn(BaseModel):
    text: str | None = None          # kịch bản dán vào (có thể nhiều video)
    path: str | None = None          # file kịch bản
    request: str | None = None       # yêu cầu sơ sài
    mode: str | None = None          # "article" = link bài báo / nội dung bài dán vào (ô kịch bản chỉ có link cũng tự hiểu)
    seconds: int = 60
    voice: str | None = None         # Text to Video thường: mặc định nam_huong_dan · skill Giá Trị: PHẢI chọn giọng (không có mặc định)
    speed: float = 1.1
    formats: list[str] = ["9x16", "16x9"]
    look: str | None = None          # (cũ, bỏ qua)
    style: str | None = None         # "gia-tri" = skill Giá Trị (video câu ngẫm: giọng chậm, mỗi câu một cảnh, nhạc piano tự sáng tác)
    music_ref: str | None = None     # gia-tri: nhạc mẫu (đường dẫn) — C-Cut chỉ lấy giọng / nhịp / cảm xúc rồi tự sáng tác bản mới
    tone: str | None = None          # gia-tri: tông kênh khi không có nhạc mẫu: thien-nhien | pho-dem | doi-thuong-am
    music_seed: int | None = None    # gia-tri: cùng seed = cùng chủ đề nhạc (kênh nghe quen tai)
    ev_style: str | None = None      # Cartoon (explainer-video): mẫu phong cách người dùng chọn trong thư viện (assets/explainer/ccut/catalog.json)
    music_id: str | None = None      # gia-tri: nhạc thư viện miễn phí "mixkit:<mã>" (ưu tiên hơn nhạc tự sáng tác; tra bằng `v2m musicsearch piano`)
    docs: list[str] | None = None    # motion-maps: mặt bằng tầng / brochure / sơ đồ tổng thể (ảnh, PDF) → kiểu 3D dựng đúng toà


def _gt_speed(voice_id: str, asked: float) -> float:
    """tốc độ đọc của skill Giá Trị: giọng thường 0.93 (≤ 0.95); giọng vốn đã chậm (vd ông già ngộ đạo, native_slow) → 1.10 (đo thật: ở 1.0 chậm hơn giọng nữ 0.93 khoảng 5% và nghe vẫn chậm; 1.07 ≈ nhỉnh hơn giọng nữ ~2%)."""
    from . import voice as V
    slow = bool(V.PRESETS.get(voice_id, {}).get("native_slow"))
    if asked == 1.1:                       # mặc định của API
        return 1.10 if slow else 0.93
    return min(asked, 1.10 if slow else 0.95)


def _article_item(text: str, forced: bool) -> dict | None:
    """ô kịch bản / ý tưởng là LINK bài báo (hoặc chọn “Từ bài báo” rồi dán nội dung bài) → việc dựng video tin tức.
    Mở link ngay lúc thêm: không mở được (cần đăng nhập, bị chặn…) → báo rõ để người dùng dán nội dung bài."""
    text = (text or "").strip()
    if not text:
        return None
    url = ART.find_url(text)
    if url:
        try:
            a = ART.fetch(url)
        except ART.ArticleError as e:
            raise HTTPException(400, str(e))
    elif forced:
        a = ART.from_text(text)
        if len(ART.body_text(a).split()) < 60:
            raise HTTPException(400, "Dán link bài báo, hoặc dán tiêu đề + nội dung bài (dòng đầu là tiêu đề, ít nhất vài đoạn).")
    else:
        return None
    return {"name": (a.get("title") or "Tin tức")[:60], "article": a, "note": ART.note_of(text) if url else ""}


@router.post("/t2v/add")
def t2v_add(b: T2VIn):
    """thêm việc Text to Video: kịch bản (1 hoặc nhiều video) hoặc yêu cầu + số giây."""
    from . import t2v as TV
    from . import voice as V
    gt0 = (b.style or "").strip().lower() in ("gia-tri", "gia_tri", "giá trị")
    if not b.voice and gt0:
        raise HTTPException(400, "Giá Trị: chọn giọng đọc (trường voice) — skill này không có giọng mặc định; xem GET /api/ccut/voices")
    b.voice = b.voice or "nam_huong_dan"
    if b.voice not in [v["id"] for v in V.voices()]:
        raise HTTPException(400, "chọn giọng đọc")
    gt = (b.style or "").strip().lower() in ("gia-tri", "gia_tri", "giá trị")
    mm = (b.style or "").strip().lower().replace("_", "-") in ("motion-maps", "motion maps", "motionmaps")
    ev = (b.style or "").strip().lower().replace("_", "-") in ("explainer-video", "explainer", "cartoon", "hoat-hinh", "hoạt hình", "hoat hinh", "minh-hoa", "minh họa")
    evs = None
    if ev:                                       # Cartoon: BẮT BUỘC chọn một mẫu trong thư viện — video dựng đúng mẫu đó
        from . import explainer as EX
        evs = (b.ev_style or "").strip()
        if not evs:
            raise HTTPException(400, "Cartoon: chọn một mẫu trong thư viện (trường ev_style — danh sách ở GET /api/ccut/ev/catalog)")
        if evs not in EX.catalog_ids():
            raise HTTPException(400, f"không có mẫu Cartoon “{evs}”")
    if b.style and not gt and not mm and not ev and b.style.strip().lower() not in ("text-to-video", "t2v"):
        raise HTTPException(400, f"style “{b.style}” không có trong Text to Video (dùng \"gia-tri\", \"motion-maps\", \"explainer-video\" (Cartoon) hoặc bỏ trống)")
    if gt:
        if b.music_ref and not Path(b.music_ref).expanduser().is_file():
            raise HTTPException(400, f"music_ref không có file: {b.music_ref}")
        if b.music_id and not re.fullmatch(r"(mixkit:)?\d{1,5}", b.music_id.strip()):
            raise HTTPException(400, "music_id phải dạng mixkit:<mã số>, vd mixkit:714")
        if b.tone and b.tone not in ("thien-nhien", "pho-dem", "doi-thuong-am"):
            raise HTTPException(400, "tone phải là thien-nhien | pho-dem | doi-thuong-am")
    docs = _docs(b.docs) if mm else []
    items = []
    art = _article_item((b.request or b.text or "") if not b.path else "", b.mode == "article") if not gt else None
    if art:
        items.append(art)
    elif b.request and b.request.strip() and not (b.text or b.path):
        name = re.sub(r"\s+", " ", b.request.strip())[:60]
        items.append({"name": name, "request": b.request.strip(), "seconds": max(15, min(600, int(b.seconds)))})
    else:
        try:
            raw = TV.read_text(b.path) if b.path else (b.text or "")
        except TV.T2VError as e:
            raise HTTPException(400, str(e))
        if not raw.strip():
            raise HTTPException(400, "chưa có kịch bản")
        for v in TV.split(raw):
            sp = TV.spoken(v["text"])                    # số từ / thời lượng tính theo LỜI ĐỌC (không tính ghi chú, link)
            items.append({"name": v["title"][:60], "script": sp, **({"script_raw": v["text"]} if sp != v["text"].strip() else {})})
    added, reused = [], []
    for it in items:
        key = (it.get("name"), it.get("script") or it.get("request") or ((it.get("article") or {}).get("url")))
        old = next((q for q in STATE["queue"] if q.get("kind") == "t2v" and q.get("status") != "done"
                    and (q.get("name"), q.get("script") or q.get("request") or ((q.get("article") or {}).get("url"))) == key), None)
        if old:        # gửi lại ĐÚNG việc cũ (cùng tên + cùng kịch bản) → dựng tiếp trong dự án cũ, giữ giọng + kế hoạch đã làm
            if old.get("status") in ("cancelled", "failed"):
                old["status"] = "wait"
                old["voice"], old["speed"] = b.voice, b.speed
            reused.append(old["name"])
            continue
        added.append(it)
    items = added
    for it in items:
        words = len((it.get("script") or "").split())
        if it.get("article"):
            a = it["article"]
            meta0 = f"bài báo {a.get('source') or ''} · {len(ART.body_text(a).split())} từ · tự tóm ~40–90s"
        if gt:
            it.update(style="gia-tri", variant="gia-tri", music_ref=str(Path(b.music_ref).expanduser()) if b.music_ref else None,
                      tone=b.tone, music_seed=b.music_seed, music_id=(b.music_id.strip() if b.music_id else None))
        if mm:
            it.update(style=MM, variant=MM, **({"docs": docs} if docs else {}))
        if ev:
            it.update(style=EV, variant=EV, ev_style=evs)
        it.update(kind="t2v", path=f"t2v:{int(time.time() * 1000)}:{len(STATE['queue'])}", status="wait", project=None,
                  voice=b.voice, speed=(_gt_speed(b.voice, b.speed) if gt else b.speed),
                  formats=(["9x16"] if gt or mm else ([f for f in b.formats if f in ("9x16", "16x9")] or ["9x16"]) if ev else ([f for f in b.formats if f in ("9x16", "16x9")] or ["9x16", "16x9"])),
                  meta=(meta0 if it.get("article") else f"kịch bản {words} từ · ~{words / TV.WPS:.0f}s" if words
                        else f"yêu cầu · ~{it.get('seconds')}s") + " · giọng " +
                  next(v["name"] for v in V.voices() if v["id"] == b.voice))
        STATE["queue"].append(it)
    save_queue()
    return {"added": [i["name"] for i in items], "resumed": reused, "queue": STATE["queue"]}


def _v2m_render(item: dict, pid: str, job: dict, settings: dict, log, sess):
    """xuất timeline dọc/ngang Claude đã viết (Voice to Motion, Text to Video dùng chung)."""
    from .v2m import __main__ as V
    pdir = P.PROJECTS / pid
    job["done"].append("plan"); job["stage"] = "render"
    out_dir = export_dir(settings)
    fmts = [f for f in ("9x16", "16x9") if (pdir / f"timeline_{f}.json").exists()]
    want = (sess.plan_ready() or {}).get("formats") or item.get("formats")   # người dùng dặn “chỉ dọc”/“chỉ ngang” → Claude ghi vào plan_ready.json
    if want:
        fmts = [f for f in fmts if f in want]
    if not fmts:
        raise RuntimeError("Claude chưa ghi timeline_9x16.json / timeline_16x9.json")
    dur = json.loads((pdir / fmts[0].join(("timeline_", ".json"))).read_text(encoding="utf-8")).get("duration") or 60
    job["frames"] = int(float(dur) * 30)
    try:
        res = V.render(pdir, *fmts, progress=lambda m: log(str(m).replace("v2m frame", "render frame")))
    except SystemExit as e:              # lỗi timeline/QA → giao Claude sửa (tối đa 3 lần), không xuất lại liên tục
        (pdir / "plan_ready.json").replace(pdir / "plan_ready.rejected.json")
        item["pf_tries"] = item.get("pf_tries", 0) + 1
        if item["pf_tries"] <= 3:
            sess.send(f"App chưa xuất được, sửa rồi chạy lại check và ghi lại plan_ready.json:\n{e}", show=False)
        raise _self_fix(item, "Kiểm tra trước khi xuất có lỗi", str(e))
    item["pf_tries"] = 0
    base = _final_path(item, out_dir, False)
    outs = []
    for (video, qa), fmt in zip(res, fmts):
        f = base.with_name(f"{base.stem}_{fmt}.mp4")
        shutil.copy2(video, f); outs.append(f)
        if not qa.get("ok"):
            log(f"QA {fmt}: " + "; ".join(qa.get("errors", [])[:3]))
    job["done"].append("render"); job["percent"] = 100
    item.update(status="done", output=str(outs[0]), outputs=[str(o) for o in outs])
    pr = pdir / "plan_ready.json"
    if pr.exists():
        pr.replace(pdir / "plan_ready.used.json")
    notify("ok", f"Xong {item['name']} → " + ", ".join(o.name for o in outs))
    save_queue()


class SelfFix(RuntimeError):
    """kiểm tra trước / sau khi xuất còn lỗi và ĐÃ GIAO Claude sửa (≤ 3 lần): không phải hỏng — việc chuyển sang
    trạng thái "claude" (Claude đang sửa), Claude ghi lại plan_ready.json thì app tự xuất lại."""


def _self_fix(item: dict, what: str, detail: str) -> RuntimeError:
    """lỗi để ném sau khi đã tăng item["pf_tries"]: ≤ 3 lần → SelfFix (đang sửa), quá 3 → lỗi thật."""
    n = item.get("pf_tries", 0)
    if n <= 3:
        return SelfFix(f"{what} — Claude đang tự sửa (lần {n}/3): {detail[:200]}")
    return RuntimeError(f"{what} — vẫn lỗi sau 3 lần Claude sửa, xem khung chat: {detail[:200]}")


def _item_failed(item: dict, job: dict, e: Exception) -> bool:
    """xử lý chung khi một việc trong hàng chờ ném lỗi. Trả True nếu là lệnh huỷ (dừng cả hàng chờ)."""
    cancelled = str(e) == "cancelled" or job["cancel"]
    if isinstance(e, SelfFix) and not cancelled:
        item["status"] = "claude"
        item["error"] = None
        item["note"] = str(e)[:300]
        job["log"].append(str(e))
        notify("warn", f"{item['name']}: {str(e)[:160]}")
        return False
    item["status"] = "cancelled" if cancelled else "failed"
    item["error"] = None if cancelled else str(e)[:300]
    item.pop("note", None); item.pop("_idle_t", None)
    if item.get("project") and not cancelled:   # hỏng thật: cất plan_ready → trình theo dõi không tự xuất lại liên tục (từng lặp 9 s/lần)
        pr = P.PROJECTS / item["project"] / "plan_ready.json"
        try:
            if pr.exists():
                pr.replace(pr.with_name("plan_ready.failed.json"))
        except OSError:
            pass
    job["log"].append(traceback.format_exc()[-1200:])   # ghi thẳng, không qua log() (log() ném lệnh dừng)
    if not cancelled:
        try:
            with open(ROOT / "error.log", "a", encoding="utf-8") as f:
                f.write(f"\n=== {time.strftime('%Y-%m-%d %H:%M:%S')} · {item['name']} · {job['stage']}\n{traceback.format_exc()}")
        except Exception:
            pass
    notify("error" if not cancelled else "warn", f"{item['name']}: {'đã hủy' if cancelled else 'lỗi ở bước ' + job['stage']}")
    return cancelled


def _run_queue(settings: dict):
    job = STATE["job"]
    base_settings = settings

    def log(m):
        _pause_wait(job)
        job["log"].append(str(m)); job["log"] = job["log"][-300:]; _progress(job)
        if job["cancel"]:
            raise RuntimeError("cancelled")

    for item in STATE["queue"]:
        if item["status"] not in ("wait", "failed"):
            continue
        if job["cancel"]:
            break
        settings = {**base_settings, "style": _item_style(item, base_settings)}   # mỗi việc dựng đúng kiểu của nó
        multi = item.get("kind") == "multi"
        pid = _slug(Path(item["path"]).stem if not multi else Path(item["path"]).name)
        if item.get("kind") == "t2v":       # việc từ kịch bản: tên dự án theo tiêu đề + mã việc (không trùng)
            pid = item.get("project") or (_slug(item["name"])[:40] + "_" + item["path"].split(":")[1][-6:])
        _flush_stage(job)                      # bước cuối của video trước (vd Xuất) — đo tới lúc video đó xong
        pr_failed = P.PROJECTS / pid / "plan_ready.failed.json"
        if pr_failed.exists() and not (P.PROJECTS / pid / "plan_ready.json").exists():
            try:                               # người dùng bấm chạy lại video hỏng → dùng lại kế hoạch đã có, không bắt lập lại
                pr_failed.replace(pr_failed.with_name("plan_ready.json"))
            except OSError:
                pass
        item.update(status="running", project=pid, error=None); save_queue()
        from . import agent as A
        if pid in A.SESSIONS:                  # bấm chạy lại → đếm lại số lần giao lại việc từ 0
            A.SESSIONS[pid].restarts = 0
            A.SESSIONS[pid].limited_until = 0
            A.SESSIONS[pid].reset_model()
        _apply_channel(item)
        job.update(project=pid, video=item["name"], stage="analyze" if multi else "ingest", done=[], t0=time.time(),
                   percent=0, eta_s=None, stages=STAGES_MULTI if multi else STAGES)
        if settings.get("style") == REVIEW or item.get("kind") == "review":
            job["stages"] = STAGES_REVIEW
            try:
                _run_review(item, pid, job, settings, log)
            except (Exception, SystemExit) as e:   # SystemExit (báo lỗi của tool) cũng phải đánh dấu hỏng — không kẹt “đang dựng 0%”
                if _item_failed(item, job, e):
                    break
            continue
        if item.get("kind") == "t2v":
            job["stages"] = {"gia-tri": STAGES_GT, MM: STAGES_MM, EV: STAGES_EV}.get(item.get("variant"), STAGES_T2V)
            try:
                _run_t2v(item, pid, job, settings, log)
            except (Exception, SystemExit) as e:   # SystemExit (báo lỗi của tool) cũng phải đánh dấu hỏng — không kẹt “đang dựng 0%”
                if _item_failed(item, job, e):
                    break
            continue
        if settings.get("style") == MM and not multi:     # Motion Maps từ file voice / video (chỉ lấy tiếng)
            job["stages"] = STAGES_MM_V
            try:
                _run_mm_voice(item, pid, job, settings, log)
            except (Exception, SystemExit) as e:   # SystemExit (báo lỗi của tool) cũng phải đánh dấu hỏng — không kẹt “đang dựng 0%”
                if _item_failed(item, job, e):
                    break
            continue
        if settings.get("style") == V2M and not multi:
            job["stages"] = STAGES_V2M
            try:
                _run_v2m(item, pid, job, settings, log)
            except (Exception, SystemExit) as e:   # SystemExit (báo lỗi của tool) cũng phải đánh dấu hỏng — không kẹt “đang dựng 0%”
                if _item_failed(item, job, e):
                    break
            continue
        c = P.Ctx(pid, log, cancel=lambda: job["cancel"])
        try:
            from . import agent as A
            L.can_start(settings.get("style") or "talking-head-style", pid)    # skill bán: hết lượt thử → báo ngay
            src = item["path"]
            if multi:
                src = str(_run_multi(item, pid, job, settings, log))
                c = P.Ctx(pid, log, cancel=lambda: job["cancel"])
                job["stage"] = "ingest"
            P.step_ingest(c, src); job["done"].append("ingest")
            job["stage"] = "transcribe"; P.step_transcribe(c); job["done"].append("transcribe")
            job["frames"] = int(c.project.source.duration * 30)
            job["stage"] = "matting"; P.step_matting(c); job["done"].append("matting")
            if not multi:   # clip đơn: dò đoạn nhìn điện thoại/quay đi để agent che bằng MG
                from . import gaze as GZ, pointing as PT   # hướng nhìn + cử chỉ chỉ tay (để highlight vật)
                GZ.run(c); PT.run(c)
            job["stage"] = "plan"
            _write_script(pid, item.get("script"))
            sess = A.get(pid, settings["style"])
            if not sess.plan_ready():
                if multi:
                    sess.send("Bản thô đã ghép xong (work/assembled.mov, transcript đã ánh xạ). Đọc covers.json: "
                              "đoạn kind=broll/mg chỉ dùng lớp chữ front_of_subject; kind=mg và audio_only BẮT BUỘC có "
                              "Motion Graphics minh họa phủ kín. Giờ lập kế hoạch như thường, preflight, ảnh tĩnh, "
                              "rồi ghi plan_ready.json.", show=False)
                elif not sess.messages:
                    sess.send(f"Dựng video `{item['name']}` (dự án `{pid}`) theo style `{settings['style']}`. "
                              + ("Có kịch bản gốc ở script.txt — đối chiếu transcript với kịch bản trước. " if item.get("script") else "")
                              + "Bắt đầu: đọc skill + transcript, sửa lỗi chép lời (tự quyết, ghi nhật ký confirm.json — không chờ duyệt), lập kế hoạch, "
                              "preflight, ảnh tĩnh, rồi ghi plan_ready.json.", show=False)
                    sess._add("claude", f"Đã nhận video {item['name']}. Mình bắt đầu lập kế hoạch theo style.", kind="text")
                item["status"] = "claude"
                idle_st = {"mark": _plan_mark(sess.dir)}
                while not sess.plan_ready():          # chờ Claude; người dùng vẫn chat/góp ý trong lúc này
                    _pause_wait(job)
                    if job["cancel"]:
                        sess.stop(); raise RuntimeError("cancelled")
                    job["activity"] = sess.activity
                    if sess.denied and not sess.busy and not sess.plan_ready():
                        # bị chặn 1 lệnh không phải lỗi chết: nhắc Claude dùng đúng dạng lệnh rồi làm tiếp
                        cmd = sess.denied
                        log(f"lệnh bị chặn quyền: {cmd}")
                        if sess.denials >= 3:
                            raise RuntimeError(f"Claude bị chặn quyền nhiều lần, lệnh cuối: {cmd} — báo lỗi này cho nhà phát triển")
                        sess.denials += 1
                        sess.send(f"Lệnh vừa rồi bị chặn quyền: `{cmd}`. Chỉ dùng đúng dạng `.venv/bin/python ...` (tải ảnh: "
                                  f".venv/bin/python -m thagent.tools img {pid} <url> i_ten.jpg [nguồn]), không cd, không nối lệnh "
                                  "bằng && ; |, không tiền tố biến môi trường. Làm tiếp việc đang dở cho tới khi ghi plan_ready.json.",
                                  show=False)
                        continue
                    if not sess.busy and not sess.plan_ready():   # Claude đã dừng giữa chừng mà chưa xong → giao lại việc
                        time.sleep(5)
                        if not sess.busy and not sess.plan_ready():
                            _on_idle(sess, job, item, idle_st)
                    sess.watchdog()
                    time.sleep(2)
                item["status"] = "running"
            c = P.Ctx(pid, log, cancel=lambda: job["cancel"])
            job["done"].append("plan")
            job["stage"] = "preflight"
            from .preflight import check
            res = check(pid)
            errs = [m for s, m in res if s == "error"]
            job["preflight"] = res
            if errs:
                # bỏ plan_ready → không tự xuất lại liên tục; giao lỗi cho Claude sửa (tối đa 3 lần), Claude ghi lại plan_ready thì mới xuất lại
                (c.dir / "plan_ready.json").replace(c.dir / "plan_ready.rejected.json")
                item["pf_tries"] = item.get("pf_tries", 0) + 1
                if item["pf_tries"] <= 3:
                    sess.send("Preflight còn lỗi, app chưa xuất. Sửa kế hoạch cho hết lỗi, chạy lại preflight rồi ghi lại plan_ready.json:\n- "
                              + "\n- ".join(errs[:8]), show=False)
                raise _self_fix(item, "Kiểm tra trước khi xuất có lỗi", "; ".join(errs[:3]))
            item["pf_tries"] = 0
            job["done"].append("preflight")
            job["stage"] = "render"
            if not c.project.style.get("frame"):              # dự án cũ (trước khi tự nhận khung): giữ lựa chọn khổ trong Cài đặt
                c.project.style["formats"] = list(settings.get("th_formats") or ["9x16"])
            else:                                             # tự nhận khung theo clip gốc: ngang → 16:9, dọc → 9:16
                c.project.style["formats"] = ["16x9"] if c.project.style["frame"][0] > c.project.style["frame"][1] else ["9x16"]
            c.save()
            rec = P.step_render(c, None, "ccut")
            out_dir = export_dir(settings)
            final = _final_path(item, out_dir, multi)
            outs = []
            if "9x16" in c.project.style["formats"] or c.project.style.get("frame"):
                f0 = final.with_name(f"{final.stem}_{'16x9' if c.project.style['formats'] == ['16x9'] else '9x16'}{final.suffix}")
                shutil.copy2(ROOT / rec["file"], f0); outs.append(f0)
            if rec.get("file_16x9"):
                fw = final.with_name(f"{final.stem}_16x9{final.suffix}")
                shutil.copy2(ROOT / rec["file_16x9"], fw); outs.append(fw)
            job["done"].append("render"); job["percent"] = 100
            final = outs[0]
            item.update(status="done", output=str(final), outputs=[str(o) for o in outs])
            from . import channels as CH
            CH.exported(c.dir)             # lần xuất đầu → +1 video cho kênh (15 video đổi nền)
            pr = c.dir / "plan_ready.json"
            if pr.exists():
                pr.replace(c.dir / "plan_ready.used.json")
            notify("ok", f"Xong {item['name']} → {final.name}")
        except (Exception, SystemExit) as e:
            for part in c.dir.rglob("*.part*"):                 # dọn file tạm dở dang
                part.unlink(missing_ok=True)
            if _item_failed(item, job, e):
                break
    _flush_stage(job)
    job["state"] = "cancelled" if job["cancel"] else "done"
    save_queue()
    if job["state"] == "done":                      # đo giới hạn Claude đúng 1 lần sau khi xong video (không đo nền)
        from . import agent as _A1
        threading.Thread(target=_A1.refresh_limits, daemon=True).start()


@router.post("/start")
def start():
    with LOCK:
        if STATE["job"] and STATE["job"]["state"] == "running":
            raise HTTPException(409, "Đang dựng")
        if not WS:
            raise HTTPException(400, "Tạo dự án trước")
        if not any(q["status"] in ("wait", "failed") for q in STATE["queue"]):
            # không có job nào đang chạy mà việc vẫn ở trạng thái dở (đã dừng / đang dựng / chờ Claude / chờ giới hạn — thường do app tắt hoặc
            # mất kết nối giữa chừng) → bấm Bắt đầu = dựng tiếp từ chỗ dở (checkpoint: giọng, kế hoạch, plan_ready.json đã có thì giữ)
            stopped = [q for q in STATE["queue"] if q["status"] in ("cancelled", "running", "claude", "waiting_claude", "limit")]
            if not stopped:
                raise HTTPException(400, "Hàng chờ trống — thêm video, kịch bản hoặc file giọng trước")
            for q in stopped:
                q["status"] = "wait"
            save_queue()
        s = load_settings()
        STATE["job"] = {"state": "running", "stage": "", "done": [], "log": [], "cancel": False, "percent": 0,
                        "eta_s": None, "t0": time.time(), "confirm": []}
        threading.Thread(target=_run_queue, args=(s,), daemon=True).start()
    _ensure_watcher()
    return {"ok": True}


KEEP_PIDS: set[int] = set()     # tiến trình KHÔNG được dừng khi app thoát (trình cài bản cập nhật — nó chờ app tắt rồi mới cài)


def _kill_children():
    """dừng ffmpeg/Claude/lệnh phụ — KHÔNG đụng tới tiến trình hiển thị cửa sổ (WebView2) kẻo trắng màn hình,
    và KHÔNG đụng trình cài bản cập nhật (KEEP_PIDS, kể cả tiến trình con của nó)."""
    import psutil
    from . import agent as A
    A.stop_all()
    keep = ("webview", "msedge", "webkit", "crashpad", "conhost")
    spare = set(KEEP_PIDS)
    for pid in list(KEEP_PIDS):
        try:
            spare |= {c.pid for c in psutil.Process(pid).children(recursive=True)}
        except Exception:
            pass
    for ch in psutil.Process().children(recursive=True):
        try:
            if ch.pid not in spare and not any(k in ch.name().lower() for k in keep):
                ch.kill()
        except Exception:
            pass


def reap_orphans(log=None) -> int:
    """dọn tiến trình MỒ CÔI của lần mở app trước (app tắt / tự cập nhật khi Claude, ffmpeg, HyperFrames còn chạy):
    chỉ những tiến trình (1) chạy trong / nhắc tới thư mục dữ liệu C-Cut và (2) tiến trình mẹ đã chết.
    Không đụng tiến trình của app khác (CN.AI…) hay của một C-Cut khác đang mở."""
    import psutil
    root = str(ROOT)
    me = os.getpid()
    n = 0
    for pr in psutil.process_iter(["pid", "ppid", "cmdline"]):
        try:
            if pr.pid == me:
                continue
            ppid = pr.info["ppid"]
            if ppid not in (0, 1) and psutil.pid_exists(ppid):
                continue
            argv = pr.info["cmdline"] or []
            if len(argv) <= 1 and argv and Path(argv[0]).stem.lower() == "c-cut":
                continue                         # chính app C-Cut (mở từ Dock / Finder thì tiến trình mẹ là hệ thống) — không phải mồ côi
            cmd = " ".join(argv)
            try:
                cwd = pr.cwd()
            except Exception:
                cwd = ""
            if not (cwd == root or cwd.startswith(root + os.sep) or root in cmd):
                continue
            for ch in pr.children(recursive=True):   # cả cây việc nó đang chạy (zsh → ccut-py check → node HyperFrames…)
                try:
                    ch.kill()
                    n += 1
                except Exception:
                    pass
            pr.kill()
            n += 1
        except Exception:
            pass
    if n and log:
        log(f"dọn {n} tiến trình còn sót của lần mở trước")
    return n


def _children():
    import psutil
    keep = ("webview", "msedge", "webkit", "crashpad", "conhost")
    out = []
    for ch in psutil.Process().children(recursive=True):
        try:
            if not any(k in ch.name().lower() for k in keep):
                out.append(ch)
        except Exception:
            pass
    return out


def _pause_wait(job):
    """điểm chờ khi tạm dừng (luồng dựng gọi ở mỗi bước báo tiến độ / vòng chờ Claude)."""
    while job.get("paused") and not job.get("cancel"):
        time.sleep(0.5)


@router.post("/pause")
def pause():
    """tạm dừng: treo mọi tiến trình con (Claude, ffmpeg, dựng hình, chép lời) — tiếp tục là chạy tiếp đúng chỗ."""
    j = STATE["job"]
    if j and j["state"] == "running" and not j.get("paused"):
        j["paused"], j["pause_t"] = True, time.time()
        for ch in _children():
            try:
                ch.suspend()
            except Exception:
                pass
    return {"ok": True}


@router.post("/resume")
def resume():
    from . import agent as A
    j = STATE["job"]
    if j and j.get("paused"):
        for ch in _children():
            try:
                ch.resume()
            except Exception:
                pass
        dt = time.time() - j.get("pause_t", time.time())
        j["t0"] = j.get("t0", time.time()) + dt                      # thời gian tạm dừng không tính vào ước lượng
        for sess in list(A.SESSIONS.values()):
            sess.last_evt = time.time()                              # Claude vừa được đánh thức — không coi là treo
        j["paused"] = False
    return {"ok": True}


@router.post("/cancel")
def cancel():
    j = STATE["job"]
    if j and j["state"] == "running":
        if j.get("paused"):
            resume()
        j["cancel"] = True
        j["stage_label"] = "Đang dừng…"
        _kill_children()          # ffmpeg/ghi file đang chạy dừng ngay; bước kế tiếp sẽ thấy cờ hủy
    return {"ok": True}


# ---------------- tóm tắt dự án ----------------
def _v2m_summary(pid: str) -> dict:
    """dự án Voice to Motion (không có project.json): bản đã xuất dọc/ngang + ảnh tổng hợp cảnh của lần xuất gần nhất."""
    pdir = P.PROJECTS / pid
    q = next((q for q in reversed(STATE["queue"]) if q.get("project") == pid and q.get("outputs")), None)
    outs = [Path(o) for o in (q or {}).get("outputs", []) if Path(o).exists()]
    if not outs:
        outs = [f for f in (pdir / f"{pid}_{fmt}.mp4" for fmt in ("9x16", "16x9")) if f.exists()]
    vs = sorted((d for d in (pdir / "versions").glob("v[0-9][0-9][0-9]") if d.is_dir()), key=lambda d: d.name)
    stills = next((sorted(d.glob("sheet*.jpg")) for d in reversed(vs) if any(d.glob("sheet*.jpg"))), [])
    if not stills:
        stills = sorted(pdir.glob("stills*.jpg")) + sorted((pdir / "review").glob("stills_*.jpg"))
    lab = lambda f: "Ngang" if "16x9" in f.name else "Dọc"
    return {"id": pid, "stills": [str(f) for f in stills], "timeline": [], "counts": {}, "credits": {},
            "output": str(outs[0]) if outs else None, "final": str(outs[0]) if outs else None,
            "outputs": [{"label": lab(f), "path": str(f)} for f in outs]}


def project_summary(pid: str | None) -> dict | None:
    if pid and not (P.PROJECTS / pid / "project.json").exists() and (any((P.PROJECTS / pid).glob("timeline*.json"))
                                                                   or (P.PROJECTS / pid / "review" / "inventory.json").exists()):
        return _v2m_summary(pid)
    if not pid or not (P.PROJECTS / pid / "project.json").exists():
        return None
    c = P.Ctx(pid)
    pl = c.project.plan
    out = {"id": pid, "stills": [], "timeline": [], "counts": {}, "credits": {}, "output": None}
    if c.project.renders:
        last = c.project.renders[-1]
        vdir = (ROOT / last["file"]).parent
        for r in reversed(c.project.renders):   # lần xuất gần nhất có ảnh tĩnh (bản chỉ trộn lại tiếng không có)
            snaps = sorted((ROOT / r["file"]).parent.glob("snap_*.jpg"))
            if snaps:
                out["stills"] = [str(p) for p in snaps][:14]
                break
        out["output"] = str(ROOT / last["file"]) if not Path(last["file"]).is_absolute() else last["file"]
    # bản đã chép ra thư mục xuất (lưu về / mở thư mục dùng bản này)
    out["final"] = next((q["output"] for q in reversed(STATE["queue"]) if q.get("project") == pid and q.get("output")
                         and Path(q["output"]).exists()), None)
    if pl and pl.duration_frames:
        segs = sorted((m["start"], m["end"]) for m in pl.mg)
        prev, tl = 0, []
        for a, b in segs:
            if a > prev:
                tl.append({"kind": "talk", "len": a - prev})
            tl.append({"kind": "graphic", "len": b - a}); prev = b
        if prev < pl.duration_frames:
            tl.append({"kind": "talk", "len": pl.duration_frames - prev})
        out["timeline"] = tl
        talks = [x["len"] for x in tl if x["kind"] == "talk"]
        out["counts"] = {"text": sum(1 for g in pl.text_groups if g.enabled), "sfx": len({x.asset for x in pl.sounds}),
                         "graphic": len(pl.mg), "longest_talk_s": round(max(talks) / 30, 1) if talks else 0}
        proj = [v for v in pl.visuals if v.file]
        mg_photos = {el["file"] for m in pl.mg for sc in m["scenes"] for el in sc["elements"] if el["type"] == "photo"}
        out["credits"] = {"project_photos": len(proj), "illustrations": len([f for f in mg_photos if "assets_mg" in f or "assets_web" in f]),
                          "icons": "Uicons by Flaticon", "sfx": len({s.asset for s in pl.sounds}),
                          "lines": [f"{v.label}: {v.source}" for v in proj] + ["Icons: Uicons by Flaticon"]}
    return out


@router.get("/channels")
def channels_get():
    from . import channels as CH
    return {"every": CH.EVERY, "channels": CH.summary()}


# ---------------- bản quyền skill ----------------
_LIC = {"products": None, "at": 0.0, "syncing": False}


def _lic_sync_bg(force: bool = False):
    """đồng bộ nền (mã đã mua, lượt thử) — tối đa 10 phút/lần, không chặn giao diện."""
    if _LIC["syncing"] or (not force and time.time() - (L._load().get("synced") or 0) < 600):
        return

    def run():
        _LIC["syncing"] = True
        try:
            L.sync()
            _LIC.update(products=L.products(), at=time.time())
        except Exception:
            pass
        finally:
            _LIC["syncing"] = False
    threading.Thread(target=run, daemon=True).start()


@router.get("/license")
def license_get():
    _lic_sync_bg()
    if _LIC["products"] is None or time.time() - _LIC["at"] > 600:
        try:
            _LIC.update(products=L.products(), at=time.time())
        except Exception:
            pass
    ship = set(L.PAID) | {L.COMBO}                   # chỉ skill có trong app — skill đã gỡ (minh-hoa) dù máy chủ còn dòng cũng không hiện
    return {**L.summary(), "products": [p for p in _LIC["products"] or [] if p.get("id") in ship]}


@router.post("/license/sync")
def license_sync():
    try:
        L.sync()
    except L.LicenseError as e:
        raise HTTPException(400, str(e).replace("BẢN QUYỀN: ", ""))
    return license_get()


class LicKeyIn(BaseModel):
    key: str


@router.post("/license/activate")
def license_activate(body: LicKeyIn):
    try:
        r = L.activate(body.key)
    except L.LicenseError as e:
        raise HTTPException(400, str(e).replace("BẢN QUYỀN: ", ""))
    notify("ok", f"Đã kích hoạt {r['name']}")
    return {"result": r, **license_get()}


class LicOrderIn(BaseModel):
    product: str
    contact: str = ""


@router.post("/license/order")
def license_order(body: LicOrderIn):
    try:
        return L.order(body.product, body.contact)
    except L.LicenseError as e:
        raise HTTPException(400, str(e).replace("BẢN QUYỀN: ", ""))


@router.get("/license/order/{oid}")
def license_order_status(oid: str):
    try:
        r = L.order_status(oid)
    except L.LicenseError as e:
        raise HTTPException(400, str(e).replace("BẢN QUYỀN: ", ""))
    if r["activated"]:
        notify("ok", "Đã nhận tiền — skill đã mở khoá")
    return r


def _file_versions(queue: list[dict], proj: dict | None) -> dict:
    """mốc sửa của từng file đang xem trước — sửa video xong xuất lại đúng tên cũ thì giao diện vẫn biết là file mới."""
    fs = [f for q in queue for f in (q.get("outputs") or [q.get("output")])]
    if proj:
        fs += [proj.get("output"), *(o["path"] for o in proj.get("outputs") or []), *(proj.get("stills") or [])]
    out = {}
    for f in fs:
        if f and str(f) not in out:
            try:
                out[str(f)] = str(Path(f).stat().st_mtime_ns)       # chuỗi: số này quá lớn cho JavaScript
            except OSError:
                pass                                                 # file đã bị xoá / ổ rút ra
    return out


@router.get("/state")
def state(project: str | None = None):
    s = load_settings()
    if not STATE.get("_loaded"):
        STATE["_loaded"] = True; _ensure_watcher()      # mở app = phiên mới: không nạp lại hàng chờ/lịch sử cũ
    job = STATE["job"]
    pub_job = None
    if job:
        _progress(job) if job["state"] == "running" else None
        pub_job = {k: job.get(k) for k in ("state", "stage", "done", "percent", "eta_s", "stage_s", "detail", "video", "project", "activity", "paused")}
        pub_job["stages"] = [{"key": k, "label": l} for k, l, _ in (job.get("stages") or STAGES)]
        pub_job["log_tail"] = job["log"][-4:]
    pid = project or (job or {}).get("project") or next((q["project"] for q in reversed(STATE["queue"]) if q["project"]), None)
    confirms, activity, busy = [], "", False
    from . import agent as A
    usage = A.claude_status()
    if pid:
        if pid in A.SESSIONS or (P.PROJECTS / pid / "chat.json").exists():
            sess = A.get(pid, s["style"]); confirms, activity, busy = sess.confirms(), sess.activity, sess.busy
    alive = bool(pid and pid in A.SESSIONS and A.SESSIONS[pid].alive())
    cur_model = s["build_model"]
    if alive and A.SESSIONS[pid].bad_models:      # đang chạy bằng model dự phòng → hiện đúng model đang chạy
        cur_model = M.resolve(A.SESSIONS[pid].asked) or cur_model
    from . import channels as CH
    for q in STATE["queue"]:           # kênh thực tế của video (người dùng chọn hoặc Claude tự nhận)
        q["ch_now"] = CH.info(P.PROJECTS / q["project"]).get("channel") if q.get("project") else None
    proj = project_summary(pid)
    return {"app": {"name": "C-Cut", "version": APP_VERSION}, "workspace": WS or None, "settings": s,
            "client": {"name": CLIENT["name"], "active": client_active()},
            "claude": {"project": pid, "confirms": confirms, "activity": activity, "busy": busy, "usage": usage,
                       "alive": alive, "model": cur_model, "effort": M.effort_for(cur_model, s["build_effort"] if cur_model == s["build_model"] else None)}, "models": M.MODELS, "system": system_status(),
            "styles": list_styles(), "license": L.summary(), "queue": STATE["queue"], "job": pub_job, "project": proj,
            "vers": _file_versions(STATE["queue"], proj), "notifications": STATE["notifications"][-10:]}


# ---------------- kéo thả: nhận file (trình duyệt không cho biết đường dẫn) ----------------
from fastapi import File, UploadFile  # noqa: E402


@router.post("/upload")
async def upload(kind: str = "video", file: UploadFile = File(...)):
    s = load_settings()
    inc = P.PROJECTS / "_video_goc"
    inc.mkdir(parents=True, exist_ok=True)
    rel = Path(*[x for x in Path(file.filename).parts if x not in ("..", "/", "\\")])
    dest = inc / (rel if kind == "folder" else rel.name)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f, length=8 << 20)
    if kind == "style":
        return import_style(PathIn(path=str(dest)))
    if kind == "folder":
        return {"saved": str(dest)}
    return queue_add(PathsIn(paths=[str(dest)]))


# ---------------- Claude: chat, xác nhận ----------------
class ChatIn(BaseModel):
    project: str
    text: str


@router.get("/chat")
def chat_get(project: str):
    from . import agent as A
    s = load_settings()
    sess = A.get(project, s["style"])
    return {"messages": sess.messages[-200:], "busy": sess.busy, "activity": sess.activity, "confirms": sess.confirms()}


@router.post("/chat")
def chat_post(body: ChatIn):
    from . import agent as A
    s = load_settings()
    j = STATE.get("job") or {}
    if j.get("state") == "running" and j.get("project") == body.project and j.get("stage") in ("script", "voice"):
        # đang tạo kịch bản / giọng đọc: Claude CHƯA có việc. Gửi lời dặn lúc này làm Claude chạy tool chờ giọng xong (vòng thăm dò tốn giới hạn)
        # → giữ lời dặn, gộp vào lời giao việc ngay khi giọng xong
        pdir = P.PROJECTS / body.project
        pend = pdir / "chat_pending.json"
        try:
            items = json.loads(pend.read_text(encoding="utf-8")) if pend.exists() else []
        except Exception:
            items = []
        items.append(body.text)
        pend.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
        try:
            A.get(body.project, s["style"])._add("user", body.text + "  ⏳ (giữ lại — gửi cho Claude khi giọng đọc xong, để khỏi tốn giới hạn chờ)")
        except Exception:
            pass
        return {"ok": True, "held": True}
    try:
        A.get(body.project, s["style"]).send(body.text)
    except Exception as e:
        raise HTTPException(400, str(e))
    _ensure_watcher()
    return {"ok": True}


def _pending_notes(pdir: Path) -> str:
    """lời dặn đã giữ lại lúc chờ giọng đọc → câu chèn vào lời giao việc bước Kế hoạch (rồi xoá)."""
    f = pdir / "chat_pending.json"
    try:
        items = json.loads(f.read_text(encoding="utf-8"))
        f.unlink()
    except Exception:
        return ""
    return ("LỜI DẶN CỦA NGƯỜI DÙNG gửi trong lúc chờ giọng đọc (làm theo): " + " | ".join(str(x) for x in items) + ". ") if items else ""


class ConfirmIn(BaseModel):
    project: str
    id: str
    answer: str          # "ok" | text sửa


@router.post("/confirm")
def confirm(body: ConfirmIn):
    from . import agent as A
    s = load_settings()
    sess = A.get(body.project, s["style"])
    item = next((c for c in sess.confirms() if c["id"] == body.id), None)
    if not item:
        raise HTTPException(404)
    sess.set_confirm(body.id, "ok" if body.answer == "ok" else "edited")
    msg = (f"Mình xác nhận đúng: {item['text']}" if body.answer == "ok"
           else f"Sửa mục “{item['text']}”: {body.answer}")
    sess.send(msg)
    _ensure_watcher()
    return {"ok": True}


_WATCH = {"on": False}


def _watch_fixing(q: dict, idle_limit: float = 180.0):
    """việc đang chờ Claude tự sửa lỗi kiểm tra (SelfFix): Claude treo → khởi động lại (watchdog); Claude đã dừng
    hẳn mà chưa ghi lại plan_ready.json quá idle_limit giây (hoặc app vừa mở lại, không còn phiên) → báo lỗi thật,
    không để việc nằm mãi ở "đang sửa" (CN.AI / người dùng chờ vô hạn)."""
    from . import agent as A
    sess = A.SESSIONS.get(q["project"])
    if sess is not None and sess.busy:
        q.pop("_idle_t", None)
        try:
            sess.watchdog()
        except Exception:
            pass
        return
    t0 = q.setdefault("_idle_t", time.time())
    if sess is not None and time.time() - t0 < idle_limit:
        return
    q["status"] = "failed"
    q["error"] = ("Claude dừng mà chưa sửa xong lỗi kiểm tra — xem khung chat, góp ý để Claude làm tiếp. "
                  + str(q.get("note") or ""))[:300]
    q.pop("note", None); q.pop("_idle_t", None)
    notify("error", f"{q['name']}: Claude chưa sửa xong lỗi kiểm tra — xem khung chat")
    save_queue()


def _ensure_watcher():
    """Sau khi Claude sửa theo góp ý và ghi lại plan_ready.json → app tự kiểm tra + xuất lại."""
    if _WATCH["on"]:
        return
    _WATCH["on"] = True

    def loop():
        while True:
            time.sleep(3)
            j = STATE["job"]
            if j and j["state"] == "running":
                continue
            for q in STATE["queue"]:
                if q.get("project") and (P.PROJECTS / q["project"] / "plan_ready.json").exists() and q["status"] in ("done", "failed", "claude"):
                    q["status"] = "wait"
                    q.pop("note", None); q.pop("_idle_t", None)
                    notify("ok", f"Claude đã sửa xong {q['name']} — đang xuất lại")
                    start()
                    break
                if q["status"] == "claude" and q.get("note"):
                    _watch_fixing(q)
    threading.Thread(target=loop, daemon=True).start()


# ---------------- giọng đọc (6 giọng có sẵn + giọng nhân bản) — thagent/voice.py ----------------
from fastapi import Form  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402


def _voice_call(fn, *a, **k):
    from . import voice as V
    try:
        return fn(V, *a, **k)
    except V.VoiceError as e:
        raise HTTPException(400, str(e))
    except HTTPException:
        raise
    except Exception as e:                  # lỗi lạ → ghi error.log + báo rõ (không hiện “Internal Server Error”)
        try:
            with open(ROOT / "error.log", "a", encoding="utf-8") as f:
                f.write(f"\n=== {time.strftime('%Y-%m-%d %H:%M:%S')} · giọng đọc\n{traceback.format_exc()}")
        except Exception:
            pass
        raise HTTPException(500, f"Giọng đọc gặp lỗi ({type(e).__name__}: {str(e)[:160]}) — đã ghi vào error.log")


_MUSIC_AUTO = {"done": False}


@router.get("/music")
def music_catalog():
    """danh mục nhạc thư viện miễn phí (Mixkit) đi kèm app — chọn `music_id` cho skill Giá Trị. soft_score cao = nhẹ, hợp nhạc nền dưới giọng."""
    from . import music_gen as MG
    rows = [{**{k: r.get(k) for k in ("id", "name", "dur_s", "key", "bpm", "mood", "piano", "soft_score", "suit", "kieu")}, "stored": MG.stored(r["id"])}
            for r in MG.catalog()]
    import json as _j
    try:
        feat = _j.loads((P.ROOT / "assets" / "music_catalog.json").read_text(encoding="utf-8")).get("featured", {})
    except Exception:
        feat = {}
    if not _MUSIC_AUTO["done"] and not MG.SYNC.get("busy") and rows and not any(r["stored"] for r in rows):
        _MUSIC_AUTO["done"] = True       # lần đầu: tự tải kho nhạc về máy ở nền (không đóng gói vào app)
        import threading
        threading.Thread(target=lambda: MG.sync(100), daemon=True).start()
    return {"count": len(rows), "stored_count": sum(1 for r in rows if r["stored"]), "sync": dict(MG.SYNC), "featured": feat, "tracks": rows, "license": "Mixkit License — dùng miễn phí cho video, kể cả thương mại, không cần ghi nguồn"}


class MusicSyncIn(BaseModel):
    n: int = 60


@router.post("/music/sync")
def music_sync(b: MusicSyncIn):
    """tải ~n bài nhạc nhẹ nhất về KHO trên máy (music_lib/mixkit/, ngoại tuyến sau đó) — chạy nền, theo dõi ở GET /music → sync."""
    from . import music_gen as MG
    if not MG.SYNC["busy"]:
        threading.Thread(target=lambda: MG.sync(max(1, min(100, b.n))), daemon=True).start()
        MG.SYNC.update(busy=True, done=0, total=max(1, min(100, b.n)))
    return {"sync": dict(MG.SYNC)}


@router.get("/voices")
def voices_get():
    def f(V):
        if V.ready() and not V.full_ready():     # máy đang dùng bản nén → tự tải bản đầy đủ nền (giọng hay hơn), vẫn đọc được trong lúc tải
            V.download_bg()
        return {**V.status(), "voices": V.voices()}
    return _voice_call(f)


@router.post("/voices/download")
def voices_download():
    return _voice_call(lambda V: V.download_bg())


@router.get("/voices/sample/{vid}")
def voices_sample(vid: str):
    return FileResponse(_voice_call(lambda V: V.sample(vid)), media_type="audio/wav")


class SayIn(BaseModel):
    voice: str
    text: str
    speed: float = 1.0


@router.post("/voices/say")
def voices_say(b: SayIn):
    import hashlib
    from . import voice as V
    vd = V.PRESETS.get(b.voice, {})
    key = hashlib.sha1(f"{b.voice}|{b.speed}|{b.text}|{vd.get('name')}|{V._onnx_dir()}|{V.ENGINE_TAG}".encode()).hexdigest()[:16]
    out = V.VOICES / "_cache" / f"say_{key}.wav"
    if not out.exists():
        _voice_call(lambda V: V.say(b.text[:2000], b.voice, out, b.speed))
    return FileResponse(out, media_type="audio/wav")


@router.post("/voices/clone")
async def voices_clone(file: UploadFile = File(...), name: str = Form(...), consent: bool = Form(False)):
    from . import voice as V
    tmp = V.VOICES / "_cache" / ("up_" + re.sub(r"[^\w.-]", "_", Path(file.filename or "rec").name)[-60:])
    tmp.parent.mkdir(parents=True, exist_ok=True)
    with tmp.open("wb") as f:
        shutil.copyfileobj(file.file, f, length=8 << 20)
    try:
        import anyio
        return await anyio.to_thread.run_sync(lambda: _voice_call(lambda V: V.clone(tmp, name, consent)))
    finally:
        tmp.unlink(missing_ok=True)


@router.delete("/voices/{vid}")
def voices_delete(vid: str):
    _voice_call(lambda V: V.remove(vid))
    return voices_get()


@router.get("/fonts/display")
def fonts_display():
    """font chữ nhấn cho Review: 14 font đã duyệt, chỉ những font có cài trên máy (+ cờ chỉ có chữ HOA)."""
    from . import fonts as FT
    return {"fonts": FT.display_fonts()}


@router.get("/fonts/display/{fid}.png")
def fonts_display_png(fid: str):
    from fastapi import Response
    from . import fonts as FT
    try:
        return Response(FT.preview_png(fid), media_type="image/png", headers={"Cache-Control": "max-age=86400"})
    except FileNotFoundError:
        raise HTTPException(404, "Không có font này trên máy")
