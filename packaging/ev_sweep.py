"""Quét cả thư viện Cartoon: mỗi mẫu có bị nhầm với mẫu khác không (luật "đúng mẫu" của thagent.explainer.check).

  python packaging/ev_sweep.py <thư-mục-tạm> [9:16|16:9]

Mỗi mẫu: dựng 10 ảnh demo (mốc 5%, 15%…95%) làm chuẩn + 10 ảnh ở mốc lệch (10%, 20%…100% − 3%) làm "bản dựng giả".
- tự qua: ảnh lệch mốc của chính mẫu đạt style_match ≥ STYLE_MIN (bản dựng trung thành tối thiểu phải qua)
- bị nhầm: ảnh của mẫu KHÁC đạt ≥ STYLE_MIN so với chuẩn của mẫu này (màu không phân biệt được → dựa vào luật giữ mã vẽ)
- mã vẽ: số hàm của demo (< 6 → luật giữ mã vẽ không áp được)
Ghi <thư-mục-tạm>/ev_sweep_<khung>.json và in tóm tắt.
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from thagent import explainer as EX  # noqa: E402


def shots(work: Path, sid: str, aspect: str, tag: str, fr: str) -> list:
    d = work / f"{sid}_{aspect.replace(':', 'x')}_{tag}"
    fs = sorted(d.glob("still_*.jpg"))
    if len(fs) >= 10:
        return fs
    raw = EX._node(["check", str(EX.ENGINE / "styles" / sid / "demo" / "index.html"), str(d), "%" + fr, aspect], timeout=900)
    j = json.loads(raw.strip().splitlines()[-1])
    if j["issues"]:
        (d / "issues.json").write_text(json.dumps(j["issues"], ensure_ascii=False), encoding="utf-8")
    return sorted(d.glob("still_*.jpg"))


def main():
    work = Path(sys.argv[1]).resolve(); work.mkdir(parents=True, exist_ok=True)
    aspect = sys.argv[2] if len(sys.argv) > 2 else "9:16"
    ids = [s["id"] for s in EX.catalog()["styles"]]
    A = ",".join(f"{(i + .5) / 10:.2f}" for i in range(10))
    B = ",".join(f"{min(.97, (i + 1) / 10):.2f}" for i in range(10))

    def one(sid):
        try:
            return sid, shots(work, sid, aspect, "ref", A), shots(work, sid, aspect, "alt", B), None
        except Exception as e:                       # noqa: BLE001
            return sid, [], [], str(e)[-300:]
    with ThreadPoolExecutor(int(os.environ.get("EV_SWEEP_JOBS", "1"))) as ex:
        got = list(ex.map(one, ids))
    ref = {s: r for s, r, _, _ in got if r}
    alt = {s: a for s, _, a, _ in got if a}
    errs = {s: e for s, _, _, e in got if e}
    rows = {}
    for sid in ref:
        own = EX.style_match(alt[sid], ref[sid]) if sid in alt else None
        cross = sorted(((EX.style_match(alt[o], ref[sid]), o) for o in alt if o != sid), reverse=True)
        _, nd = EX.code_keep(sid, "")
        rows[sid] = {"self": round(own, 3) if own is not None else None, "funcs": nd,
                     "confused": [[o, round(v, 3)] for v, o in cross if v >= EX.STYLE_MIN],
                     "max_other": [cross[0][1], round(cross[0][0], 3)] if cross else None}
    out = work / f"ev_sweep_{aspect.replace(':', 'x')}.json"
    out.write_text(json.dumps({"aspect": aspect, "min": EX.STYLE_MIN, "rows": rows, "errors": errs}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    fail_self = [s for s, r in rows.items() if r["self"] is not None and r["self"] < EX.STYLE_MIN]
    conf = [s for s, r in rows.items() if r["confused"]]
    nocode = [s for s, r in rows.items() if r["funcs"] < 6]
    print(f"{len(rows)} mẫu ({aspect}) · lỗi dựng: {len(errs)} · tự KHÔNG qua: {len(fail_self)} · bị nhầm màu với mẫu khác: {len(conf)} · "
          f"ít hàm (<6): {len(nocode)}")
    print("tự không qua:", fail_self)
    print("bị nhầm + ít hàm (không luật nào chặn được):", [s for s in conf if s in nocode])
    print("→", out)


if __name__ == "__main__":
    main()
