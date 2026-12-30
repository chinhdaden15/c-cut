"""Quét mọi mẫu cảnh qua ĐÚNG bộ kiểm HyperFrames mà app chạy lúc khách xuất phim (lỗi ở đây = khách không xuất được).  python packaging/quet_hf.py <thư mục tạm> <hạt giống> <số bộ>"""
import json, random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
GIAY, MOI = 3.2, 11                              # mỗi cảnh 3,2 giây, 11 cảnh một lần kiểm


def quet(d: Path, seed: int, so: int = 1, canh=None, kho=((1080, 1920), (1920, 1080))):
    """→ (số cảnh, [(cảnh, mã lỗi, chữ, thời điểm)])"""
    import runpy
    from thagent import kho_kieu as K, mg2 as M
    from thagent.hyper import compose as C, runtime as R, spec as S
    canh = canh or runpy.run_path(str(Path(__file__).resolve().parent / "quet_khoi.py"), run_name="quet")["CANH"]
    rnd, cu, n, loi = random.Random(seed), [], 0, []
    for i in range(so):
        b = K._tao(rnd, cu); cu.append(b)
        for W, H in kho:
            for lo in range(0, len(canh), MOI):
                ds = canh[lo:lo + MOI]
                lay = [dict(M.layer(K.gan(dict(json.loads(json.dumps(sc)), id=f"d{lo + k}"), b, lo + k), W, H, GIAY), id=f"l{k}", start=0, duration=GIAY) for k, sc in enumerate(ds)]
                p = C.build(S.normalize({"job_id": f"q{i}-{W}-{lo}", "width": W, "height": H, "fps": 30, "duration": round(GIAY * len(ds), 2), "background": "#223",
                                         "scenes": [{"start": round(GIAY * k, 2), "duration": GIAY, "layers": [x]} for k, x in enumerate(lay)]}), Path(d) / f"q{i}_{W}_{lo}")
                p = Path(p); p = p if p.is_dir() else p.parent
                r = R.run_cli(["check", "--json", "--no-contrast", "--samples", str(4 * len(ds)), "."], cwd=p, timeout=900)
                o = json.loads(r.stdout[r.stdout.index("{"):])
                n += len(ds)

                def tim(x):
                    if isinstance(x, dict):
                        if x.get("severity") == "error":
                            t = float(x.get("time") or 0); k = min(len(ds) - 1, int(t / GIAY))
                            loi.append((f"{ds[k]['kind']}#{lo + k} {W}x{H} chu={b['chu']} xep={b['xep']}", x.get("code"), str(x.get("text") or x.get("message"))[:60], round(t - k * GIAY, 2)))
                        for v in x.values(): tim(v)
                    elif isinstance(x, list):
                        for v in x: tim(v)
                tim(o)
    return n, loi


if __name__ == "__main__":
    n, loi = quet(Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]))
    print(f"kiểm {n} cảnh, {len(loi)} lỗi"); [print(*x, sep=" | ") for x in loi]
