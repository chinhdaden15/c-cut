"""Kho HyperFrames (~450 block / component mã nguồn mở) làm NGUỒN MẪU THIẾT KẾ cho cảnh tự thiết kế — mỗi video hình mới,
không ráp lại bộ mẫu quen. Khối gốc vẽ cho khung ngang 1920x1080, chữ tiếng Anh, nền riêng → KHÔNG dùng thẳng; Claude đọc mã rồi
dựng lại thành s.mg("custom") theo look tối, chữ tiếng Việt, khung dọc.

    python -m thagent.hyper blocks <từ khoá tiếng Anh…>   → mẫu hợp (tên, loại, thời lượng, mô tả)
    python -m thagent.hyper blocks --src <tên>            → tải mẫu (bộ nhớ đệm ~/.ccut/hf_blocks, cần mạng lần đầu) + đường dẫn mã
    python -m thagent.hyper blocks --info <tên>           → biến của mẫu
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from .runtime import cli_cmd, env

CACHE = Path.home() / ".ccut" / "hf_blocks"
BRANDS = ("chatgpt", "claude", "slack", "heygen", "apple", "spotify", "netflix", "youtube", "tiktok", "instagram", "bild", "notes-reveal",
          "notification-cascade")                     # mẫu giả giao diện / nhận diện thương hiệu khác — không dùng


def catalog() -> list[dict]:
    f = CACHE / "catalog.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    CACHE.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([*cli_cmd(), "catalog", "--json"], capture_output=True, text=True, env=env(), timeout=180)
    d = json.loads(r.stdout)
    f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return d


def _vars(html: str) -> list[dict]:
    m = re.search(r"data-composition-variables='(.*?)'", html, re.S)
    if not m:
        return []
    try:
        return json.loads(m.group(1))
    except Exception:
        return []


def ensure(name: str) -> dict:
    d = CACHE / name
    html = d / "compositions" / f"{name}.html"
    if not html.exists():
        d.mkdir(parents=True, exist_ok=True)
        r = subprocess.run([*cli_cmd(), "add", name, "--no-clipboard", "--json", "--dir", str(d)], capture_output=True, text=True,
                           env=env(), timeout=180)
        if not html.exists():
            shutil.rmtree(d, ignore_errors=True)
            raise RuntimeError(f"không tải được khối HyperFrames “{name}” (cần mạng): {(r.stdout + r.stderr)[-300:]}")
    src = html.read_text(encoding="utf-8")
    meta = next((i for i in catalog() if i["name"] == name), {})
    dim = meta.get("dimensions") or {}
    m = re.search(r'data-composition-duration="([\d.]+)"', src)
    lic = re.search(r"\b(MIT|Apache[- ]2\.0|CC0|BSD)\b", src[:4000])
    return {"name": name, "html": str(html), "dir": str(d), "w": int(dim.get("width", 1920)), "h": int(dim.get("height", 1080)),
            "dur": float(meta.get("duration") or (m.group(1) if m else 5)), "vars": _vars(src),
            "license": lic.group(1) if lic else "Apache-2.0 (kho HyperFrames)", "title": meta.get("title", name),
            "desc": meta.get("description", "")}


def search(words: list[str], limit: int = 15) -> list[dict]:
    """tìm trong CẢ kho (block + component) — mẫu thiết kế để đọc mã (--src) rồi dựng lại thành s.mg("custom")."""
    ws = [w.lower() for w in words]
    out = []
    for i in catalog():
        if any(b in i["name"] for b in BRANDS):
            continue
        hay = " ".join([i["name"], i.get("title", ""), i.get("description", ""), " ".join(i.get("tags", []))]).lower()
        sc = sum(hay.count(w) for w in ws) if ws else 1
        if sc:
            out.append((sc, i))
    out.sort(key=lambda x: -x[0])
    return [i for _, i in out[:limit]]


def main(argv: list[str]) -> None:
    if argv[:1] == ["--src"] and len(argv) > 1:          # mã nguồn mẫu: đọc rồi DỰNG LẠI thành s.mg("custom") (không chép nguyên)
        m = ensure(argv[1])
        print(m["html"])
        print(f"{m['w']}x{m['h']} · {m['dur']}s · {m['license']} — lấy ý tưởng chuyển động / bố cục, viết lại html/css/js GSAP cho khung "
              "của video, chữ tiếng Việt (font app), màu theo look; giữ dòng ghi bản quyền MIT/Apache của mẫu trong css (comment).")
        return
    if argv[:1] == ["--info"] and len(argv) > 1:
        m = ensure(argv[1])
        print(f"{m['name']} · {m['w']}x{m['h']} · {m['dur']}s · {m['license']}\n{m['desc']}")
        for v in m["vars"]:
            print(f"  {v.get('id')}: {v.get('type')} = {json.dumps(v.get('default'), ensure_ascii=False)[:80]}  — {v.get('label', '')}")
        return
    rs = search(argv)
    if not rs:
        print("không có mẫu hợp — thử từ khoá tiếng Anh khác (chart, title, counter, list, map, reveal, handwritten…)")
    for i in rs:
        print(f"{i['name']:<30} {i.get('type', ''):<9} {float(i.get('duration') or 0):>4.1f}s  {i.get('description', '')[:110]}")
