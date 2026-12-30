"""Tạo thư mục dựng Remotion cho một dự án từ kit đã cài (không npm ci lại, không tải lại bản đồ nền).

    python .claude/skills/motion-maps/scripts/new_project.py <pdir>
→ <pdir>/rmap/ : src/, tools/, public/ (fonts, sfx, sfx_soft, ảnh mẫu) chép riêng cho dự án;
  node_modules + public/plates/<bản đồ nền> + cache ô ảnh trỏ (link) về <ROOT>/tools/motion_maps (dùng chung, chỉ đọc).
Chưa cài (thiếu tools/motion_maps/ready.json) → tự chạy setup.py trước.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = Path(os.environ.get("CCUT_HOME") or HERE.parents[4]).resolve()
TOOL = ROOT / "tools" / "motion_maps"
KIT = TOOL / "kit"


def link_dir(src: Path, dst: Path):
    if dst.exists() or dst.is_symlink():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(src, dst, target_is_directory=True)
    except OSError:                                          # Windows không bật Developer Mode → junction
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(dst), str(src)], check=True, capture_output=True)
        else:
            raise


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if not (TOOL / "ready.json").exists():
        subprocess.run([sys.executable, str(HERE.parent / "setup.py")], check=True)
    out = Path(sys.argv[1]).resolve() / "rmap"
    out.mkdir(parents=True, exist_ok=True)
    for name in ("src", "tools"):
        if not (out / name).exists():
            shutil.copytree(KIT / name, out / name, ignore=shutil.ignore_patterns("__pycache__", "selftest.json*"))
    if not (out / "src" / "selftest.json").exists():
        (out / "src" / "selftest.json").write_text('{"plates":[],"pin":[0,0]}')
    mau = out.parent / "kho" / "mau.json"                    # màu chữ tiêu đề của video này (app chọn)
    if mau.exists() or not (out / "src" / "mau.json").exists():
        (out / "src" / "mau.json").write_text(mau.read_text(encoding="utf-8") if mau.exists() else "{}", encoding="utf-8")
    for f in ("package.json", "package-lock.json", "tsconfig.json", "remotion.config.ts"):
        shutil.copy2(KIT / f, out / f)
    (out / "public" / "plates").mkdir(parents=True, exist_ok=True)
    for d in (KIT / "public").iterdir():
        if d.name != "plates" and not (out / "public" / d.name).exists():
            (shutil.copytree if d.is_dir() else shutil.copy2)(d, out / "public" / d.name)
    for d in (KIT / "public" / "plates").iterdir():          # bản đồ nền dùng chung
        link_dir(d, out / "public" / "plates" / d.name)
    link_dir(KIT / "node_modules", out / "node_modules")
    link_dir(TOOL / "cache", out / "cache")                  # plate.py lưu đệm ô ảnh ở <kit>/cache/esri → dùng chung
    print(json.dumps({"rmap": str(out), "base_maps": sorted(p.name for p in (out / "public" / "plates").iterdir())}, ensure_ascii=False))


if __name__ == "__main__":
    main()
