"""Phiên bản skill + sản phẩm trên trang bán / admin — chạy MỖI LẦN phát hành app.

  python packaging/skills.py bump              skill nào đổi (thư mục skill HOẶC mã riêng của skill) → nhảy số phiên bản
                                               (style.json + dòng version: trong SKILL.md), ghi lại dấu vân tay
  python packaging/skills.py check             CI: skill đổi mà chưa nhảy số → lỗi (chặn xuất bộ cài)
  python packaging/skills.py register [--apply]  skill bán chưa có trên máy chủ bản quyền → tạo migration D1
                                               (giá 0 = chưa mở bán, chỉ dùng thử) để chủ app đặt giá / tick Miễn phí ở trang admin;
                                               --apply: chạy `wrangler d1 migrations apply --remote`

Luật số (người dùng chốt 2026-12-11, giống số app): số cuối 0…13, sau x.y.13 là x.(y+1).0.
Skill bán = style.json có "product" (tên trên trang bán). Skill người dùng tự tạo (newskill) không có → không bán.
Mã riêng của skill: style.json "code": [glob…] (đường dẫn tính từ gốc repo) — đổi mã này cũng tính là skill đổi.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILLS = REPO / ".claude" / "skills"
STATE = REPO / "packaging" / "skill_versions.json"
MIGR = REPO / "license-server" / "migrations"
SKIP = {"__pycache__", ".DS_Store", "node_modules"}


def bump_ver(v: str) -> str:
    a, b, c = (list(map(int, re.findall(r"\d+", v))) + [0, 0, 0])[:3]
    return f"{a}.{b}.{c + 1}" if c < 13 else f"{a}.{b + 1}.0"


def _files(slug: str, st: dict) -> list[Path]:
    fs = [p for p in (SKILLS / slug).rglob("*") if p.is_file() and not SKIP & set(p.parts)]
    for g in st.get("code", []):
        fs += [p for p in REPO.glob(g) if p.is_file() and not SKIP & set(p.parts)]
    return sorted(set(fs))


def fingerprint(slug: str, st: dict) -> str:
    """dấu vân tay nội dung skill — bỏ số phiên bản (để nhảy số không tự làm đổi dấu), CRLF → LF (Windows checkout)"""
    h = hashlib.sha256()
    for p in _files(slug, st):
        b = p.read_bytes().replace(b"\r\n", b"\n")
        if p.name == "style.json":
            d = json.loads(b); d.pop("version", None); b = json.dumps(d, sort_keys=True, ensure_ascii=False).encode()
        elif p.name == "SKILL.md":
            b = re.sub(rb"(?m)^version:.*$", b"", b, count=1)
        h.update(p.relative_to(REPO).as_posix().encode() + b"\0" + b + b"\0")
    return h.hexdigest()[:16]


def skills() -> dict[str, dict]:
    return {p.parent.name: json.loads(p.read_text(encoding="utf-8")) for p in sorted(SKILLS.glob("*/style.json"))}


def _load() -> dict:
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}


def _set_version(slug: str, v: str):
    p = SKILLS / slug / "style.json"
    s = p.read_text(encoding="utf-8")
    s2 = re.sub(r'("version"\s*:\s*)"[^"]*"', rf'\g<1>"{v}"', s, count=1)
    if s2 == s and '"version"' not in s:
        d = json.loads(s); d = {"name": d.get("name"), "version": v, **{k: x for k, x in d.items() if k != "name"}}
        s2 = json.dumps(d, ensure_ascii=False, indent=2) + "\n"
    p.write_text(s2, encoding="utf-8")
    md = SKILLS / slug / "SKILL.md"
    t = md.read_text(encoding="utf-8")
    if re.search(r"(?m)^version:", t[:600]):
        t = re.sub(r"(?m)^version:.*$", f"version: {v}", t, count=1)
    else:                                                   # frontmatter chưa có dòng version → thêm sau name:
        t = re.sub(r"(?m)^(name:.*)$", rf"\1\nversion: {v}", t, count=1)
    md.write_text(t, encoding="utf-8")


def bump() -> list[str]:
    state, out = _load(), []
    for slug, st in skills().items():
        fp, cur = fingerprint(slug, st), st.get("version") or "1.0.0"
        old = state.get(slug)
        if old is None:                                     # skill mới: giữ số đang ghi, chỉ ghi dấu
            v = cur; out.append(f"{slug}: skill mới {v}")
        elif old["fp"] != fp:
            v = bump_ver(max(cur, old["version"], key=lambda x: tuple(map(int, re.findall(r"\d+", x)))))
            out.append(f"{slug}: {old['version']} → {v}")
        else:
            v = old["version"]
        if v != cur or not re.search(r"(?m)^version:", (SKILLS / slug / "SKILL.md").read_text(encoding="utf-8")[:600]):
            _set_version(slug, v)
            fp = fingerprint(slug, st)                      # thêm dòng version: vào SKILL.md chưa có → dấu tính lại sau khi ghi số
        state[slug] = {"version": v, "fp": fp}
    for slug in set(state) - set(skills()):
        del state[slug]
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return out


def check() -> list[str]:
    state, bad = _load(), []
    for slug, st in skills().items():
        old = state.get(slug)
        if not old or old["fp"] != fingerprint(slug, st) or old["version"] != st.get("version"):
            bad.append(slug)
    return bad


def _registered() -> set[str]:
    ids = set()
    for f in MIGR.glob("*.sql"):
        ids |= set(re.findall(r"INSERT\s+OR\s+IGNORE\s+INTO\s+products\s*\([^)]*\)\s*VALUES\s*\('([\w-]+)'", f.read_text(encoding="utf-8"), re.I))
        ids |= set(re.findall(r"\('([\w-]+)',\s*'Skill", f.read_text(encoding="utf-8")))
    return ids


def register(apply: bool = False) -> list[str]:
    """skill bán, đã hiện trên app (không hidden), chưa có trong products → migration mới (giá 0, chưa mở bán)."""
    have, new = _registered(), []
    for slug, st in skills().items():
        if st.get("product") and not st.get("hidden") and slug not in have:
            new.append((slug, st["product"]))
    if new:
        n = max([int(f.name[:4]) for f in MIGR.glob("[0-9][0-9][0-9][0-9]_*.sql")] or [0]) + 1
        f = MIGR / f"{n:04d}_skill_{new[0][0].replace('-', '_')}.sql"
        sql = ["-- skill mới lần đầu lên app → hiện trên trang admin. Giá 0 = chưa mở bán (chỉ dùng thử) tới khi chủ app đặt giá hoặc tick Miễn phí."]
        sql += [f"INSERT OR IGNORE INTO products (id, name, price, sort) VALUES ('{s}', '{nm.replace(chr(39), '')}', 0, "
                f"(SELECT COALESCE(MAX(sort), 0) + 1 FROM products WHERE id != 'all'));" for s, nm in new]
        f.write_text("\n".join(sql) + "\n", encoding="utf-8")
    if apply:
        subprocess.run(["npx", "--no-install", "wrangler", "d1", "migrations", "apply", "ccut_license", "--remote"],
                       cwd=REPO / "license-server", check=True, input="y\n", text=True)
    return [f"{s} ({nm})" for s, nm in new]


if __name__ == "__main__":
    cmd = (sys.argv[1:] or ["check"])[0]
    if cmd == "bump":
        print("\n".join(bump()) or "không skill nào đổi")
    elif cmd == "check":
        bad = check()
        if bad:
            sys.exit("SKILL ĐỔI MÀ CHƯA NHẢY SỐ PHIÊN BẢN: " + ", ".join(bad) + " — chạy `python packaging/skills.py bump` rồi commit")
        print("phiên bản skill khớp nội dung")
    elif cmd == "register":
        r = register("--apply" in sys.argv)
        print("đăng sản phẩm mới: " + ", ".join(r) if r else "không có skill bán mới")
    else:
        sys.exit(__doc__)
