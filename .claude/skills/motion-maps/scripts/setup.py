"""Motion Maps — cài sẵn mọi thứ để skill dùng được ngay trên máy người dùng (gọi lại nhiều lần không sao, phần đã có thì bỏ qua).

    python .claude/skills/motion-maps/scripts/setup.py            # cài / bổ sung phần còn thiếu
    python .claude/skills/motion-maps/scripts/setup.py --check    # chỉ báo trạng thái (JSON), không tải gì
    python .claude/skills/motion-maps/scripts/setup.py --no-selftest  # bỏ bước dựng thử (mặc định: cài xong dựng thử 1 ảnh bản đồ,
                                                                  # lỗi → KHÔNG ghi ready.json — máy này chưa dựng được)

Các bước:
 1. Chép kit Remotion ghim phiên bản (assets/motion_maps/kit, đi kèm bộ cài) → <ROOT>/tools/motion_maps/kit (thư mục ghi được).
 2. Node ≥ 20: dùng Node của app (tools/node, do HyperFrames autoinstall cài) → node hệ thống → thiếu thì gọi app tự cài Node portable.
 3. `npm ci` theo package-lock (giống hệt mọi máy), rồi `remotion browser ensure` (Chrome headless riêng, khớp phiên bản Remotion).
 4. Bản đồ nền: tải ảnh vệ tinh Esri World Imagery cho Việt Nam (z8) + TP.HCM, Hà Nội, Đà Nẵng (z13) vào
    tools/motion_maps/kit/public/plates/<vùng>_<lớp> (vn_base, hcm_wide, hanoi_wide, danang_wide) (kho ô ảnh dùng chung: tools/motion_maps/cache/esri). Ảnh vệ tinh tải về TỪNG MÁY lúc cài
    (không đóng sẵn trong bộ cài: điều khoản Esri không cho phân phối lại ô ảnh). Vector (biên giới VN có Hoàng Sa, Trường Sa; tỉnh / thành)
    đã có sẵn trong assets/geo.
 5. Ghi tools/motion_maps/ready.json — skill đọc file này để biết đã sẵn sàng.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = Path(os.environ.get("CCUT_HOME") or HERE.parents[4]).resolve()
sys.path.insert(0, str(ROOT))
PIN = ROOT / "assets" / "motion_maps" / "kit"            # kit gốc đi kèm bộ cài (chỉ đọc)
TOOL = ROOT / "tools" / "motion_maps"                     # nơi cài (ghi được)
KIT = TOOL / "kit"
CACHE = TOOL / "cache"
READY = TOOL / "ready.json"
BASES = json.loads((ROOT / "assets" / "motion_maps" / "base_maps.json").read_text(encoding="utf-8"))["plates"]
SKIP = {"node_modules", "cache", "out", ".DS_Store", "__pycache__"}


def log(*a):
    print("[motion-maps]", *a, flush=True)


def kit_hash() -> str:
    h = hashlib.sha256()
    for f in sorted(PIN.rglob("*")):
        if f.is_file() and not (set(f.relative_to(PIN).parts) & SKIP):
            h.update(f.relative_to(PIN).as_posix().encode()); h.update(f.read_bytes())
    return h.hexdigest()[:16]


def node_exe() -> str | None:
    try:
        from thagent.hyper.runtime import node_exe as nx
        n = nx()
    except Exception:
        n = shutil.which("node")
    return n


def node_major(n: str) -> int:
    try:
        return int(subprocess.run([n, "-v"], capture_output=True, text=True, timeout=15).stdout.strip().lstrip("v").split(".")[0])
    except Exception:
        return 0


def ensure_node() -> str:
    n = node_exe()
    if n and node_major(n) >= 20:
        return n
    log("chưa có Node ≥ 20 → cài Node portable của app")
    from thagent.hyper.autoinstall import install_node
    return install_node(log=lambda m: log(m))


def npm(n: str) -> list[str]:
    try:
        from thagent.hyper.runtime import npm_cmd
        c = npm_cmd(n)
        if c:
            return c
    except Exception:
        pass
    p = Path(n).resolve().parent
    for js in (p / "node_modules" / "npm" / "bin" / "npm-cli.js", p.parent / "lib" / "node_modules" / "npm" / "bin" / "npm-cli.js"):
        if js.exists():
            return [n, str(js)]
    w = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not w:
        sys.exit("không tìm thấy npm")
    return [w]


def env(n: str) -> dict:
    e = dict(os.environ)
    e["PATH"] = str(Path(n).resolve().parent) + os.pathsep + e.get("PATH", "")
    e.update({"REMOTION_DISABLE_TELEMETRY": "1", "npm_config_fund": "false", "npm_config_audit": "false", "npm_config_update_notifier": "false"})
    return e


def remotion(n: str, *args, cwd: Path = KIT, timeout=1800) -> subprocess.CompletedProcess:
    cli = KIT / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"
    return subprocess.run([n, str(cli), *args], cwd=cwd, env=env(n), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def copy_kit(h: str):
    KIT.mkdir(parents=True, exist_ok=True)
    for f in PIN.rglob("*"):
        rel = f.relative_to(PIN)
        if set(rel.parts) & SKIP:
            continue
        d = KIT / rel
        if f.is_dir():
            d.mkdir(parents=True, exist_ok=True)
        else:
            d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, d)
    (KIT / ".kit_hash").write_text(h)
    # kho ô ảnh dùng chung cho mọi dự án
    CACHE.mkdir(parents=True, exist_ok=True)


def plates_ok() -> list[str]:
    return [b["name"] for b in BASES if (KIT / "public" / "plates" / b["name"] / "meta.json").exists()]


def build_plates():
    sys.path.insert(0, str(KIT / "tools"))
    import plate                                           # kit/tools/plate.py (tải + lưu đệm ô Esri)
    plate.CACHE = CACHE / "esri"
    for b in BASES:
        if (KIT / "public" / "plates" / b["name"] / "meta.json").exists():
            continue
        log("tải bản đồ nền", b["name"], b.get("note", ""))
        for k in range(3):
            try:
                plate.build(b["name"], b["lat"], b["lon"], b["hw_km"], b["hh_km"], b["zoom"]); break
            except Exception as e:                         # mạng chập chờn → thử lại, ô đã tải nằm trong cache
                log("lỗi, thử lại:", e); time.sleep(3 + 5 * k)
        else:
            raise SystemExit(f"không tải được bản đồ nền {b['name']} — kiểm tra mạng rồi chạy lại setup")


def status() -> dict:
    n = node_exe()
    return {"root": str(ROOT), "kit": str(KIT), "kit_current": (KIT / ".kit_hash").exists() and (KIT / ".kit_hash").read_text() == kit_hash(),
            "node": n, "node_major": node_major(n) if n else 0, "node_modules": (KIT / "node_modules" / "remotion").exists(),
            "base_maps": plates_ok(), "base_maps_total": len(BASES), "ready": json.loads(READY.read_text()) if READY.exists() else None}


def selftest(n: str) -> Path:
    """dựng thử 1 khung: bản đồ nền TP.HCM + thẻ kính + ghim → tools/motion_maps/selftest.jpg"""
    sys.path.insert(0, str(KIT / "tools"))
    from mapdata import Frame, plates
    fr = Frame(10.7769, 106.7009)
    (KIT / "src" / "selftest.json").write_text(json.dumps({"plates": plates(fr, ["vn_base", "hcm_wide"]), "pin": fr.loc(10.7769, 106.7009)}))
    out = TOOL / "selftest.jpg"
    r = remotion(n, "still", "SelfTest", str(out), "--frame=45", "--scale=0.5", "--log=error", timeout=600)
    if r.returncode or not out.exists():
        raise SystemExit("dựng thử lỗi:\n" + (r.stderr or r.stdout)[-3000:])
    try:                                                   # bản đồ nền phải lên hình (ảnh tối đen = ô ảnh / WebGL hỏng)
        from PIL import Image, ImageStat
        lum = ImageStat.Stat(Image.open(out).convert("L")).mean[0]
        if lum < 25:
            raise SystemExit(f"dựng thử ra ảnh gần như đen (độ sáng {lum:.0f}) — bản đồ nền không lên: {out}")
    except ImportError:
        pass
    return out


def main():
    if "--check" in sys.argv:
        print(json.dumps(status(), ensure_ascii=False, indent=1)); return
    t0 = time.time()
    h = kit_hash()
    if not ((KIT / ".kit_hash").exists() and (KIT / ".kit_hash").read_text() == h):
        log("chép kit →", KIT); copy_kit(h)
    n = ensure_node()
    log("node", n, "v%d" % node_major(n))
    stamp = KIT / "node_modules" / ".lock_hash"
    lock = hashlib.sha256((KIT / "package-lock.json").read_bytes()).hexdigest()[:16]
    if not (stamp.exists() and stamp.read_text() == lock):
        log("npm ci (Remotion ghim phiên bản)…")
        r = subprocess.run([*npm(n), "ci", "--no-audit", "--no-fund"], cwd=KIT, env=env(n), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
        if r.returncode:
            raise SystemExit("npm ci lỗi:\n" + (r.stderr or r.stdout)[-3000:])
        stamp.write_text(lock)
    log("trình duyệt dựng hình…")
    r = remotion(n, "browser", "ensure")
    if r.returncode:
        raise SystemExit("remotion browser ensure lỗi:\n" + (r.stderr or r.stdout)[-3000:])
    build_plates()
    info = {"kit_hash": h, "node": n, "base_maps": plates_ok(), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if "--no-selftest" not in sys.argv:
        log("dựng thử 1 ảnh bản đồ…")
        info["selftest"] = str(selftest(n))
    READY.write_text(json.dumps(info, ensure_ascii=False, indent=1))
    log("sẵn sàng (%.0fs)" % (time.time() - t0), json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()
