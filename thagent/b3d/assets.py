"""Kho tài nguyên 3D CC0 (Poly Haven: vân chất liệu, mô hình, bầu trời HDRI) cho style Hoạt hình 3D (Three.js).

Tải theo yêu cầu, lưu một lần ở ~/Library/Application Support/C-Cut/b3d_assets/<loại>/<mã>/ — dùng lại cho mọi video.
Tất cả tài nguyên Poly Haven là CC0 (không cần ghi nguồn, dùng thương mại được).

  python -m thagent.b3d.assets tex rock_wall_08 brown_planks_05
  python -m thagent.b3d.assets model wooden_lantern_01
  python -m thagent.b3d.assets hdri drackenstein_quarry_puresky
  python -m thagent.b3d.assets search lantern
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

API = "https://api.polyhaven.com"
UA = {"User-Agent": "c-cut-asset-fetch"}
ROOT = Path.home() / "Library" / "Application Support" / "C-Cut" / "b3d_assets"
TEX_MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough", "Displacement": "disp"}


def _get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def _save(url: str, out: Path):
    if out.exists() and out.stat().st_size > 0:
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".part")
    tmp.write_bytes(_get(url))
    tmp.replace(out)


def _files(aid: str) -> dict:
    return json.loads(_get(f"{API}/files/{aid}"))


def tex(aid: str, res: str = "1k") -> dict:
    """vân chất liệu → {"diff": path, "nor": path, "rough": path}"""
    d, out = _files(aid), {}
    for key, short in TEX_MAPS.items():
        f = d.get(key, {}).get(res, {}).get("jpg") or d.get(key, {}).get(res, {}).get("png")
        if f and short != "disp":
            p = ROOT / "tex" / aid / f"{short}{Path(f['url']).suffix}"
            _save(f["url"], p)
            out[short] = str(p)
    return out


def model(aid: str, res: str = "1k") -> str:
    """mô hình glTF (kèm vân) → đường dẫn file .gltf"""
    g = _files(aid)["gltf"][res]["gltf"]
    base = ROOT / "model" / aid
    for rel, f in g.get("include", {}).items():
        _save(f["url"], base / rel)
    p = base / Path(g["url"]).name
    _save(g["url"], p)
    return str(p)


def hdri(aid: str, res: str = "1k") -> str:
    f = _files(aid)["hdri"][res]["hdr"]
    p = ROOT / "hdri" / f"{aid}.hdr"
    _save(f["url"], p)
    return str(p)


def search(word: str) -> dict:
    out = {}
    for t in ("textures", "models", "hdris"):
        idx = json.loads(_get(f"{API}/assets?t={t}"))
        out[t] = [k for k, v in idx.items() if word in k or word in " ".join(v.get("tags", [])) or word in " ".join(v.get("categories", []))]
    return out


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__); return
    cmd, ids = a[0], a[1:]
    if cmd == "search":
        print(json.dumps(search(ids[0]), ensure_ascii=False, indent=1)); return
    fn = {"tex": tex, "model": model, "hdri": hdri}[cmd]
    for i in ids:
        print(i, json.dumps(fn(i), ensure_ascii=False))


if __name__ == "__main__":
    main()
