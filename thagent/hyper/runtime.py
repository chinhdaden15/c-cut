"""HyperFrames runtime của app — cài/kiểm/gọi CLI đã GHIM phiên bản (không tự cập nhật trong lúc chạy job).

- Phiên bản ghim: assets/hyperframes/package.json + package-lock.json (đi kèm app). Cài vào <ROOT>/tools/hyperframes bằng `npm ci`
  → máy khác cài lại giống hệt. Nâng phiên bản = sửa 2 file đó + chạy bài thử (python -m thagent.hyper selftest), không tự nâng.
- Cần Node.js ≥ 22 (node hệ thống, hoặc <ROOT>/tools/node nếu app tự cài sau), FFmpeg (dùng đúng ffmpeg app đang dùng),
  Chrome (Chrome hệ thống; thiếu thì `hyperframes browser ensure` tải bản riêng).
- Môi trường chạy: tắt telemetry, tắt kiểm tra cập nhật, không tự cài skill cho agent (skill HyperFrames cho Claude là việc khác,
  không thay cho runtime này).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from ..paths import ROOT

PIN_DIR = (ROOT / "assets" / "hyperframes").resolve()                        # package.json + package-lock.json ghim (đi kèm app)
TOOL_DIR = (ROOT / "tools" / "hyperframes").resolve()            # nơi cài (ghi được) — tuyệt đối: node chạy ở thư mục job
NODE_MIN = 22


def pinned() -> dict:
    d = json.loads((PIN_DIR / "package.json").read_text(encoding="utf-8"))["dependencies"]
    return {"hyperframes": d["hyperframes"], "gsap": d["gsap"]}


def node_exe() -> str | None:
    for c in (ROOT / "tools" / "node" / "bin" / "node", ROOT / "tools" / "node" / "node.exe"):
        if c.exists():
            return str(c)
    return shutil.which("node")


def _node_version(exe: str) -> tuple[int, str]:
    try:
        v = subprocess.run([exe, "-v"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10).stdout.strip()
        return int(re.match(r"v(\d+)", v).group(1)), v
    except Exception:
        return 0, ""


def npm_cmd(node: str) -> list[str] | None:
    """[node, npm-cli.js] — chạy npm qua chính node (Windows: file `npm` cạnh node.exe là script bash → WinError 193)."""
    p = Path(node).resolve().parent
    for js in (p / "node_modules" / "npm" / "bin" / "npm-cli.js", p.parent / "lib" / "node_modules" / "npm" / "bin" / "npm-cli.js"):
        if js.exists():
            return [node, str(js)]
    for c in ((p / "npm.cmd", p / "npm") if os.name == "nt" else (p / "npm",)):
        if c.exists():
            return [str(c)]
    w = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    return [w] if w else None


def cli() -> Path:
    b = TOOL_DIR / "node_modules" / ".bin"
    return b / ("hyperframes.cmd" if os.name == "nt" else "hyperframes")


def cli_cmd() -> list[str]:
    """[node, bin/hyperframes.mjs] — gọi thẳng node (không qua shim .cmd của npm: Windows xử lý tham số .cmd khác, dễ lỗi)."""
    js = TOOL_DIR / "node_modules" / "hyperframes" / "bin" / "hyperframes.mjs"
    node = node_exe()
    return [node, str(js)] if node and js.exists() else [str(cli())]


def gsap_js() -> Path:
    return TOOL_DIR / "node_modules" / "gsap" / "dist" / "gsap.min.js"


def ffmpeg_exe() -> str | None:
    return shutil.which("ffmpeg")


WRAPPER = TOOL_DIR / "chrome-wrapper.sh"
CHROME_CACHE = Path.home() / ".cache" / "hyperframes" / "chrome"


def managed_chrome() -> str | None:
    """chrome-headless-shell do HyperFrames tải (bản khớp phiên bản ghim) — app LUÔN dùng bản này, không dùng Chrome cài sẵn
    trên máy (CI Windows: Chrome hệ thống treo khi chạy --version → HyperFrames báo lỗi)."""
    name = "chrome-headless-shell.exe" if os.name == "nt" else "chrome-headless-shell"
    hits = sorted(CHROME_CACHE.glob(f"chrome-headless-shell/*/*/{name}"))
    # Ưu tiên ĐÚNG bản HyperFrames của app ghim: bản Chrome mới hơn (do HyperFrames khác trên máy tải) làm chế độ chụp
    # drawElement hỏng ("DrawElementImage requires the canvas to have the content=drawable attribute") → mọi lần dựng lỗi.
    pin = _pinned_chrome()
    for h in hits:
        if pin and f"-{pin}" in Path(h).parts[-3]:
            return str(h)
    return str(hits[-1]) if hits else None


def _pinned_chrome() -> str | None:
    """Phiên bản chrome-headless-shell mà gói hyperframes đi kèm app ghim (đọc từ dist, lấy bản cao nhất)."""
    import re
    try:
        dist = TOOL_DIR / "node_modules" / "hyperframes" / "dist"
        vs = set()
        for f in dist.glob("*.js"):
            vs |= set(re.findall(r'"(1\d\d\.0\.\d{4}\.\d+)"', f.read_text(errors="ignore")))
        return max(vs, key=lambda v: tuple(map(int, v.split(".")))) if vs else None
    except Exception:
        return None


def browser_wrapper() -> str | None:
    """Chrome render của HyperFrames chạy KHÔNG dùng thiết bị âm thanh thật (--disable-audio-output --mute-audio) và KHÔNG dò proxy
    (--no-proxy-server — render chỉ đọc file cục bộ): loa/tai nghe lỗi → AudioContext lỗi → runtime không 'render-ready';
    VPN/proxy hệ thống (vd Cloudflare WARP) làm Chrome kẹt dò mạng ~8–15 phút mỗi lần mở. Cả hai đã đo trên máy dev.
    (macOS/Linux; Windows dùng trình duyệt mặc định của HyperFrames.)"""
    real = managed_chrome()
    if os.name == "nt" or not real:
        return real
    body = f'#!/bin/sh\nexec "{real}" --disable-audio-output --mute-audio --no-proxy-server "$@"\n'
    if not WRAPPER.exists() or WRAPPER.read_text() != body:
        WRAPPER.write_text(body)
        WRAPPER.chmod(0o755)
    return str(WRAPPER)


def env() -> dict:
    e = _base_env()
    if os.name != "nt" and WRAPPER.parent.exists() and managed_chrome():
        browser_wrapper()                       # viết lại nếu đang trỏ bản Chrome khác (vd bản cũ trỏ Chrome mới hơn bản ghim)
    if WRAPPER.exists() and os.name != "nt":
        e["HYPERFRAMES_BROWSER_PATH"] = str(WRAPPER)
    elif managed_chrome():
        e["HYPERFRAMES_BROWSER_PATH"] = managed_chrome()
    return e


def _base_env() -> dict:
    e = dict(os.environ, HYPERFRAMES_NO_TELEMETRY="1", DO_NOT_TRACK="1", HYPERFRAMES_NO_UPDATE_CHECK="1",
             HYPERFRAMES_SKIP_SKILLS="1", NO_COLOR="1", FORCE_COLOR="0")
    ff = ffmpeg_exe()
    if ff:
        e["HYPERFRAMES_FFMPEG_PATH"] = ff
        fp = shutil.which("ffprobe")
        if fp:
            e["HYPERFRAMES_FFPROBE_PATH"] = fp
    node = node_exe()
    if node:
        e["PATH"] = str(Path(node).parent) + os.pathsep + e.get("PATH", "")
    return e


def installed_version() -> str | None:
    pj = TOOL_DIR / "node_modules" / "hyperframes" / "package.json"
    if not pj.exists():
        return None
    return json.loads(pj.read_text(encoding="utf-8")).get("version")


def install(log=print) -> dict:
    """cài đúng phiên bản ghim (npm ci theo lockfile). Không nâng phiên bản."""
    node = node_exe()
    if not node:
        raise RuntimeError(f"Chưa có Node.js ≥ {NODE_MIN} — cài Node.js (nodejs.org) rồi chạy lại")
    major, v = _node_version(node)
    if major < NODE_MIN:
        raise RuntimeError(f"Node.js {v} quá cũ — HyperFrames cần ≥ {NODE_MIN}")
    npm = npm_cmd(node)
    if not npm:
        raise RuntimeError("Không tìm thấy npm đi kèm Node.js")
    TOOL_DIR.mkdir(parents=True, exist_ok=True)
    for f in ("package.json", "package-lock.json"):
        shutil.copy2(PIN_DIR / f, TOOL_DIR / f)
    log(f"cài HyperFrames {pinned()['hyperframes']} vào {TOOL_DIR}")
    r = subprocess.run([*npm, "ci", "--no-audit", "--no-fund", "--loglevel=error"], cwd=TOOL_DIR, env=env(),
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    if r.returncode:
        raise RuntimeError("npm ci lỗi: " + (r.stderr or r.stdout)[-800:])
    ensure_browser(log)
    return doctor()


def ensure_browser(log=print) -> str | None:
    if not managed_chrome():               # tải bản headless-shell riêng (bỏ qua Chrome hệ thống)
        e = _base_env()
        r = subprocess.run([*cli_cmd(), "browser", "ensure", "--force"], env=e, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=900)
        if r.returncode != 0 or not managed_chrome():
            log("tải trình duyệt render lỗi: " + (r.stdout + r.stderr)[-600:])
            return None
    return browser_wrapper()


def run_cli(args: list[str], cwd: Path | None = None, timeout: float = 600, **kw) -> subprocess.CompletedProcess:
    return subprocess.run([*cli_cmd(), *args], cwd=str(cwd) if cwd else None, env=env(), capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, **kw)


def doctor() -> dict:
    """trạng thái sẵn sàng: {ok, node, hyperframes, pinned, ffmpeg, chrome, problems[]} — chỉ các thành phần BẮT BUỘC."""
    out = {"ok": False, "pinned": pinned(), "tool_dir": str(TOOL_DIR), "problems": []}
    node = node_exe()
    major, v = _node_version(node) if node else (0, "")
    out["node"] = v or None
    if major < NODE_MIN:
        out["problems"].append(f"cần Node.js ≥ {NODE_MIN} (hiện: {v or 'chưa có'})")
    out["hyperframes"] = installed_version()
    if out["hyperframes"] != out["pinned"]["hyperframes"]:
        out["problems"].append(f"HyperFrames chưa cài đúng bản ghim {out['pinned']['hyperframes']} (hiện: {out['hyperframes']}) "
                               "— chạy: python -m thagent.hyper install")
    out["gsap"] = gsap_js().exists()
    if not out["gsap"]:
        out["problems"].append("thiếu GSAP cục bộ (cài lại runtime)")
    out["ffmpeg"] = ffmpeg_exe()
    if not out["ffmpeg"]:
        out["problems"].append("không thấy ffmpeg")
    out["chrome"] = None
    if not out["problems"] and not managed_chrome():
        out["problems"].append("chưa có trình duyệt render riêng của HyperFrames — chạy: python -m thagent.hyper install")
    elif not out["problems"] and os.name != "nt" and not WRAPPER.exists():
        browser_wrapper()
    if not out["problems"]:
        try:
            r = run_cli(["doctor", "--json"], timeout=120)
            d = json.loads(r.stdout[r.stdout.index("{"):])
            for c in d.get("checks", []):
                if c["name"] in ("Chrome", "FFmpeg", "FFprobe", "Node.js"):
                    if c["name"] == "Chrome":
                        out["chrome"] = c.get("detail") if c.get("ok") else None
                    if not c.get("ok"):
                        out["problems"].append(f"{c['name']}: {c.get('detail')} {c.get('hint', '')}".strip())
        except Exception as e:
            out["problems"].append(f"hyperframes doctor lỗi: {e}")
    out["ok"] = not out["problems"]
    return out
