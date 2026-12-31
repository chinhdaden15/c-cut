"""Kiểm thử ĐẦU-CUỐI mọi skill của C-Cut (chạy thật, không giả lập) — dev (.venv/bin/python) hoặc bản đóng gói (ccut-py).

  python packaging/e2e.py [thư_mục_làm_việc] [--only th,v2m,review,hyper,common] [--no-hyper]

Dữ liệu thử: packaging/fixtures (Pexels + giọng đọc máy). Không cần đăng nhập Claude (planner heuristic, không gọi LLM).
CCUT_ASR_MODEL (vd "small") rút ngắn chép lời trên CI. Kết quả: in từng mục PASS/FAIL + e2e_report.json; thoát ≠ 0 nếu có FAIL.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures"
REPO = HERE.parent
try:                                   # bản đóng gói (ccut-py): dùng thagent ĐÃ BIÊN DỊCH, không lấy mã nguồn trong repo
    import thagent  # noqa: F401
except ImportError:
    sys.path.insert(0, str(REPO))
os.environ.pop("ANTHROPIC_API_KEY", None)

args = sys.argv[1:]
ONLY = None
if "--only" in args:
    i = args.index("--only"); ONLY = set(args[i + 1].split(",")); del args[i:i + 2]
NO_HYPER = "--no-hyper" in args
args = [a for a in args if a != "--no-hyper"]
WORK = Path(args[0]).resolve() if args else Path(tempfile.mkdtemp(prefix="ccut_e2e_"))
WORK.mkdir(parents=True, exist_ok=True)
os.environ["CCUT_PROJECTS"] = str(WORK / "projects")
(WORK / "projects").mkdir(exist_ok=True)
os.environ["CCUT_LICENSE_STORE"] = str(WORK / "license.json")      # bản quyền thử của bộ kiểm — không đụng dữ liệu thật
os.environ["CCUT_LICENSE_URL"] = "http://127.0.0.1:9"              # không gọi máy chủ thật (cổng đóng)
os.environ["CCUT_MOTION_HIST"] = str(WORK / "motion_hist.json")     # lịch sử mẫu hình của bộ kiểm — không đụng video thật
os.environ["CCUT_KIEU_HIST"] = str(WORK / "kieu_hist.json")       # sổ bộ kiểu của bộ kiểm — không đụng sổ của người dùng


def _signing_seed() -> bytes | None:
    """khoá ký bản quyền (CI: bí mật CCUT_TEST_SIGNING_KEY; máy chủ app: ~/.ccut-license/keys.json) → 32 byte seed."""
    import base64
    k = os.environ.get("CCUT_TEST_SIGNING_KEY")
    f = Path.home() / ".ccut-license" / "keys.json"
    if not k and f.exists():
        k = json.loads(f.read_text())["SIGNING_KEY"]
    return base64.b64decode(k)[-32:] if k else None


def _test_token(seed: bytes, product: str, device: str) -> str:
    import base64
    from thagent import license as L
    body = json.dumps({"v": 1, "t": "lic", "key": "CC-E2E00-TEST0-" + product[:5].upper().ljust(5, "0"), "product": product,
                       "device": device, "iat": int(time.time())}).encode()
    b = lambda x: base64.urlsafe_b64encode(x).decode().rstrip("=")
    return f"{b(body)}.{b(L._sign(seed, body))}"

RESULTS: list[dict] = []
CTX: dict = {}


def run(mod: str, *a, timeout=1800, ok_codes=(0,)) -> str:
    """lệnh `python -m mod …` như agent/app gọi (frozen: ccut-py -m)."""
    cmd = [sys.executable, "-m", mod, *map(str, a)]
    r = subprocess.run(cmd, cwd=str(REPO), capture_output=True, timeout=timeout, env=dict(os.environ))
    out = (r.stdout or b"").decode("utf-8", "replace") + (r.stderr or b"").decode("utf-8", "replace")
    if r.returncode not in ok_codes:
        raise AssertionError(f"{mod} {' '.join(map(str, a))} → mã {r.returncode}\n{out[-2500:]}")
    return out


def probe(p) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate,pix_fmt:format=duration",
                        "-of", "json", str(p)], capture_output=True)
    d = json.loads(r.stdout.decode("utf-8", "replace") or "{}")
    v = next((s for s in d.get("streams", []) if s["codec_type"] == "video"), {})
    a = any(s["codec_type"] == "audio" for s in d.get("streams", []))
    n, _, dn = (v.get("r_frame_rate") or "0/1").partition("/")
    return {"w": v.get("width"), "h": v.get("height"), "fps": round(float(n) / float(dn or 1), 2), "pix": v.get("pix_fmt"),
            "dur": float(d.get("format", {}).get("duration", 0) or 0), "audio": a}


def expect_video(p, w, h, dur=None, audio=True, tol=0.25):
    p = Path(p)
    assert p.exists() and p.stat().st_size > 1000, f"không có file xuất {p}"
    q = probe(p)
    assert (q["w"], q["h"]) == (w, h), f"{p.name}: kích thước {q['w']}x{q['h']} ≠ {w}x{h}"
    assert abs(q["fps"] - 30) < 0.05, f"{p.name}: fps {q['fps']}"
    if dur is not None:
        assert abs(q["dur"] - dur) <= tol, f"{p.name}: thời lượng {q['dur']:.2f} ≠ {dur:.2f}"
    if audio:
        assert q["audio"], f"{p.name}: không có tiếng"
    return q


def case(group: str, name: str):
    def deco(fn):
        def wrapped():
            if ONLY and group not in ONLY:
                return
            t0 = time.time()
            try:
                info = fn()
                RESULTS.append({"group": group, "case": name, "ok": True, "s": round(time.time() - t0, 1), "info": info})
                print(f"PASS  [{group}] {name} ({time.time() - t0:.1f}s){' — ' + str(info)[:160] if info else ''}", flush=True)
            except Exception as e:
                RESULTS.append({"group": group, "case": name, "ok": False, "s": round(time.time() - t0, 1),
                                "error": f"{type(e).__name__}: {e}"[:3000], "trace": traceback.format_exc()[-3000:]})
                print(f"FAIL  [{group}] {name} ({time.time() - t0:.1f}s)\n      {type(e).__name__}: {str(e)[:1500]}", flush=True)
        wrapped.__name__ = fn.__name__
        CASES.append(wrapped)
        return wrapped
    return deco


CASES: list = []


def hyper_ready() -> bool:
    if NO_HYPER:
        return False
    if "hyper" not in CTX:
        from thagent.hyper.runtime import doctor
        CTX["hyper"] = doctor()
    return bool(CTX["hyper"].get("ok"))


# ===================== chung =====================
@case("common", "nạp mọi mô-đun thagent")
def _imports():
    import importlib
    import pkgutil
    import thagent
    bad, n = [], 0
    for m in pkgutil.walk_packages(thagent.__path__, "thagent."):
        if m.name.endswith("__main__") or m.name in ("thagent.app_main", "thagent.server"):
            continue
        try:
            importlib.import_module(m.name); n += 1
        except Exception as e:
            bad.append(f"{m.name}: {e}")
    assert not bad, "; ".join(bad)
    return f"{n} mô-đun"


@case("common", "lệnh CLI in hướng dẫn (tools, v2m, review, hyper, capabilities, newskill)")
def _clis():
    for mod, key in (("thagent.tools", "thagent.tools where"), ("thagent.v2m", "Voice to Motion"), ("thagent.review", "Review Editor"),
                     ("thagent.hyper", "HyperFrames"), ("thagent.newskill", "newskill")):
        out = run(mod, ok_codes=(0, 1))
        assert key in out, f"{mod}: không thấy '{key}' trong hướng dẫn"
    out = run("thagent.capabilities")
    d, _ = json.JSONDecoder().raw_decode(out[out.index("{"):])
    for s in ("talking-head-style", "voice-to-motion", "review-editor"):
        assert "hyperframes" in d["skills"][s]["tools"], f"{s} không nhận công cụ chung"
    return "6 lệnh"


@case("common", "prompt agent mọi style có khối công cụ dùng chung; skill mới dùng prompt chung")
def _prompts():
    from thagent.agent import system_prompt
    for st in ("talking-head-style", "voice-to-motion", "review-editor"):
        p = system_prompt(st, "x", str(WORK))
        assert "CÔNG CỤ DỰNG DÙNG CHUNG" in p and "{" not in p.split("CÔNG CỤ")[0][-5:], st
    from thagent import newskill
    from thagent.paths import ROOT
    slug = "e2e-probe"
    d = ROOT / ".claude" / "skills" / slug
    shutil.rmtree(d, ignore_errors=True)
    try:
        newskill.create(slug, "E2E Probe", "skill thử tạm của bộ kiểm")
        p = system_prompt(slug, "x", str(WORK))
        assert "SKILL.md" in p and slug in p and "HyperFrames" in p, "skill mới không nhận prompt chung / công cụ"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return "3 style + skill mới"


@case("common", "tài liệu lời dặn Claude nhắc tới đều có trong bản cài (không trỏ vào mã nguồn đã biên dịch)")
def _prompt_docs():
    import re
    from thagent.agent import system_prompt
    from thagent.paths import ROOT
    from thagent import schemadocs
    texts = [system_prompt(st, "x", str(WORK)) for st in ("talking-head-style", "voice-to-motion", "review-editor")]
    texts += [f.read_text(encoding="utf-8") for f in (ROOT / ".claude" / "shared").glob("*.md")]
    texts.append(schemadocs.text("edl.md"))
    bad = sorted({m for t in texts for m in re.findall(r"(?:docstring|schema (?:ở|trong))[^\n]{0,40}thagent/[\w/]+\.py", t)})
    assert not bad, f"lời dặn trỏ vào mã nguồn (bản cài không đọc được): {bad}"
    refs = sorted({m for t in texts for m in re.findall(r"\.claude/shared/[\w/.-]+\.md", t)})
    miss = [r for r in refs if not (ROOT / r).is_file()]
    assert refs and not miss, f"thiếu tài liệu: {miss}"
    assert '"segments"' in schemadocs.text("edl.md") and '"segments"' in schemadocs.text("review-edit.md")
    return f"{len(refs)} tài liệu"


@case("common", "Text to Video: kịch bản kèm ghi chú / mốc giờ / link nguồn → chỉ đọc lời (không đọc thành tiếng phần thừa)")
def _t2v_spoken():
    from thagent import t2v as T
    raw = ("*Ở đây, tôi hiểu “đồng ngoại tài chính” là ngoại tệ.*\n\n**0–8 giây · Mở đầu**  \n*Hình ảnh gợi ý: Căn hộ, bảng tỷ giá.*\n\n"
           "“Đồng đô la tăng giá thì người mua nhà có bị ảnh hưởng không? Có thể.”\n\n**8–24 giây · Thân**  \n"
           "“Khi một đô la đổi được nhiều tiền Việt hơn, hàng nhập khẩu có thể đắt lên.” [BIS](https://www.bis.org/x)\n"
           "Nguồn: https://imf.org/abc")
    sp = T.spoken(raw)
    bad = [x for x in ("http", "bis.org", "giây", "Hình ảnh", "*", "đồng ngoại", "Nguồn", "[") if x in sp]
    assert not bad, f"còn phần không đọc: {bad} → {sp!r}"
    assert sp.startswith("Đồng đô la tăng giá") and "hàng nhập khẩu có thể đắt lên." in sp, sp
    plain = "Mỗi ngày một ly cà phê ba mươi lăm nghìn, nghe thì nhỏ. Anh ấy nói “tôi làm được” rồi đi."
    assert T.spoken(plain) == plain, T.spoken(plain)
    assert T.spoken("**Hook:** Bạn có biết điều này?") == "Bạn có biết điều này?"
    return f"{len(sp.split())} từ lời đọc"


@case("common", "lời đọc: chữ IN HOA tiếng Việt đọc như chữ thường (không đánh vần “NGHE” thành “en gờ hát e”), chữ viết tắt thật vẫn đánh vần")
def _vi_caps():
    from thagent.vi_norm import tts_text
    cases = {"NGHE NÓI đây là máy MẠNH NHẤT": "nghe nói đây là máy mạnh nhất", "CHO TÔI HỎI, TIN NÓNG": "cho tôi hỏi, tin nóng",
             "BAN NGÀY": "ban ngày", "NGƯỜI TRONG NGHỀ": "người trong nghề",
             "VAT GDP USD": "vê a tê gờ đê pê u ét đê", "AI và ai": "a i và ai", "BĐS TP.HCM": "bất động sản thành phố hồ chí minh"}
    bad = {k: tts_text(k) for k, v in cases.items() if tts_text(k) != v}
    assert not bad, f"đọc sai: {bad}"
    return f"{len(cases)} câu"


@case("common", "chữ không giật: phụ đề Talking Head đứng yên khi thêm từ, nói nhanh không nháy cụm; khuôn Motion Maps không phóng to thu nhỏ chữ, không cắt loé")
def _chu_yen():
    import re
    from thagent import captions_th as CAP
    full = "Phụ đề này *đứng yên* từ đầu"
    ws = full.split(); truoc = None
    for n in range(1, len(ws) + 1):
        a = CAP.sprite(" ".join(ws[:n]), True, 99, full)[..., 0] > 0.9
        assert truoc is None or (a.shape == truoc.shape and a[truoc].all() and a.sum() > truoc.sum()), f"dòng phụ đề xê dịch khi thêm từ thứ {n}"
        truoc = a
    # nói rất nhanh: cụm 2 từ dưới 0,8 giây phải được nhập lại
    tu = [(i * 6, i * 6 + 5, w) for i, w in enumerate("ta nói nhanh quá thì chữ cũng không được nháy liên tục".split())]
    cks = [[[x] for x in tu[i:i + 2]] for i in range(0, len(tu), 2)]
    sau, _ = CAP._nhap_ngan(cks, None, 30, 22)
    assert len(sau) < len(cks) and [x[2] for c in sau for w in c for x in w] == [x[2] for x in tu], f"nhập cụm sai: {sau}"
    src = REPO / "assets" / "motion_maps" / "kit" / "src"
    for f in [*src.glob("*.tsx"), *(src / "kit").glob("*.tsx"), *(src / "site3d").glob("*.tsx")]:
        x = f.read_text(encoding="utf-8")
        nay = [b for b in re.findall(r"Easing\.bezier\(([^)]*)\)", x) if any(float(v) > 1 for v in b.split(",")[1::2])]
        assert not nay, f"{f.name}: đường chuyển động nảy quá đích {nay}"
        assert not re.search(r"<Sweep|scale\(\$\{1\.\d+ - 0\.\d+ \* (p2|k)\}", x), f"{f.name}: còn vệt loé / chữ phóng to thu nhỏ"
    assert "<NenMap" in (src / "DuAn.tsx").read_text(encoding="utf-8")
    # phụ đề dẫn và chữ nhấn cùng hiện: hai dòng không đè nhau, cả khung ngang lẫn dọc (khung ngang từng đè)
    import numpy as np
    from thagent import render as R, schema as SC
    for W, H in ((1920, 1080), (1080, 1920)):
        R.use_frame(W, H, True)
        g = SC.TextGroup.model_validate({"id": f"g{W}", "start": 15, "end": 65, "zone": "chest", "spans": [
            {"text": "I launched my", "size": 130, "delay_frames": 3, "style": "neon"}, {"text": "brand design", "size": 130, "delay_frames": 20, "style": "neon"}]})
        cp = [(0, 32, "Two years ago")]
        pos = {g.id: (W / 2, H * 0.6)}
        neo = [{"face_bottom": 0.46, "face_h": 0.28}] * 80
        cur, sh = R.caption_with(cp, [g], pos, 28, neo, H, W, (1.0, 0.5, 0.4), False, [g])
        A = np.zeros((H, W, 4), np.float32); B = A.copy()
        CAP.draw_at(A, cur); R.draw_group(B, g, 28, pos[g.id][0], pos[g.id][1] + sh.get(g.id, 0))
        de = int(((A[..., 3] > 0.6) & (B[..., 3] > 0.6)).sum())
        assert A.any() and B.any() and de < 150, f"phụ đề đè chữ nhấn ở khung {W}x{H}: {de} điểm ảnh"
    return f"{len(ws)} bước thêm từ · {len(cks)} → {len(sau)} cụm"


@case("common", "Dấu tiếng Việt (ngã, hỏi, sắc, huyền, nặng) không bị cắt: chữ vẽ sẵn, cảnh motion graphic ngang + dọc, cảnh Claude tự viết")
def _dau_tieng_viet():
    import html as HT
    import random
    import re
    import numpy as np
    from thagent import kho_kieu as K, mg2 as M, neon as N, soat_khoi as SKK
    from thagent.hyper import compose as C, runtime as R
    for role in ("display", "script", "display_bold", "body"):      # chữ vẽ sẵn (Talking Head): mực không chạm mép ảnh
        m = N._mask("ẪẲỲỸ ậệộựỵ", role, 90)
        assert max(m[0].max(), m[-1].max()) < 0.02 and np.count_nonzero(m.max(1) > 0.1) > 90, f"{role}: dấu chạm mép ảnh chữ"
    assert "padding-top" in C.chua_dau(".x{background:red;-webkit-background-clip:text;color:transparent}"), "cảnh tự viết không được chừa chỗ cho dấu"
    try:
        chrome = R.managed_chrome()
    except Exception:
        chrome = None
    if not chrome or not Path(str(chrome)).exists():
        assert NO_HYPER, "không có trình duyệt dựng hình để đo dấu"
        return "chỉ kiểm chữ vẽ sẵn (không có trình duyệt)"
    do = (SKK.ROOT / "assets" / "kiem" / "do_dau.js").read_text(encoding="utf-8")
    do = do[do.index("()=>"):].strip()
    canh = [dict(kind="m_title", lead="Đẫy gỗ kỹ", word="Bẫy cổ tự", sub="chẳng phải ngẫu nhiên"), dict(kind="m_title", lead="gỗ kỹ", word="Mỹ vị Ẩm thực đậm Ngọt lịm"),
            dict(kind="m_words", lines=[dict(text="Ẩm thực đẫm vị", at=.2, hl="đẫm")]),
            dict(kind="m_compare", title="Trước và sẽ ngẫm", a=dict(label="Cũ kỹ", value="Bẫy lỗ", sub="gỗ mục"), b=dict(label="Đỗ Mỹ", value="Mỹ vị", sub="đẫm vị"), at=[.3, .9]),
            dict(kind="m_number", title="từ mỗi ngõ", value_to=5500, unit="tỷ", sub="chỉ sẵn ngõ nhỏ", hit_at=1.6),
            dict(kind="m_steps", title="Kỹ nghệ Ẩm thực", items=["Gỗ kỹ lưỡng", "Ẩm Ỷ lại", "Tự ngẫm"], at=[.6, 1.3, 2.0]),
            dict(kind="m_portrait", people=[dict(name="Đỗ Mỹ Ẩn", role="kỹ sư gỗ", year="1990", at=.3)], word="Kỹ nghệ", lead="gỗ"),
            dict(kind="pip_cards", pip="portrait", corner="tr", side=dict(kick="Kỹ nghệ Ẩm", lead="ngẫm kỹ", name="Mỹ vị Cổ tự"),
                 cards=[dict(title="Kỹ nghệ Ẩm", icon="chart", at=.8), dict(title="Gỗ Mỹ tự ngẫm", icon="star", at=1.5, hot=True)]),
            dict(kind="m_chart", title="Kỹ nghệ Ẩm", label="mỗi quý", sub="gỗ Mỹ", value_from=10, value_to=70, hit_at=1.6),
            dict(kind="checklist", title="Kỹ nghệ Ẩm", items=["Gỗ Mỹ", "Ẩm thực"], style="classic", at=[.4, 1]),
            dict(kind="custom", css=".tw{font:900 160px/1 Anton;background:linear-gradient(#fff,#f80);-webkit-background-clip:text;color:transparent;position:absolute;left:200px;top:300px}",
                 html="<div class=tw>BẪY CỔ TỰ</div>", js=""),
            # Claude tự đặt lề (30/12: "DỄ CHỊU", "RỦ BẠN" mất dấu trong phim thật) — khung dọc canh giữa, chiều cao cứng, chữ con to hơn
            dict(kind="custom", css=".wr{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center}.bg1{font-family:Anton;text-transform:uppercase;font-size:150px;line-height:1.3;"
                 "padding-top:0;margin-top:16px;background:linear-gradient(180deg,#fff 25%,#87AB59);-webkit-background-clip:text;background-clip:text;color:transparent}.bg2{height:160px;line-height:1;margin:0}.bg3{font-size:40px}.bg3 b{font-size:150px}",
                 html="<div class=wr><div class=bg1>dễ chịu</div><div class='bg1 bg2'>Rủ bạn</div><div class='bg1 bg3'><b>Bẫy cổ tự</b></div></div>", js="")]
    d = WORK / "dau"; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    rnd = random.Random(5); cu = []; k = 0; fr = ""
    for bo in [None] + [K._tao(rnd, cu) for _ in range(5)]:
        for W, H in ((1920, 1080), (1080, 1920)):
            for ci, sc in enumerate(canh if bo is None else canh[:9]):
                sc = dict(json.loads(json.dumps(sc)), id=f"d{k}")
                sc = K.gan(sc, bo, ci) if bo else sc
                p = C.build({"job_id": f"x{k}", "width": W, "height": H, "fps": 30, "duration": 6.0, "background": "#223",
                             "scenes": [{"start": 0, "duration": 6.0, "layers": [M.layer(sc, W, H, 6.0)]}]}, d / f"p{k}")
                g = '<script src="assets/gsap.min.js"></script>'
                h = p.read_text(encoding="utf-8").replace(g, "<script>window.__timelines={}</script>" + g)
                p.write_text(h.replace("</body>", "<script>document.fonts.ready.then(()=>{for(const t of Object.values(window.__timelines)){t.pause();t.seek(5.2,false)}"
                             "document.querySelectorAll('.clip').forEach(e=>e.style.visibility='visible');"
                             f"setTimeout(()=>parent.postMessage({{k:{k},r:({do})()}},'*'),400)}})</script></body>"), encoding="utf-8")
                fr += f'<iframe src="p{k}/index.html" data-n="{sc["kind"]} {W}x{H}" style="border:0;width:{W}px;height:{H}px"></iframe>'; k += 1
    (d / "all.html").write_text("<meta charset=utf-8><pre id=o></pre>" + fr + "<script>const O={};addEventListener('message',e=>{O[e.data.k]=[document.querySelectorAll('iframe')"
                                "[e.data.k].dataset.n,e.data.r];document.getElementById('o').textContent='@@'+JSON.stringify(O)+'@@'})</script>", encoding="utf-8")
    r = subprocess.run([str(chrome), "--headless", f"--user-data-dir={d / 'prof'}", "--no-sandbox", "--allow-file-access-from-files", "--virtual-time-budget=15000",
                        "--dump-dom", (d / "all.html").as_uri()], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    m = re.search("@@(.*?)@@", r.stdout, re.S)
    assert m, "trình duyệt không trả kết quả đo dấu: " + r.stderr[-300:]
    o = json.loads(HT.unescape(m.group(1)))
    assert len(o) == k, f"chỉ đo được {len(o)}/{k} cảnh"
    xen = [f"{ten}: “{x[0]}” chữ {x[1]} mất {max(x[2], x[3]):.0%} ({x[4]})" for ten, l in o.values() for x in l]
    assert not xen, f"{len(xen)} chữ bị cắt dấu — " + " · ".join(xen[:5])
    return f"{k} cảnh, không chữ nào mất dấu"


@case("common", "khối không đè, không dính nhau (mọi skill): bộ đo bắt được lỗi cố tình; cảnh dựng sẵn × bộ kiểu × hai khổ sạch; khuôn Motion Maps cùng bộ đo")
def _khoi_ho():
    import runpy
    from thagent import soat_khoi as SK
    d = WORK / "khoi_ho"
    the = '<div style="position:absolute;left:{}px;top:{}px;width:400px;height:200px;border-radius:20px;background:#c22;color:#fff">{}</div>'
    chu = '<div style="position:absolute;left:200px;top:{}px;font:800 90px sans-serif;color:#fff;white-space:nowrap">{}</div>'
    sp = lambda h: {"width": 1080, "height": 1920, "fps": 30, "duration": 4.0, "background": "transparent",
                    "scenes": [{"start": 0, "duration": 4.0, "layers": [{"id": "a", "type": "html", "html": h, "css": "", "js": "", "start": 0, "duration": 4.0, "x": 0, "y": 0, "anchor": "top-left", "w": 1080, "h": 1920}]}]}
    r = SK.kiem([("đè", sp(the.format(100, 300, "A") + the.format(400, 400, "B")), SK.moc(4)), ("dính", sp(the.format(100, 300, "A") + the.format(100, 500, "B")), SK.moc(4)),
                 ("hở", sp(the.format(100, 300, "A") + the.format(100, 520, "B")), SK.moc(4)),
                 ("chữ", sp(chu.format(300, "ĐỘI NGŨ") + chu.format(340, "Đỗ Mỹ Ẩn")), SK.moc(4)), ("chữ hở", sp(chu.format(300, "ĐỘI NGŨ") + chu.format(430, "Đỗ Mỹ Ẩn")), SK.moc(4)),
                 ("mờ sau", sp(f'<div style="opacity:.4">{the.format(100, 300, "A")}</div>' + the.format(400, 400, "B")), SK.moc(4))], d / "tam")
    assert [(lv, m.split(":")[0]) for lv, m in r] == [("error", "đè"), ("warn", "dính"), ("error", "chữ")], f"bộ đo khối đo sai: {r}"
    gon = SK.kiem([("rút gọn", {"job_id": "g", "width": 1080, "height": 1920, "fps": 30, "duration": 4, "output": {"path": str(d / "g.mov"), "format": "mov"},
                                "layers": [{"type": "html", "start": 0, "duration": 4, "x": 540, "y": 960, "w": 1080, "h": 1920, "html": the.format(100, 300, "A") + the.format(400, 400, "B")}]}, SK.moc(4)),
                   ("hỏng", {"width": 1080, "height": 1920, "duration": 4, "layers": 5}, SK.moc(4))], d / "tam2")          # dạng các skill thật gửi vào; cảnh không mở được phải báo
    assert any(lv == "error" and m.startswith("rút gọn") for lv, m in gon) and any(lv == "warn" and "hỏng" in m and "chưa đo" in m for lv, m in gon), f"bỏ sót cảnh thật: {gon}"
    cat = SK.kiem([("cắt", sp(chu.format(-60, "PHÒNG KHÁCH")), SK.moc(4)), ("vừa", sp(chu.format(40, "PHÒNG KHÁCH")), SK.moc(4))], d / "tam3")
    assert [(lv, m.split(":")[0]) for lv, m in cat] == [("error", "cắt")], f"chữ bị mép khung cắt mà không báo: {cat}"
    an = '<div id="z" style="position:absolute;left:200px;top:600px;font:800 90px sans-serif;color:#fff;{}">PHÒNG KHÁCH</div>'
    tr = SK.kiem([("trống", sp(an.format("visibility:hidden")), SK.moc(4, dau=True)), ("có chữ", sp(an.format("")), SK.moc(4, dau=True))], d / "tam4")
    assert [(lv, m.split(":")[0]) for lv, m in tr] == [("error", "trống")], f"đo sai cảnh trống lúc đầu: {tr}"
    Q = runpy.run_path(str(Path(__file__).resolve().parent / "quet_khoi.py"), run_name="quet")
    n, o, hong = Q["quet"](d / "quet", int(time.time()) % 9973, 1)
    assert not hong and len(o) == n, f"đo được {len(o)}/{n} cảnh; không dựng: {dict(hong)}"
    xau = [(t, x) for t, l in o.values() for x in l]
    assert not xau, f"khối đè / dính nhau: {xau[:4]}"
    js = lambda s: s[s.index("()=>"):].split("\nreturn out}")[0].strip()
    assert js((Path(SK.ROOT) / "assets/motion_maps/kit/src/kit/soat.tsx").read_text(encoding="utf-8").replace("export const SoatKhoi: React.FC = () =>", "")) == js(SK.JS.read_text(encoding="utf-8")), "bộ đo trong khuôn Motion Maps cũ hơn"
    mm = (Path(SK.ROOT) / "assets/motion_maps/kit/src/kit/soat.tsx").read_text(encoding="utf-8")
    assert SK.ham_dau() in mm, "bộ đo dấu trong khuôn Motion Maps cũ hơn"
    # lớp Claude viết thẳng (không qua mẫu): app tự nới hộp chữ; khung cắt thấp hơn dấu thì phải báo
    to = '<div style="position:absolute;left:200px;top:400px;{}"><div style="font:400 150px/1.1 Anton;padding:0;margin:0;background:linear-gradient(#fff,#5FE0A0);-webkit-background-clip:text;background-clip:text;color:transparent">BẪY CỔ TỰ</div></div>'
    dau = SK.kiem([("nới", sp(to.format("")), SK.moc(4)), ("cắt", sp(to.format("overflow:hidden;height:150px")), SK.moc(4))], d / "tam5")
    assert {m.split(":")[0] for lv, m in dau if lv == "error" and "mất dấu" in m} == {"cắt"}, f"đo sai dấu ở lớp viết thẳng: {dau}"


@case("common", "Review: bước kiểm phim vừa xuất chạy trọn, bắt được hai thẻ đè nhau")
def _review_kiem_phim():
    from thagent.review import render as RR
    d = WORK / "rv_kiem"; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    (d / "review").mkdir(); (d / "review" / "inventory.json").write_text(json.dumps({"media": []}), encoding="utf-8")
    f = d / "a.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=2", "-f", "lavfi", "-i", "sine=f=300:d=2", "-pix_fmt", "yuv420p", "-shortest", str(f)], check=True)
    the = lambda i, y: {"kind": "shape", "id": i, "op": 1.0, "dac": True, "box": (200, y, 800, y + 300)}
    chu = {"kind": "text", "id": "c", "op": 1.0, "px": 60, "text": "PHÒNG KHÁCH", "box": (200, 1200, 700, 1280), "contrast": 9.0}
    ed = {"fps": 30, "subtitles": False, "segments": [{"id": "s1", "src": "a", "in": 0.0, "out": 2.0, "role": "broll"}]}
    from thagent import kho_kieu as KK
    moi, cu = d / "moi", d / "cu"                              # dự án mới có bộ kiểu; dự án cũ (đã xuất, chưa có bộ kiểu) giữ nguyên, không bị bắt lỗi mới
    for x in (moi, cu):
        shutil.copytree(d / "review", x / "review")
    KK.chon(moi, "", "review")
    (cu / "review" / "versions").mkdir(); (cu / "review" / "versions" / "v1.mp4").write_bytes(b"x")
    ra = RR.check_output(f, ed, "9x16", [(t, [the("a", 300), the("b", 500), chu], None) for t in (.2, .4, .6)], pdir=cu)
    assert not any("đè" in m for m in ra["errors"]), f"dự án cũ bị bắt lỗi mới: {ra}"
    for pdir in (None, moi):
        ra = RR.check_output(f, ed, "9x16", [(t, [the("a", 300), the("b", 700), chu], None) for t in (.2, .4, .6)], pdir=pdir)
        assert not any("đè" in m for m in ra["errors"]), f"báo nhầm: {ra}"
        ra = RR.check_output(f, ed, "9x16", [(t, [the("a", 300), the("b", 500), chu], None) for t in (.2, .4, .6)], pdir=pdir)
        assert any("đè" in m for m in ra["errors"]), f"không bắt được hai thẻ đè nhau: {ra}"


@case("common", "Mọi mẫu cảnh qua được bộ kiểm HyperFrames lúc xuất (không báo nhầm chữ bị che)")
def _quet_hf():
    import runpy
    Q = runpy.run_path(str(Path(__file__).resolve().parent / "quet_hf.py"), run_name="quet")
    os.environ.setdefault("CCUT_KIEU_HIST", str(WORK / "quet_hf_hist.json"))
    n, loi = Q["quet"](WORK / "quet_hf", int(time.time()) % 9973, 1)
    assert n and not loi, f"cảnh bị bộ kiểm chặn, khách sẽ không xuất được: {loi[:4]}"


@case("common", "Tiêu đề trên ảnh né mặt người; ô người nói theo mặt ở từng cảnh quay; ngang: tiêu đề cạnh ảnh không chồng ảnh")
def _ne_mat():
    import re as _re
    import numpy as np
    from thagent import kho_kieu as K, layouts as LY, mg2 as M2
    from thagent.hyper import compose as C, runtime as R, spec as SP
    d = WORK / "ne_mat"; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    os.environ.setdefault("CCUT_KIEU_HIST", str(d / "hist.json"))
    import random as _rd
    rnd, bos = _rd.Random(int(time.time())), [K.chon(d)]
    for chu in ("quet_trai.tu.xuoi", "mat_na_xuong.chu.ngau", None, None, None):      # hai kiểu chữ từng đè mặt / lệch chỗ (30/12) + vài bộ ngẫu nhiên
        b = K._tao(rnd, bos, None)
        bos.append(dict(b, chu=chu) if chu else b)
    khung = ((1920, 1080, [[.40, .04, .60, .36]]), (1080, 1920, [[.2, .06, .8, .36]]), (1920, 1080, [[.40, .30, .60, .75]]))
    for i, (bo, (W, H, mat)) in enumerate((b, k) for b in bos for k in khung):
        sc = K.gan(dict(id=f"t{i}", kind="m_title", over=True, _onmedia=True, lead="không gian", word="PHÒNG KHÁCH", sub="nơi tôi thư giãn", at=[.1, .2, .3], _mat=mat, _day=.8, _pack="minimal", _pal={"ink": "#FFF", "acc": "#5FE0A0", "acc2": "#2FB070", "paper": "#121212", "theme": "dark"}), bo, 0)
        p = C.build(SP.normalize({"job_id": f"n{i}", "width": W, "height": H, "fps": 30, "duration": 4.0, "background": "#223", "scenes": [{"start": 0, "duration": 4.0, "layers": [M2.layer(sc, W, H, 4.0)]}]}), d / f"p{i}")
        f = Path(p) if Path(p).suffix == ".html" else Path(p) / "index.html"
        f.write_text(f.read_text(encoding="utf-8").replace("<head>", "<head><script>window.__timelines={}</script>", 1) + """<script>setTimeout(()=>{for(const l of Object.values(window.__timelines)){l.pause();l.seek(3,false)}let r=[1e9,1e9,-1e9,-1e9];document.querySelectorAll('.l1,.l2,.l3').forEach(e=>{const g=document.createRange();g.selectNodeContents(e);
            const b=g.getBoundingClientRect();r=[Math.min(r[0],b.left),Math.min(r[1],b.top),Math.max(r[2],b.right),Math.max(r[3],b.bottom)]});document.title='O'+JSON.stringify(r)},1500)</script>""", encoding="utf-8")
        o = subprocess.run([str(R.managed_chrome()), "--headless", f"--user-data-dir={d / 'prof'}", "--no-sandbox", "--allow-file-access-from-files", "--virtual-time-budget=6000", f"--window-size={W},{H}", "--dump-dom", f.as_uri()],
                           capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        r = json.loads(_re.search(r"<title>O(\[.*?\])</title>", o)[1]); m = [mat[0][0] * W, mat[0][1] * H, mat[0][2] * W, mat[0][3] * H]
        assert min(r[2], m[2]) - max(r[0], m[0]) < 4 or min(r[3], m[3]) - max(r[1], m[1]) < 4, f"tiêu đề đè lên mặt ({W}x{H}, chữ {bo['chu']}): chữ {r}, mặt {m}"
        assert r[0] >= 0 and r[1] >= 0 and r[2] <= W and r[3] <= .9 * H, f"tiêu đề né mặt mà chạy ra khung ({bo['chu']}): {r}"
    # mặt quay cận choán gần hết khung: mỗi ý một cụm, hiện lần lượt đúng lúc giọng nói tới, không cụm nào đè mặt; danh sách có tấm nền cũng phải né (30/12)
    pal = {"ink": "#FFF", "acc": "#5FE0A0", "acc2": "#2FB070", "paper": "#121212", "theme": "dark"}
    can = [("m_words", dict(lines=[{"text": "khó tập trung", "at": .1, "hl": "tập trung"}, {"text": "dễ cáu gắt", "at": 1.0, "hl": "cáu gắt"}, {"text": "đề kháng giảm", "at": 1.9, "hl": "giảm"}]), 1080, 1920, [.04, .05, .68, .58], ".wl", (.8, 1.7, 2.9)),
           ("m_steps", dict(title="phòng ngủ", items=["Tối", "Mát", "Yên tĩnh"], at=[.1, .5, .9, 1.3]), 1920, 1080, [.30, .02, .62, .62], ".srs,.sh", (2.6,))]
    can = [(*c, bo) for c in can for bo in bos[:4]]
    for i, (kind, nd, W, H, m, _, _, bo) in enumerate(can):
        sc = K.gan(dict(id=f"c{i}", kind=kind, over=True, _onmedia=True, _mat=[m, m, m], _day=.74, _pack="minimal", _pal=pal, **nd), bo, 0)
        p = C.build(SP.normalize({"job_id": f"c{i}", "width": W, "height": H, "fps": 30, "duration": 3.4, "background": "#223", "scenes": [{"start": 0, "duration": 3.4, "layers": [M2.layer(sc, W, H, 3.4)]}]}), d / f"c{i}")
        f = Path(p) if Path(p).suffix == ".html" else Path(p) / "index.html"
        f.write_text(f.read_text(encoding="utf-8").replace("<head>", "<head><script>window.__timelines={}</script>", 1) + "<script>setTimeout(()=>{const ra=[];for(const t of " + json.dumps(can[i][6]) + "){for(const l of Object.values(window.__timelines)){l.pause();l.seek(t,false)}const o=[];document.querySelectorAll('" + can[i][5] + """').forEach(e=>{
            let mo=1;for(let n=e.querySelector('.w')||e;n&&n.nodeType==1;n=n.parentElement){const c=getComputedStyle(n);mo*=c.visibility=='hidden'?0:+c.opacity}if(mo<.5)return;
            const g=document.createRange();g.selectNodeContents(e);const b=(e.matches('.srs')?e:g).getBoundingClientRect();o.push([e.textContent,b.left,b.top,b.right,b.bottom])});ra.push(o)}document.title='O'+JSON.stringify(ra)},1500)</script>""", encoding="utf-8")
        o = subprocess.run([str(R.managed_chrome()), "--headless", f"--user-data-dir={d / 'prof'}", "--no-sandbox", "--allow-file-access-from-files", "--virtual-time-budget=6000", f"--window-size={W},{H}", "--dump-dom", f.as_uri()],
                           capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        ra = json.loads(_re.search(r"<title>O(\[.*?\])</title>", o, _re.S)[1])
        for t, hs in zip(can[i][6], ra):
            assert hs, f"{kind}: giây {t} không thấy chữ nào"
            de = sum(max(0, min(b[3], m[2] * W) - max(b[1], m[0] * W)) * max(0, min(b[4], m[3] * H) - max(b[2], m[1] * H)) for b in hs) / sum((b[3] - b[1]) * (b[4] - b[2]) for b in hs)
            assert de < .13, f"{kind} (chữ {bo['chu']}): giây {t} chữ / danh sách đè lên mặt {de:.0%}: {hs}"
            assert all(b[1] >= 0 and b[3] <= W and b[2] >= 0 and b[4] <= .8 * H for b in hs), f"{kind}: chạy ra khung / xuống phụ đề: {hs}"
        if kind == "m_words":
            co = ["".join(b[0] for b in hs).upper() for hs in ra]
            assert all(x in c for x, c in zip(("TẬP", "CÁU", "GIẢM"), co)) and "CÁU" not in co[0] and "TẬP" not in co[1] and "CÁU" not in co[2], f"các ý không hiện lần lượt (chữ {bo['chu']}): {co}"
    fr = [{"mat": [x - .05, .3, .1, .18]} for x in [.3] * 40 + [.7] * 40 + [.5] * 40]                    # ba cảnh quay, người đứng ba chỗ
    dg = LY._duong_mat(fr, 30, 9 / 16)
    assert all(abs(float(dg[i, 0]) - x) < .02 for i, x in ((5, .3), (36, .3), (44, .7), (76, .7), (84, .5), (115, .5))), "ô không theo mặt ở từng cảnh quay"
    rung = LY._duong_mat([{"mat": [.45 + .006 * np.sin(i), .3, .1, .18]} for i in range(90)], 30, 9 / 16)
    assert float(np.ptp(rung[:, 0])) < 1e-6, "người đứng yên mà ô trôi"
    from thagent.v2m.kit import Kit
    from PIL import Image
    Image.new("RGB", (900, 700), (200, 190, 170)).save(d / "a.jpg")
    (d / "transcript.json").write_text(json.dumps({"duration_s": 4, "words": [{"text": "bàn", "start": 0.2, "end": 0.6}], "sentences": []}), encoding="utf-8")
    k = Kit(d, "16x9"); k.side_media, k.side_text = [True], [True]
    s = k.scene(0, 4, "bàn ăn"); s.title("BÀN ĂN", .2, size="xl"); s.photo("a.jpg", .1, "", real=True)
    ob = [o for o in s.dump()["objects"] if o.get("space") == "screen" and not o.get("parent")]
    t, a = next(o for o in ob if o["type"] == "cum"), next(o for o in ob if o["type"] == "image")
    assert t["x"] + t["max_w"] <= a["x"] - a["w"] / 2 and abs(t["y"] - a["y"]) < 60 and a["h"] >= 700, f"tiêu đề và ảnh chồng nhau / để trống: {t}, {a}"
    from thagent.v2m import kit as KT, render as VR
    that = KT._mat_nen
    KT._mat_nen = lambda *_: [[.40, .30, .60, .75]]                                   # người ngồi giữa ảnh
    try:
        for fmt in ("16x9", "9x16"):
            k = Kit(d, fmt)
            s = k.scene(0, 4, "phòng khách"); s.photo_bg("a.jpg"); s.title("PHÒNG KHÁCH", .2, size="xl", ry=.4); s.keyword("THƯ GIÃN", 1.0); s.keyword("DỄ CHỊU", 2.0)
            ob = [o for o in s.dump()["objects"] if o.get("space") == "screen" and not o.get("parent") and o["type"] in ("cum", "rect")]
            do = VR.Renderer.__new__(VR.Renderer)
            h = [do.hop_cum(o) if o["type"] == "cum" else (o["x"] - o["w"] / 2, o["y"] - o["h"] / 2, o["x"] + o["w"] / 2, o["y"] + o["h"] / 2) for o in ob]
            m = (.40 * k.W, .30 * k.H, .60 * k.W, .75 * k.H)
            assert len(h) == 3 and all(min(r[2], m[2]) - max(r[0], m[0]) < 4 or min(r[3], m[3]) - max(r[1], m[1]) < 4 for r in h), f"tiêu đề / nhãn đè lên mặt ({fmt}): {h}"
            assert -20 <= h[1][1] - h[0][3] <= 40, f"nhãn không đứng sát dưới tiêu đề ({fmt}): {h}"
            assert not any(o.get("kstyle") in ("underline", "circle", "outline") for o in ob), "nhãn từ khoá còn gạch chân / khoanh tròn"
    finally:
        KT._mat_nen = that
    # ảnh / video ngang vào khung dọc: khung cắt dời tới mặt (30/12: cảnh mở đầu chỉ còn thấy cái lưng); thử bằng khối đỏ thay khuôn mặt, qua bước vẽ thật
    from thagent.v2m import render as VRR
    w_ = d / "assets_web"; w_.mkdir(exist_ok=True)
    a = np.zeros((360, 640, 3), np.uint8); a[100:180, 500:560] = (255, 0, 0)
    Image.fromarray(a).save(w_ / "lech.png")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(w_ / "lech.png"), "-t", "4", "-r", "30", "-pix_fmt", "yuv420p", str(w_ / "lech.mp4")], check=True)
    goc_ = KT._mat_goc
    KT._mat_goc = lambda *_: (640, 360, [[[500 / 640, 100 / 360, 60 / 640, 80 / 360]]] * 5)
    try:
        for tep in ("lech.mp4", "lech.png"):
            k = Kit(d, "9x16"); s = k.scene(0, k.T, "lệch"); s.photo_bg(tep)
            k2 = k.dump() if hasattr(k, "dump") else {"meta": {}, "scenes": [s.dump()]}
            o = next(o for o in s.dump()["objects"] if o.get("role") == "backdrop")
            assert o.get("tam") and o["tam"][0] > .7, f"khung cắt không dời tới mặt ({tep}): {o.get('tam')}"
            (d / "tl_lech.json").write_text(json.dumps({"width": k.W, "height": k.H, "fps": 30, **k2}, ensure_ascii=False, default=str), encoding="utf-8")
            for t in (.1, k.T - .1):                                                 # ảnh phóng chậm: đầu và cuối cảnh đều phải còn trọn mặt
                im = VRR.still(VRR.load(d / "tl_lech.json"), t)
                xs = np.where((im[..., 0].astype(int) - im[..., 1] > 90).any(0))[0]
                assert len(xs) and xs.min() > 10 and xs.max() < k.W - 10, f"mặt bị cắt khỏi khung dọc ở giây {t:.1f} ({tep}): {xs[:1]}…{xs[-1:]}"
            im = VRR.still(VRR.load(d / "tl_lech.json"), k.T / 2)
            do = (im[..., 0].astype(int) - im[..., 1] > 90)
            xs = np.where(do.any(0))[0]
            assert len(xs) and xs.min() > 10 and xs.max() < k.W - 10 and do.sum() > 60000, f"mặt vẫn bị cắt khỏi khung dọc ({tep}): {xs[:1]}…{xs[-1:]}, {do.sum()} điểm"
            m = KT._mat_nen(w_ / tep, 0, 4, k.W, k.H, o["tam"], KT._phong(o)[2])[0]
            assert m[0] * k.W < xs.min() and m[2] * k.W > xs.max(), f"vị trí mặt không theo khung cắt ({tep}): {m}"
        KT._mat_goc = lambda *_: (640, 360, [[[290 / 640, 100 / 360, 50 / 640, 80 / 360]]] * 5)
        assert KT._tam_mat(w_ / "lech.png", 0, 4, 1080, 1920) is None, "mặt đã nằm giữa mà vẫn dời khung cắt"
    finally:
        KT._mat_goc = goc_
    toi, sang = '<div style="position:absolute;inset:0;background:rgba(16,17,20,.45);display:flex">chữ</div>', '<div style="position:absolute;inset:0;background:#f4f1ea">chữ</div>'
    assert "background" not in KT._go_nen(toi) and KT._go_nen(sang) == sang, "lớp phủ tối của cảnh tự viết chưa được gỡ (hoặc gỡ nhầm nền sáng)"
    assert KT._chi_chu({"html": KT._go_nen(toi)}) and not KT._chi_chu({"html": '<div><svg viewBox="0 0 9 9"></svg>chữ</div>'}), "nhận sai cảnh chỉ có chữ"
    # lớp phủ tối nằm trong <style> của thẻ ngoài cùng (30/12: ảnh toa tàu tối om) + cảnh chót giữ hình tới hết phim (30/12: 0,4 giây cuối chỉ còn nền)
    css = ".wrap{position:absolute;inset:0;display:flex}.sc{background:linear-gradient(180deg,rgba(12,17,32,.86),rgba(12,17,32,.55))}.the{background:rgba(12,17,32,.86)}"
    g = KT._go_nen_css('<div class="wrap sc"><div class="the">chữ</div></div>', css)
    assert ".sc{}" in g.replace(" ", "").replace(";", "") and ".the{background" in g and "inset:0" in g, f"lớp phủ tối trong css chưa gỡ đúng: {g}"
    g = KT._go_nen_css('<div class="wrap"><div class="shade"></div></div>', ".shade{position:absolute;inset:0;background:linear-gradient(180deg,rgba(12,17,32,.86),rgba(12,17,32,.55))}.o{position:absolute;inset:0;background:rgba(255,255,255,.8)}")
    assert "rgba(12" not in g and "rgba(255" in g, f"lớp phủ tối riêng chưa gỡ (hoặc gỡ nhầm lớp sáng): {g}"
    from thagent import soat_khoi as SK
    k = Kit(d, "16x9")
    s1 = k.scene(0, 2, "một"); s1.mg("custom", 0, 2, html="<div style='font-size:120px'>Cảnh đầu</div>", js="")
    s2 = k.scene(2, k.T, "hai"); s2.mg("custom", 2, k.T, html="<div style='font-size:120px'>Rủ bạn</div>", js="")
    s3 = k.scene(2, k.T, "ba"); s3.mg("m_title", 2, k.T, title="RỦ BẠN ĐI THỬ")
    ds = []
    for t, x, dai in (("đầu", s1, 2.0), ("chót", s2, k.T - 2), ("chót mẫu", s3, k.T - 2)):
        o = next(o for o in x.dump()["objects"] if o["type"] == "hf")
        ds.append((t, {"width": k.W, "height": k.H, "fps": 30, "duration": dai, "background": "#223344", "scenes": [{"start": 0, "duration": dai, "layers": [dict(o["spec"]["layers"][0], start=0, duration=dai)]}]}, [round(dai - .02, 2)]))
    for t, kq in SK.do(ds, d / "cuoi"):
        assert kq and not any(l[0] == "trống" for _, ls in kq for l in ls), f"cảnh {t} tắt về nền trống trước khi hết: {kq}"


    # dấu của tiêu đề chạm dòng nhỏ phía trên ("tối nay, thử" / "NGỦ SỚM") phải bị bắt từ lúc mới chạm nhẹ; hở ra thì không báo
    # kéo tiêu đề lên dần từng 2 px: phông mỗi máy một khác nên không ghim một khoảng cách cố định
    ds, khoang = [], [*range(-60, 1, 2), 40]
    for ho in khoang:
        html = (f"<div style='position:absolute;left:0;right:0;top:300px;text-align:center'><div style='font:italic 700 44px/1.1 Georgia,serif'>tối nay, thử</div><div style='font:700 150px/1.2 Arial,sans-serif;margin-top:{ho}px'>NGỦ SỚM</div></div>")
        s4 = Kit(d, "16x9").scene(0, 2, "dấu"); s4.mg("custom", 0, 2, html=html, js="")
        o = next(o for o in s4.dump()["objects"] if o["type"] == "hf")
        ds.append((str(ho), {"width": k.W, "height": k.H, "fps": 30, "duration": 2.0, "background": "#223344", "scenes": [{"start": 0, "duration": 2.0, "layers": [dict(o["spec"]["layers"][0], start=0, duration=2.0)]}]}, [1.0]))
    bat = {int(t): max([l[-1] for _, ls in kq for l in ls if l[0] == "chữ đè chữ"], default=0) for t, kq in SK.do(ds, d / "dau_cham")}
    assert len(bat) == len(khoang) and bat[-60] and not bat[40], f"bộ đo chữ đè chữ sai: {bat}"
    assert min(v for v in bat.values() if v) <= 5, f"dấu tiêu đề mới chạm nhẹ dòng trên mà không bị bắt: {bat}"


@case("common", "Kho kiểu: ≥ 500 kiểu, tối đa 3 video liền nhau một bộ, \"style cũ\" giữ bộ trước, dự án cũ không đổi, không bớt ô / motion graphic")
def _kho_kieu():
    import numpy as np
    from thagent import kho_kieu as K, kho_nen as N, layouts as LY, mg2 as M2
    from thagent.schema import EditSegment, Plan
    from pathlib import Path as _P
    n = K.dem(); assert 500 <= n["tong"] <= 1000, n
    goc = WORK / "kho_kieu"; shutil.rmtree(goc, ignore_errors=True); goc.mkdir(parents=True)
    _P(os.environ["CCUT_KIEU_HIST"]).unlink(missing_ok=True)
    seq = []
    for i in range(40):
        d = goc / f"v{i}"; d.mkdir(); seq.append(K.chon(d))
    chuoi = []
    for b in seq:
        if chuoi and chuoi[-1][0] == b: chuoi[-1][1] += 1
        else: chuoi.append([b, 1])
    assert max(c[1] for c in chuoi) <= 3 and len(chuoi) >= 14, [c[1] for c in chuoi]
    g = [K.giong(a[0], b[0]) for a, b in zip(chuoi, chuoi[1:])]; assert max(g) < .4, max(g)
    assert K.chon(goc / "v7") == seq[7], "dựng lại mà đổi kiểu"
    for i, (loi, giu) in enumerate([("làm cho tôi, style cũ", True), ("dùng kiểu như video trước nha", True), ("giữ nguyên phong cách", True), ("đổi kiểu khác đi", False)]):
        d = goc / f"x{i}"; d.mkdir(); truoc = K.lich_su()[-1]["bo"]; K.nghe(d, loi); assert (K.chon(d) == truoc) == giu, loi
    for loi in ("đừng dùng kiểu cũ", "nhà cũ giá rẻ", "không lấy style cũ"):
        assert not K.xin_cu(loi), loi
    d = goc / "cu"; (d / "renders").mkdir(parents=True); (d / "renders" / "a.mp4").write_bytes(b"x"); assert K.chon(d) is None, "dự án đã xuất bằng bản cũ bị đổi diện mạo"
    from thagent.v2m.kit import Kit
    for i, sub in enumerate(("versions/v001", "review/versions/v001")):      # Text to Video / Voice to Motion / Review xuất phim ở versions
        d = goc / f"cu_v{i}"; (d / sub).mkdir(parents=True); (d / sub / "video_9x16.mp4").write_bytes(b"x")
        assert K.chon(d) is None and not K.du_an_moi(d), f"dự án cũ xuất ở {sub} bị đổi diện mạo"
    loi = json.dumps({"duration_s": 4, "words": [{"text": "nhà", "start": 0.2, "end": 0.6}], "sentences": []})
    for tong in ("dark", "warm", "map"):                   # Claude chọn tông nào thì video mới cũng phải khoác kho kiểu; dự án cũ giữ tông cũ
        d = goc / f"tong_{tong}"; d.mkdir(); (d / "transcript.json").write_text(loi, encoding="utf-8"); k = Kit(d, "9x16", tong)
        assert k.kk and k.th["accent"] == N.MAU[k.kk["mau"]]["acc"], f"tông {tong} bỏ qua kho kiểu"
    d = goc / "cu_v0"; (d / "transcript.json").write_text(loi, encoding="utf-8"); k = Kit(d, "9x16", "warm")
    assert not getattr(k, "kk", None) and k.th["bg"] == "#F5EFE4", "dự án cũ tông ấm bị đổi diện mạo"
    for t in N.NEN:                                        # nền tối đủ tối cho chữ sáng, nền sáng đủ sáng cho chữ đen
        im = N.ve.__wrapped__(t, "vang_nang", 320, 180); tb = float(im.mean()); assert np.isfinite(im).all() and (tb < .2 if N.NEN[t]["tong"] == "toi" else tb > .75), (t, tb)
    from collections import Counter
    assert max(Counter((m["ruc1"], m["ruc2"]) for m in N.MAU.values()).values()) <= 4, "nhiều màu ra cùng một kiểu chữ trên nền sáng"
    import cv2, math
    def lch(h):
        L, a, b = (float(x) for x in cv2.cvtColor(N.rgb(h)[None, None], cv2.COLOR_RGB2LAB)[0, 0]); return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360
    for t, m in N.MAU.items():                             # chữ màu nhấn phải đọc được trên cả nền tối lẫn nền sáng
        assert N.tuong_phan(m["acc"], m["toi"]) >= 4.9 and N.tuong_phan(N.dam(t), m["sang"]) >= 4.7, (t, "chữ chìm vào nền")
        (L_, C_, H_), (Lb, Cb, Hb) = lch(m["acc"]), lch(m["toi"])
        assert all(lch(m[k])[1] >= (28 if 165 <= lch(m[k])[2] <= 250 else 34) for k in ("ruc1", "ruc2")) and max(N.tuong_phan(m[k], "#FAFAF8") for k in ("ruc1", "ruc2")) >= 3.2, (t, "chữ to trên nền sáng bị đục / bệt")
        assert (C_ >= 40 or L_ >= 60 and C_ >= 34 or L_ >= 78 and C_ >= 20) and not (20 < Hb < 100 and Cb > 4), (t, "màu xỉn hoặc nền nâu")          # "chữ nâu xám trên nền nâu đâu có thấy gì" (2026-12-29)
    sc = {"id": "c", "kind": "pip_cards", "pip": "portrait", "corner": "tr", "start": 30, "end": 210, "side": {"lead": "tự tin để", "name": "Bứt phá"},
          "cards": [{"title": "Tăng đơn giá", "at": .8}, {"title": "Bán hàng thuyết phục", "at": 1.5}]}
    for bo in seq[::4]:
        pl = Plan(); pl.width, pl.height = 1920, 1080; pl.segments = [EditSegment(id="s0", source_in=0.0, source_out=10.0, reason="", order=0)]
        pl.layouts = [{"kind": "pip", "shape": "portrait", "corner": "tr", "start": 30, "end": 210}]
        pl.mg2 = [dict(sc), {"id": "t", "kind": "m_title", "lead": "khách trả cho", "word": "Niềm tin", "start": 215, "end": 295}]
        K.khoac_th(pl, bo); L1 = json.dumps([pl.layouts, pl.mg2, pl.notes], ensure_ascii=False); K.khoac_th(pl, bo)
        assert L1 == json.dumps([pl.layouts, pl.mg2, pl.notes], ensure_ascii=False), "khoác lại lần hai ra khác"
        assert len(pl.layouts) == 1 and len(pl.mg2) == 2 and pl.layouts[0]["start"] == 30 and pl.mg2[0]["cards"] == sc["cards"], "đổi kiểu mà đụng ô / cảnh"
        for m in pl.mg2:
            L = M2.layer(m, 1920, 1080, 5.0); assert "scale:1.5" not in L["js"] and "const CD=" in L["js"], "chữ còn phóng to thu nhỏ / chưa nhận bộ kiểu"
            assert ".l1{order:" not in L["css"].replace(" ", ""), "chữ dẫn bị đưa xuống dưới chữ chính — đảo thứ tự đọc"
        LY._FACE[(30, 210)] = [.5, .35, .4]; o, _ = LY._pip(pl.layouts[0], 1.0, 60, np.full((270, 480, 3), .8, np.float32), np.zeros((270, 480), np.float32)); assert o.shape == (270, 480, 3) and np.isfinite(o).all()
    # mọi khách cài app đều phải có kho: bài này chạy trên BẢN ĐÓNG GÓI, thư mục mới như máy vừa cài — kho phải tới được cả 5 skill (Cartoon có 132 mẫu riêng)
    from thagent import agent as A
    for sk in ("talking-head-style", "voice-to-motion", "text-to-video", "review-editor", "motion-maps"):
        d = goc / ("sk_" + sk); d.mkdir()
        assert "BỘ KIỂU CỦA VIDEO NÀY" in A._system_prompt(sk, d.name, str(d)) and (d / "kieu.json").exists(), f"{sk}: chưa nhận kho kiểu"
    return f"{n['tong']} kiểu · 40 video → {len(chuoi)} bộ · tới đủ 5 skill"


@case("common", "Talking Head khung hình yên: zoom dày / nhảy cỡ ở chỗ cắt bị lọc hết, zoom được giữ phải trôi êm, thu ô – bung ô vội bị chặn")
def _khung_yen():
    from thagent import engage as EG, khung_yen as KY, layouts as LY, render as R
    from thagent.schema import EditSegment, Plan, VideoFxEvent as FX
    d = WORK / "khung_yen"; (d / "work").mkdir(parents=True, exist_ok=True)
    for f in d.rglob("*.*"):
        f.unlink()
    def ke_hoach():
        pl = Plan(); pl.width, pl.height = 1920, 1080
        pl.segments = [EditSegment(id="s0", source_in=0.0, source_out=60.0, reason="", order=0)]
        pl.layouts = [{"kind": "pip", "shape": "portrait", "start": 600, "end": 780}, {"kind": "pip", "shape": "square", "start": 784, "end": 960}]
        # đúng kiểu phim bị chê: nhảy cỡ xen kẽ ở chỗ cắt + zoom nhấn mỗi 3 giây
        pl.fx = [FX(id=f"jz_{i}", type="zoom", start=i * 120, end=i * 120 + 60, params={"scale": 1.08, "mode": "cut"}) for i in range(15)]
        pl.fx += [FX(id=f"zz{i}", type="zoom", start=i * 90 + 10, end=i * 90 + 35, params={"scale": 1.15, "mode": ("punch", "out")[i % 2]}) for i in range(19)]
        pl.framing = [{"at": 0, "size": "medium"}, {"at": 200, "size": "close"}]
        return pl
    def do(pl):                                              # tốc độ đổi cỡ lớn nhất (%/giây) + số lần đổi hướng của khung
        z = [R.zoom_at(pl, f)[0] for f in range(pl.duration_frames)]
        v = [b - a for a, b in zip(z, z[1:])]
        dau = [1 if x > 0 else -1 for x in v if abs(x) > 1e-4]
        return max(map(abs, v)) * 30 * 100, 1 + sum(a != b for a, b in zip(dau, dau[1:])) if dau else 0, max(z)
    pl = ke_hoach()
    from thagent import timeline as T
    T.build_mapping(pl)
    cu = do(pl)
    KY.apply(pl, d); moi = do(pl)
    ids = [(e.id, e.start, e.end) for e in pl.fx]
    assert moi[0] <= 9 and moi[1] <= 4 and moi[2] <= 1.0601 and not pl.framing, f"khung còn giật: {moi}"
    KY.apply(pl, d); assert ids == [(e.id, e.start, e.end) for e in pl.fx], "chạy lại lần hai ra khác"
    assert not any(e.start < b and a < e.end for e in pl.fx for a, b in ((600, 960),)), "zoom chồng lên lúc thu người vào ô"
    # người dùng xin zoom → giữ đúng chỗ đó
    pl.fx = [FX(id="u", type="zoom", start=1100, end=1130, params={"scale": 1.4, "mode": "punch", "yeu_cau": True})]
    KY.apply(pl, d); assert len(pl.fx) == 1 and pl.fx[0].params["scale"] == 1.15 and do(pl)[0] < 22
    # thu vào ô / bung ra: trôi êm, không khung nào nhảy quá 9 % quãng đường (đường cong cũ: 25 %)
    k = [LY.at(pl, f)[1] for f in range(595, 640)]
    assert max(abs(b - a) for a, b in zip(k, k[1:])) < 0.09 and max(k) == 1.0, "ô thu vào quá gắt"
    # bố cục đã duyệt (ô người nói + motion graphic) không bị đụng tới; thiếu thì chặn xuất
    pl = ke_hoach(); goc = [(L["start"], L["end"], L["shape"]) for L in pl.layouts]; T.build_mapping(pl)
    pl.mg2 = [{"id": f"g{i}", "kind": "pip_cards", "start": L["start"], "end": L["end"]} for i, L in enumerate(pl.layouts)]
    KY.apply(pl, d); assert goc == [(L["start"], L["end"], L["shape"]) for L in pl.layouts] and len(pl.mg2) == 2 and not KY.check(pl, d), "bỏ zoom mà đụng tới ô / motion graphic"
    pl.layouts = []; assert "mất bố cục" in KY.check(pl, d)[0][1], "phim mất hết ô + motion graphic vẫn cho xuất"
    pl.notes = [KY.BO_O]; assert not KY.check(pl, d); pl.notes = []
    assert not [m for m in EG._entries(ke_hoach(), 30) if m not in (600, 784)], "zoom còn được tính là nhịp nhấn"
    # dự án đã xuất bằng bản cũ: giữ nguyên
    (d / "work" / "luat_th.json").unlink(); (d / "renders").mkdir(exist_ok=True); (d / "renders" / "cu.mp4").write_bytes(b"x")
    pl = ke_hoach(); assert not KY.apply(pl, d) and len(pl.fx) == 34 and not KY.check(pl, d), "dự án cũ bị đổi"
    # ảnh duyệt và phim cùng một luật phụ đề; cảnh tự vẽ lại phụ đề bị chặn
    import inspect
    from thagent import stills as ST, th_rules as TR
    pl.mg2 = [{"id": "the", "kind": "custom", "bg": "none", "start": 100, "end": 200, "html": "<div>Bán hàng</div>"}, {"id": "tat", "kind": "custom", "bg": "none", "start": 300, "end": 400, "enabled": False}]
    # chỉ soi được khi chạy từ mã nguồn: bản đóng gói (Nuitka) không giữ tên hàm được gọi (3.1.5 trượt CI vì bài này)
    dung = lambda f: type(inspect.unwrap(f)).__name__ != "function" or "mg_spans" in inspect.unwrap(f).__code__.co_names
    assert R.mg_spans(pl) == [(100, 200)] and dung(ST.render_stills) and dung(R.composite), "ảnh tĩnh và phim khác luật phụ đề"
    (d / "phude.json").write_text(json.dumps(["tôi đi từ *ba trăm*", "lên năm nghìn rưỡi", "nhờ quy trình rõ"], ensure_ascii=False), encoding="utf-8")
    assert TR.phu_de_trung(pl, d) == []
    pl.mg2.append({"id": "lap", "kind": "custom", "start": 500, "end": 600, "html": '<div class="c0">tôi đi từ <b>ba trăm</b></div><div class="c1">lên năm nghìn rưỡi</div>'})
    assert TR.phu_de_trung(pl, d) == ["lap"], "cảnh tự vẽ phụ đề không bị chặn"
    return f"tốc độ đổi cỡ {cu[0]:.0f} → {moi[0]:.0f} %/giây · đổi hướng {cu[1]} → {moi[1]} lần"


@case("common", "Talking Head giữ mặt người nói: đồ hoạ lúc đang nói → người vào ô, chỉ khúc đọc kịch bản mới phủ kín; khúc cụp mắt phải được kết luận")
def _giu_mat():
    from types import SimpleNamespace as NS
    from thagent import giu_mat as GM, layouts as LY, mg2 as M2
    from thagent.schema import EditSegment, Plan
    d = WORK / "giu_mat"; (d / "work").mkdir(parents=True, exist_ok=True)
    shutil.rmtree(d / "renders", ignore_errors=True)        # phim giả của lượt chạy trước → app tưởng dự án cũ, giữ nguyên cách dựng
    for f in d.rglob("*.json"):
        f.unlink()
    g = [{"t": i * 0.5, "face": True, "cam": not 20 <= i < 32, "down": 20 <= i < 32} for i in range(80)]      # 10–16 s cụp mắt trong lúc nói
    (d / "work" / "gaze.json").write_text(json.dumps(g), encoding="utf-8")
    words = [{"source_start": i * 0.4, "source_end": i * 0.4 + 0.35, "text": "từ"} for i in range(98)]
    kq = {}
    for W, H in ((1080, 1920), (1920, 1080)):
        pl = Plan(); pl.width, pl.height = W, H
        pl.segments = [EditSegment(id="s0", source_in=0.0, source_out=40.0, reason="", order=0)]
        pl.mg2 = [{"id": "a", "kind": "m_number", "start": 180, "end": 270, "value_to": 5}, {"id": "b", "kind": "m_steps", "start": 300, "end": 480, "items": ["x", "y"]}]
        (d / "work" / "gaze_override.json").unlink(missing_ok=True)
        GM.doi_khung(pl, d)
        assert all(s.get("khung") for s in pl.mg2), f"{W}x{H}: đồ hoạ còn che kín mặt lúc đang nói"
        assert not GM.che_mat(pl) and any("chưa kết luận" in m for _, m in GM.check(pl, words, d)), "khúc cụp mắt không bị hỏi lại"
        for s in pl.mg2:                                    # ô người nói và vùng đồ hoạ không đè nhau, đều nằm trong khung
            k = s["khung"]; x, y, w, h, _ = LY.hop(k["shape"], k["corner"], W > H); a, b, c, e = LY.vung(k["shape"], k["corner"], W > H)
            assert x + w <= a or c <= x or y + h <= b or e <= y, f"ô {k} đè vùng đồ hoạ"
            assert min(x, y, a, b) >= 60 and max(x + w, c) <= W - 60 and max(y + h, e) <= H - 60, f"{k} ra ngoài khung"
        for kind, kin in (("read", True), ("action", False), ("talk", False)):
            (d / "work" / "gaze_override.json").write_text(json.dumps([{"t0": 10, "t1": 16, "kind": kind}]), encoding="utf-8")
            GM.doi_khung(pl, d)
            assert bool(pl.mg2[1].get("khung")) != kin and pl.mg2[0].get("khung"), f"{kind}: phủ kín sai"
            assert M2.full(pl.mg2[1]) == kin and not [m for _, m in GM.check(pl, words, d)], f"{kind}: {GM.check(pl, words, d)}"
        kq[f"{W}x{H}"] = [L["shape"] for L in pl.layouts]
    # bố cục người dùng chốt 2026-12-29 (dự án có bộ kiểu). Dọc: ô ngang thấp + đồ hoạ ở trên, hoặc ô dọc trên-trái. Ngang: ô dọc bên trái, hoặc ô ngang ở trên.
    # Ô ngang: nửa trên đầu nhô ra. Không ô nào nằm bên phải.
    from thagent.kho_kieu import THU_TU_O
    (d / "work" / "gaze_override.json").unlink(missing_ok=True)
    (d / "work" / "alpha.mp4").write_bytes(b"x")
    for co_nen in (True, False):
        (d / "work" / "anchors.json").write_text(json.dumps([{"f": f, "face": [.38, .2, .24, .16], "head_top": .13, "coverage": .3} for f in range(1200)] if co_nen else []), encoding="utf-8")
        dang = {False: set(), True: set()}
        for W, H in ((1080, 1920), (1920, 1080)):
            for dau in THU_TU_O.values():
                pc = Plan(); pc.width, pc.height = W, H; ng = W > H
                pc.segments = [EditSegment(id="s0", source_in=0.0, source_out=40.0, reason="", order=0)]
                pc.layouts = [{"kind": "pip", "shape": "portrait", "corner": "tr", "start": 60, "end": 300}]      # Claude đặt ô lệch phải, thẻ + cảnh số nằm chung
                pc.mg2 = [{"id": "t", "kind": "pip_cards", "start": 60, "end": 170, "cards": [{"title": "x"}], "side": {"name": "x"}},
                          {"id": "n", "kind": "m_number", "start": 180, "end": 290, "value_to": 5, "title": "từ"},
                          {"id": "w", "kind": "m_title", "start": 480, "end": 570, "lead": "khách trả tiền", "word": "Niềm tin", "sub": "không phải số lượng"},
                          {"id": "s", "kind": "m_nodes", "start": 700, "end": 800, "items": ["a", "b", "c"]}, {"id": "u", "kind": "m_steps", "start": 805, "end": 900, "items": ["x", "y"]},
                          {"id": "l", "kind": "m_steps", "start": 1000, "end": 1100, "title": "Nội dung", "items": ["x", "y"]}]
                for _ in range(2):                          # chạy lại vẫn vậy
                    GM.doi_khung(pc, d, dau)
                tay = [L for L in pc.layouts if not L.get("tu_dong")]
                assert len(tay) == 1 and (tay[0]["shape"], tay[0]["corner"], tay[0]["start"], tay[0]["end"]) == ("portrait", "tl", 60, 180), tay
                assert (pc.mg2[0]["corner"], pc.mg2[0]["can"]) == ("tl", True), pc.mg2[0]
                for L in pc.layouts:
                    tu, (x, y, w, h), _ = LY._o_dich(L, W, H)
                    assert x + w / 2 <= W / 2 + 2 and w > 0, f"ô người nói lệch phải {L} {x, w}"
                    assert tu[0] >= -1 and tu[1] >= -1 and tu[0] + tu[2] <= W + 1 and tu[1] + tu[3] <= H + 1, f"ô lấy quá mép khung nguồn {L} {tu}"
                    dang[ng].add(L["shape"])
                    if not ng and L["shape"] == "portrait":
                        assert w >= 420 and h >= 620, f"ô dọc nhỏ quá {w}x{h}"
                    if L.get("dau"):                        # nửa trên đầu nằm ngoài ô: không cắt cao tới cổ, không kín cả đầu
                        dinh, xl, xr, tren = LY.noi_dau(L["shape"], L["dau"], W, H)[2]
                        cao = (L["dau"][1] - L["dau"][0]) * H * w / tu[2]
                        assert .5 <= (tren - dinh) / cao <= .6 and dinh > 0 and x <= xl < xr <= x + w, f"đầu nhô sai mức {L}"
                for s in pc.mg2[1:]:
                    k = s["khung"]; a, b, c, e = LY.vung(k["shape"], k["corner"], ng); L = next(L for L in pc.layouts if L["start"] <= s["start"] < L["end"])
                    _, (x, y, w, h), _ = LY._o_dich(L, W, H)
                    assert e <= y + 2 or b >= y + h - 2 or a >= x + w - 2 or k["shape"] == "portrait" and not ng, f"đồ hoạ chồng lên ô {k} {x, y, w, h}"
                assert pc.mg2[3]["khung"] == pc.mg2[4]["khung"], "cảnh liền nhau mà ô nhảy chỗ"
        assert dang == ({False: {"portrait", "noi_nua"}, True: {"portrait", "noi_tren"}} if co_nen else {False: {"portrait", "ngang_duoi"}, True: {"portrait"}}), dang
    (d / "work" / "anchors.json").unlink(); (d / "work" / "alpha.mp4").unlink()
    # hai ô sát nhau: trượt thẳng, không bung ra toàn khung giữa chừng
    import numpy as np
    pl.layouts = [{"kind": "pip", "shape": "portrait", "corner": "tl", "start": 30, "end": 90, "bg": "beam"},
                  {"kind": "pip", "shape": "landscape", "corner": "tl", "start": 94, "end": 180, "bg": "navy_beam"}]
    assert all(LY.at(pl, f)[1] == 1.0 for f in range(60, 150)) and LY.at(pl, 31)[1] < 0.2 and LY.at(pl, 179)[1] < 0.2, "ô bung ra giữa hai cảnh liền nhau"
    # đồ hoạ chỉ hiện khi ô người nói đã về chỗ — không lướt ngang mặt lúc ô đang thu / trượt / bung
    hd = lambda f: LY.hien_do_hoa(pl, f, *LY.at(pl, f))
    assert hd(33) == 0 and hd(60) == 1 and hd(97) < 0.05 and hd(130) == 1 and hd(177) == 0, [round(hd(f), 2) for f in (33, 60, 97, 130, 177)]
    nen, den = np.zeros((1080, 1920, 3), np.float32), np.ones((1080, 1920), np.float32)
    rong = []
    for f in range(90, 116, 2):
        a2 = LY.apply(pl, f, nen, den)[1]; xs = np.where(a2.max(0) > 0.5)[0]; rong.append(int(xs[-1] - xs[0]))
    assert max(rong) < 900 and max(abs(q - p) for p, q in zip(rong, rong[1:])) < 220, f"ô đổi cỡ đột ngột {rong}"
    (d / "work" / "luat_th.json").unlink(missing_ok=True); (d / "renders").mkdir(exist_ok=True); (d / "renders" / "cu.mp4").write_bytes(b"x")
    pl.mg2[0].pop("khung", None)
    assert not GM.doi_khung(pl, d) and not pl.mg2[0].get("khung"), "dự án đã xuất bằng bản cũ bị đổi cách dựng"
    return str(kq)


@case("common", "Motion Maps tự tìm mặt bằng: lục trang dự án + trang con, lọc ảnh chụp / ảnh nhỏ / ảnh trùng, chưa tìm thì không cho xuất 2D; ảnh tìm lạc đề bị loại")
def _mat_bang():
    import io, random
    from PIL import Image, ImageDraw, ImageFilter
    from thagent import imgsearch as IS, mat_bang as MB
    d = WORK / "projects" / "e2e_mb"; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)

    def ve(w, h, so):                                       # bản vẽ: nền trắng, tường đen, căn tô màu
        im = Image.new("RGB", (w, h), "white"); dr = ImageDraw.Draw(im); rd = random.Random(so)
        for i in range(8):
            x = int(w * (0.08 + 0.1 * i)); y = int(h * rd.choice([0.2, 0.3, 0.55]))
            dr.rectangle([x, y, x + int(w * 0.09), y + int(h * 0.22)], fill=(230, 200 - so * 20, 150), outline="black", width=max(2, w // 300))
        return im
    rd = random.Random(1); chup = Image.new("RGB", (60, 40)); chup.putdata([tuple(rd.randrange(256) for _ in range(3)) for _ in range(2400)])
    chup = chup.resize((1400, 900), Image.BICUBIC).filter(ImageFilter.GaussianBlur(3))
    anh = {"/mb-thap-a.png": ve(2400, 1400, 1), "/mb-thap-a-600x350.png": ve(1000, 583, 1), "/tang-b.jpg": ve(1800, 1000, 4), "/bep.jpg": chup, "/logo.png": ve(900, 600, 2), "/nho.jpg": ve(300, 200, 3)}
    trang = {"/du-an": '<title>Dự án Nắng Mai</title><img src="/bep.jpg" alt="phòng bếp"><img src="/logo.png"><img src="/nho.jpg" alt="mặt bằng nhỏ">'
                       '<a href="/du-an/mat-bang">Mặt bằng Nắng Mai</a><a href="/mat-bang-du-an-khac">Mặt bằng Phố Biển</a><a href="/cho-thue-mat-bang">Cho thuê mặt bằng</a>',
             "/du-an/mat-bang": '<title>Mặt bằng Nắng Mai</title><img src="/mb-thap-a-600x350.png" alt="Mặt bằng tầng tháp A">'
                                '<script>{"src":"https:\\/\\/vd.test\\/tang-b.jpg"}</script><img src="/mb-thap-a.png">'}
    hoi = []

    def gia(u, timeout=20):
        hoi.append(u); q = u.replace("https://vd.test", "")
        if hoi.count(u) == 1 and q in ("/du-an", "/mb-thap-a.png"):       # rớt mạng thoáng qua: phải tự thử lại
            raise OSError("rớt mạng")
        if q in trang:
            return trang[q].encode()
        if q in anh:
            b = io.BytesIO(); anh[q].save(b, "PNG"); return b.getvalue()
        if "bing.com" in u:                                 # Bing trả ảnh lạc đề
            return ('<a class="iusc" m="' + json.dumps({"murl": "https://x.test/khuon-mat.jpg", "purl": "https://x.test/", "t": "Các kiểu khuôn mặt"}).replace('"', "&quot;") + '">').encode() * 3
        raise OSError("không có mạng")
    that = IS._get; IS._get = gia
    try:
        assert IS.results("mặt bằng căn hộ Nắng Mai", 12) == [], "ảnh lạc đề của Bing vẫn được nhận"
        k = MB.tim(d, ["Nắng Mai"], link=["https://vd.test/du-an", "https://vd.test/chan"])
    finally:
        IS._get = that
    co = {Path(a["url"]).name: a for a in k["anh"]}
    assert set(co) == {"mb-thap-a.png", "tang-b.jpg"} and co["mb-thap-a.png"]["co"] == [2400, 1400], f"lọc ảnh sai: {sorted(co)}"
    assert not co["tang-b.jpg"]["dung_ten"], "ảnh chỉ nằm chung trang mà bị ghi là đúng tên dự án"
    assert not any("cho-thue" in u or "du-an-khac" in u for u in hoi), "đi lạc sang trang dự án khác"
    assert "OSError" in k["trang"]["https://vd.test/chan"] and (d / "work/mat_bang/bang.jpg").exists()
    assert "CHƯA TÌM" in MB.kiem(d, "DuAn") and MB.kiem(d, "Khu3D") is None, "chưa tìm mặt bằng mà vẫn cho xuất 2D"
    for sai in (("khong", "đã tìm đủ mọi nơi rồi", "https://a"), ("co", "khong_co_tep.jpg", "nguồn")):
        try:
            MB.ket_luan(d, *sai)
        except SystemExit:
            continue
        raise AssertionError(f"kết luận thiếu căn cứ vẫn được nhận: {sai}")
    MB.lay(d, co["mb-thap-a.png"]["so"], "mb_t1.jpg"); MB.ket_luan(d, "co", "mb_t1.jpg", "vd.test")
    assert "vẫn xuất 2D" in MB.kiem(d, "DuAn")
    for ok in (("dung_2d", "ghép đoạn 3D giây 10-40"), ("khong_can", "đất nền, không có toà nhà"), ("khong", "đã tìm đủ mọi nơi rồi", "https://a", "https://b", "https://c")):
        MB.ket_luan(d, *ok); assert MB.kiem(d, "DuAn") is None, ok
    (d / "work/mat_bang/ket_luan.json").unlink(); (d / "out.mp4").write_bytes(b"x")
    assert MB.kiem(d, "DuAn") is None, "video đã xuất, đang sửa mà bị bắt tìm lại"
    return f"{len(k['anh'])} mặt bằng · lục {len(k['trang'])} trang"


@case("common", "tiếng hiệu ứng mọi skill: chuyển cảnh im lặng, tiếng thưa ở điểm nhấn; âm người dùng chỉ đích danh giữ nguyên")
def _tieng():
    import wave
    from types import SimpleNamespace as NS
    from thagent import explainer as X, tieng as TG
    from thagent.review import sfx as RS
    from thagent.v2m import sfxkit as K
    xau = ["whoosh", "swoosh", "swish", "riser", "glitch", "transition", "flash", "tick", "typing"]
    def thua(ts, dur, ten):
        ts = sorted(ts)
        assert all(b - a >= TG.GAP - 0.35 for a, b in zip(ts, ts[1:])) and len(ts) <= dur / TG.MOI_GIAY, f"{ten}: tiếng quá dày {ts}"
    # Cartoon
    ev = [{"t": i * 0.8, "sfx": (xau + ["pop", "success", "stamp"])[i % 12]} for i in range(70)]
    pl = X._sfx_plan(ev, 60.0)
    assert pl and not [p for p in pl if any(Path(p["path"]).name.startswith(x) for x in xau)], "Cartoon còn tiếng chuyển cảnh"
    thua([p["t"] for p in pl], 60, "Cartoon")
    # Text to Video / Voice to Motion
    sc = [{"id": f"s{i}", "start_s": i * 4.0, "audio_events": [{"t": i * 4.0, "role": "swoosh"}, {"t": i * 4.0 + 1.5, "role": "pop"}]} for i in range(12)]
    sc[3]["audio_events"].append({"t": 13.7, "sfx": "pop_03"})
    tl = NS(scenes=sc, theme={"sfx_auto": False}, duration=48.0)
    k = K.events(tl)
    assert any(e.get("sfx") == "pop_03" for e in k) and not [e for e in k if e.get("role") in xau]
    thua([e["t"] for e in k if e.get("role")], 48, "Text to Video")
    # Motion Maps: lệnh trộn bỏ whoosh / air
    d = WORK / "tieng"; d.mkdir(parents=True, exist_ok=True)
    with wave.open(str(d / "v.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(b"\0\0" * 48000 * 24)
    (d / "sfx.json").write_text(json.dumps([[1, "whoosh_0", 0.3], [2, "air_1", 0.3], [6, "tap_0", 0.3], [7, "glass_0", 0.3], [14, "tap_1", 0.3], [22.5, "end_0", 0.4]]))
    r = subprocess.run([sys.executable, str(REPO / ".claude/skills/motion-maps/scripts/mix_sfx.py"), str(d / "v.wav"), str(d / "sfx.json"), str(d / "o.wav"),
                        str(REPO / "assets/motion_maps/kit/public/sfx_soft")], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.startswith("3 sfx"), r.stdout + r.stderr
    import soundfile as sf
    import numpy as np
    y, sr = sf.read(str(d / "o.wav")); y = np.abs(y if y.ndim == 1 else y.max(1))
    assert y[: 5 * sr].max() < 1e-4 < y[6 * sr: 8 * sr].max(), "đoạn chuyển cảnh vẫn có tiếng"
    return f"Cartoon {len(ev)} → {len(pl)} · Text to Video {24 + 1} → {len(k)} · Motion Maps 6 → 3"


@case("common", "bản quyền skill: mọi skill bán (Talking Head, Review, Voice to Motion) bị chặn khi chưa mua/không có lượt thử, mã giả bị từ chối")
def _license():
    import base64
    from thagent import license as L
    real = L.STORE
    L.STORE = WORK / "license_empty.json"
    try:
        assert "talking-head-style" in L.PAID and not L.FREE, "Talking Head phải là skill bán"
        for sk in L.PAID:
            try:
                L.require(sk, "p-e2e")
                raise AssertionError(f"{sk} không bị chặn khi chưa mua")
            except L.LicenseError as e:
                assert str(e).startswith("BẢN QUYỀN"), e
        body = json.dumps({"t": "lic", "key": "X", "product": "all", "device": L.device_id()}).encode()
        fake = base64.urlsafe_b64encode(body).decode().rstrip("=") + "." + "A" * 86
        L._save({"tokens": [fake]})
        assert not L.owns("review-editor"), "mã giả (sai chữ ký) lại mở khoá được"
        seed = _signing_seed()
        if seed:
            L._save({"tokens": [_test_token(seed, "all", "f" * 64)]})
            assert not L.owns("review-editor"), "mã của máy khác lại mở khoá được"
            L._save({"tokens": [_test_token(seed, "review-editor", L.device_id())]})
            assert L.owns("review-editor") and not L.owns("voice-to-motion"), "mã lẻ mở sai skill"
            # thu hồi / gỡ khỏi máy: máy chủ trả danh sách mã còn hiệu lực (đã ký kèm nonce) → app bỏ mã không còn trong đó
            import base64
            tok = _test_token(seed, "review-editor", L.device_id())
            key = L.read_token(tok)["key"]
            b = lambda x: base64.urlsafe_b64encode(x).decode().rstrip("=")
            real_http = L._http

            def fake(keys, nonce_ok=True):
                def h(method, path, body=None, timeout=12):
                    st = json.dumps({"v": 1, "t": "st", "device": L.device_id(), "nonce": body["nonce"] if nonce_ok else "cu",
                                     "keys": keys, "blocked": False, "iat": int(time.time())}).encode()
                    return {"ok": True, "tokens": [tok] if key in keys else [], "trials": {}, "revoked": [], "state": f"{b(st)}.{b(L._sign(seed, st))}"}
                return h
            try:
                L._save({"tokens": [tok], "verified": 0})
                L._http = fake([key])
                assert L.require("review-editor", "p-e2e") == "licensed", "mã còn hiệu lực bị bỏ"
                L._save({"tokens": [tok], "verified": 0})
                L._http = fake([key], nonce_ok=False)
                try:
                    L.sync(); raise AssertionError("phát lại phản hồi cũ (sai nonce) vẫn được nhận")
                except L.LicenseError:
                    pass
                L._http = fake([])
                try:
                    L.require("review-editor", "p-e2e2"); raise AssertionError("mã đã thu hồi / gỡ khỏi máy vẫn dùng được")
                except L.LicenseError:
                    pass
                assert not L.owns("review-editor"), "mã thu hồi vẫn còn trên máy"
                L._save({"tokens": [tok], "verified": time.time() + 10 ** 8})
                try:
                    L.require("review-editor", "p-e2e3"); raise AssertionError("sửa tay giờ xác minh để khỏi hỏi lại vẫn qua")
                except L.LicenseError:
                    pass
            finally:
                L._http = real_http
    finally:
        L.STORE = real
    return "đã kiểm chữ ký" if _signing_seed() else "không có khoá ký — bỏ phần mã hợp lệ"


@case("common", "quy tắc riêng ngành: mỹ phẩm (khoá màu, chặn hứa hẹn công dụng), ẩm thực (tiếng hiện trường, ấm màu)")
def _niches():
    import copy
    from thagent.review import niche
    e = {"category": "my_pham", "segments": [{"id": "A", "texts": [], "cutaways": [{"src": "x"}]},
                                              {"id": "B", "category": "am_thuc", "cutaways": [{"src": "y"}, {"src": "z", "audio": "mute"}]}]}
    e2 = niche.apply(copy.deepcopy(e))
    a, b = e2["segments"]
    assert a["tone"] == {"lift": 0, "warm": 0} and a["cutaways"][0]["tone"]["lift"] == 0, "mỹ phẩm chưa khoá màu"
    assert b["tone"]["warm"] > 0 and b["cutaways"][0]["nat_db"] == niche.FOOD_NAT_DB and "nat_db" not in b["cutaways"][1], "ẩm thực sai"
    assert niche.claims("Trị mụn sau 7 ngày") and not niche.claims("Serum Niacinamide 10%"), "nhận diện hứa hẹn công dụng sai"
    return "3 ngành"


@case("common", "ảnh đúng chủ thể: tên riêng chưa khai, chữ trên hình gọi tên dự án, ảnh sai vật (sân bay/sông), ảnh lặp")
def _entities():
    from PIL import Image
    from thagent import entities as E
    from thagent.imgsearch import page_results
    p = WORK / "entities"
    shutil.rmtree(p, ignore_errors=True)
    (p / "assets_web").mkdir(parents=True)
    fs = ["i_doanhnhan.jpg", "i_phongkhach.jpg", "i_bietthu.jpg"]
    for n in fs:
        Image.new("RGB", (64, 64)).save(p / "assets_web" / n)
    (p / "assets_web" / "illus_sources.json").write_text(json.dumps({n: "https://x.vn/a" for n in fs}))
    (p / "assets_web" / "illus_check.json").write_text(json.dumps({"i_doanhnhan.jpg": {"noi_dung_anh": "doanh nhân trong văn phòng"},
        "i_phongkhach.jpg": {"noi_dung_anh": "phòng khách nhìn ra biển"}, "i_bietthu.jpg": {"noi_dung_anh": "biệt thự hồ bơi"}}, ensure_ascii=False), encoding="utf-8")
    (p / "entities.json").write_text(json.dumps([{"name": "The Victoria", "aka": ["Vinhomes Tân Cảng"], "photos": []}], ensure_ascii=False), encoding="utf-8")
    ws = [(w, 20 + i * 0.3) for i, w in enumerate("Ví dụ khu biệt thự Ba Son tại trung tâm".split())]
    ws += [(w, 60 + i * 0.3) for i, w in enumerate("căn nhà 3 mặt view sông".split())]
    ws += [(w, 70 + i * 0.3) for i, w in enumerate("rất gần sân bay quốc tế".split())]
    im = lambda f: {"file": f, "label": "", "real": False}
    scenes = [{"id": "A", "t0": 23, "t1": 28, "text": "70 TỶ LÊN 300 TỶ", "images": [im("i_doanhnhan.jpg")]},
              {"id": "B", "t0": 33, "t1": 37, "text": "THE VICTORIA", "images": [im("i_bietthu.jpg")]},
              {"id": "C", "t0": 60.5, "t1": 65, "text": "3 MẶT VIEW SÔNG", "images": [im("i_phongkhach.jpg")]},
              {"id": "D", "t0": 71, "t1": 75, "text": "ĐIỀU 4", "images": [im("i_doanhnhan.jpg")]}]
    errs = [m for sev, m in E.check(p, ws, scenes, lambda i: i["real"]) if sev == "error"]
    need = {"A": "Ba Son", "B": "The Victoria", "C": "sông", "D": "sân bay"}
    for sid, key in need.items():
        assert any(m.startswith(sid + ":") and key in m for m in errs), f"không bắt lỗi cảnh {sid} ({key}): {errs}"
    assert any("đã dùng ở A" in m for m in errs), "không bắt ảnh lặp"
    page = WORK / "entities" / "page.html"
    page.write_text('<title>T</title><meta property="og:image" content="/a.jpg"><img src="logo.png"><img data-src="https://cdn.x/b.jpg">')
    rs = [r["url"] for r in page_results(page.resolve().as_uri())]
    assert rs == ["https://cdn.x/b.jpg"], f"lấy ảnh trong trang sai: {rs}"     # bỏ logo; ảnh không phải http(s) bị loại
    return f"{len(errs)} lỗi đúng chỗ"


@case("th", "callout Talking Head: dựng đủ mẫu, tự đặt trong khung an toàn + tránh mặt, preflight bắt chạm mặt / chữ nổi bật thưa")
def _callouts():
    from types import SimpleNamespace as NS
    from PIL import Image
    import numpy as np
    from thagent import callouts as CO
    img = WORK / "co_i_demo.jpg"
    Image.new("RGB", (400, 300), (90, 120, 160)).save(img)
    anc = [{"head_top": 0.2, "face_cx": 0.5, "face_cy": 0.3, "face_h": 0.14, "face_bottom": 0.4}] * 400
    W, H = 1080, 1920
    args = {"icon_keyword": dict(icon="clock", text="5 GIỜ", sub="mỗi tuần"), "two_tier": dict(lead="quan trọng", text="DÒNG TIỀN"),
            "step": dict(step="1/3", text="KHẢO SÁT"), "quote": dict(lead="Đừng", text="ĐÁM ĐÔNG"), "warning": dict(text="CẨN THẬN"),
            "trio": dict(items=[{"text": "A"}, {"text": "B"}, {"text": "C"}], at=[0, 20, 40]), "checklist": dict(items=[{"text": "Một"}, {"text": "Hai"}]),
            "before_after": dict(a="5 TỶ", b="3 TỶ"), "stat_pair": dict(items=[{"value": "+40%", "label": "giá"}, {"value": "-25%", "label": "mua"}]),
            "big_number": dict(text="70%"), "card": dict(icon="bulb", text="Mẹo"), "dos_donts": dict(bad="Sai", good="Đúng"),
            "circle_word": dict(text="PHÁP LÝ"), "icon_badge": dict(icon="shield-check", label="AN TOÀN"),
            "pointer": dict(target=[0.25, 0.7], label="Micro"), "arrow_label": dict(target=[0.75, 0.7], label="Đây"),
            "photo_card": dict(image=str(img), text="CĂN HỘ"), "photo_circle": dict(image=str(img), label="Phòng"),
            "polaroid": dict(image=str(img), text="NHÀ"), "photo_split": dict(image=str(img), text="CAO CẤP"),
            "photo_strip": dict(images=[str(img)] * 3, title="3 BƯỚC"), "photo_compare": dict(a_image=str(img), b_image=str(img)),
            "photo_behind": dict(image=str(img), label="Dự án", layer="behind"), "thought": dict(image=str(img), text="ước gì"),
            "phone": dict(image=str(img), label="Đặt lịch")}
    assert set(args) == CO.KINDS, f"thiếu mẫu trong bài kiểm: {CO.KINDS - set(args)}"
    for i, (k, a) in enumerate(args.items()):
        co = dict(id=f"c{i}", kind=k, start=0, end=90, tone="gold", **a)
        L = CO.layout(co, anc, W, H)
        assert L["ok"], f"{k}: {L.get('why')}"
        r = (L["x"], L["y"], L["x"] + L["w"], L["y"] + L["h"])
        assert CO._inside(r, W, H), f"{k} ra ngoài khung an toàn {r}"
        assert L.get("layer") == "behind" or not CO._hit(r, L["face"]), f"{k} đè mặt {r} / {L['face']}"
        buf = CO.blank(H, W)
        CO.draw(buf, co, L, 45)
        assert buf[..., 3].max() > 0.5, f"{k} không vẽ ra gì"
    from thagent import icons3d as K3                      # kho icon 3D dùng chung + khung kính mờ + vệt sáng
    assert len(K3.index()) > 1000 and K3.find("house") and K3.path("trophy").exists(), "kho icon 3D thiếu"
    co = dict(id="g1", kind="icon_keyword", start=0, end=90, tone="gold", icon="3d:trophy", text="#1 BESTSELLER", sub="poetry", glass=True)
    L = CO.layout(co, anc, W, H)
    assert L["ok"], L.get("why")
    buf, gm = CO.blank(H, W), np.zeros((H, W), np.float32)
    CO.draw(buf, co, L, 20, gm)
    assert gm.max() > 0.5 and buf[..., 3].max() > 0.5, "khung kính không báo vùng làm mờ"
    k = [x for x in CO._leaves_scaled(co, L, 1.0) if x[4] == "main"]
    big = NS(callouts=[dict(id="x", kind="icon_keyword", start=0, end=90, text="CHỮ RẤT RẤT RẤT DÀI KHÔNG CÒN CHỖ NÀO " * 4)])
    errs = [m for sev, m in CO.check(big, [{"head_top": 0.1, "face_cx": 0.5, "face_cy": 0.4, "face_h": 0.45, "face_bottom": 0.8}] * 100,
                                     W, H, 30) if sev == "error"]
    assert errs, "chữ không còn chỗ (mặt chiếm khung) mà preflight không báo lỗi"
    thin = NS(text_groups=[], mg=[], fx=[], duration_frames=600, callouts=[dict(id="y", kind="big_number", text="7", start=0, end=60)])
    assert CO.density(thin, 30), "khoảng 18s không có chữ nổi bật mà không báo lỗi"
    return f"{len(args)} mẫu"


@case("th", "sân khấu Talking Head (dự án cũ): đủ kiểu vẽ được, chữ sau lưng chỉ hiện 1.5s, tự zoom + SFX lúc vào, không loé trắng")
def _stage():
    from types import SimpleNamespace as NS
    from thagent import stage as ST, callouts as CO
    anc = [{"face_cx": 0.5, "face_cy": 0.3, "face_h": 0.15}] * 400
    kw = {"giant_text": dict(text="FAKE"), "orbit_icons": dict(icons=["3d:star", "3d:f-books"]), "bokeh": {}, "marquee": dict(text="SALE"),
          "spotlight": {}, "big_number": dict(text="30%")}
    assert set(kw) == ST.KINDS, f"thiếu kiểu trong bài kiểm: {ST.KINDS - set(kw)}"
    sts = [dict(id=f"s{i}", kind=k, start=0, end=300, **a) for i, (k, a) in enumerate(kw.items())]
    for st in sts:
        b, f = CO.blank(1920, 1080), CO.blank(1920, 1080)
        ST.draw(st, 20, b, f, anc, 30, 300)
        assert max(b[..., 3].max(), f[..., 3].max()) > 0.1, f"{st['kind']} không vẽ ra gì"
        if st["kind"] in ST.FLASH_KINDS:
            b2 = CO.blank(1920, 1080)
            ST.draw(st, 50, b2, CO.blank(1920, 1080), anc, 30, 300)
            assert b2[..., 3].max() == 0, f"{st['kind']} hiện quá 1.5s"
    pl = NS(stage=sts, fx=[], duration_frames=300)
    assert ST.zoom_events(pl) and ST.sound_events(pl), "thiếu zoom / SFX lúc hiệu ứng vào"
    assert not ST.flash_events(pl), "còn loé trắng lúc hiệu ứng vào (giật mắt — đã bỏ)"
    assert not [m for sv, m in ST.check(NS(stage=sts[:1]), 30) if sv == "error"]
    return f"{len(kw)} kiểu"


@case("common", "kiểm nhanh trước – dựng sau: sửa một cảnh không dựng lại clip khác, có lỗi thì không mở trình duyệt, tua clip đúng khung")
def _verify_fast():
    import copy
    import numpy as np
    from thagent.hyper.overlay import _Reader
    from thagent.v2m import __main__ as M, hfbake, render as R
    d = WORK / "verify_fast"
    d.mkdir(parents=True, exist_ok=True)
    tx = lambda i, t: {"id": i, "type": "text", "text": t, "size": 90, "space": "screen", "x": 540, "y": 800, "color": "#FFFFFF"}
    bar = {**tx("bar", "THANH TIN SUỐT VIDEO"), "y": 1500}
    tl0 = {"canvas": {"width": 1080, "height": 1920, "fps": 30}, "duration_s": 60, "audio": {"path": "voice.wav"},
           "scenes": [{"id": f"S{k}", "start_s": 6.0 * k, "end_s": 6.0 * k + 6, "objects": [tx(f"o{k}", f"Cảnh số {k}")]} for k in range(10)]}

    def keys(t):
        tl = R.Timeline(copy.deepcopy(t), d)
        hfbake.bake(tl)
        return {R.hf_spec(tl, o)["job_id"] for o in tl.objs.values() if o["type"] == "hf"}
    a = keys(tl0)
    t1 = copy.deepcopy(tl0)
    t1["scenes"][0]["objects"].insert(0, {**bar, "id": "moi"})             # thêm một chữ vào cảnh ĐẦU → mọi số thứ tự phía sau đổi
    b = keys(t1)
    assert len(a) >= 3 and len(b - a) == 1, f"sửa một cảnh mà phải dựng lại {len(b - a)}/{len(b)} clip"
    # dòng chữ đứng yên suốt video → chỉ chụp lúc nó hiện ra, không chụp cả phút khung giống nhau; có chữ chạy theo lời → chụp đủ
    t2 = {**copy.deepcopy(tl0), "scenes": [{"id": "S0", "start_s": 0, "end_s": 60, "objects": [bar]}]}
    for wt, want in ((None, lambda c: c and c < 3), ([0.1, 20.0, 40.0, 50.0], lambda c: not c)):
        if wt:
            t2["scenes"][0]["objects"][0]["word_times"] = wt
        tl = R.Timeline(copy.deepcopy(t2), d)
        hfbake.bake(tl)
        c = next(o for o in tl.objs.values() if o["type"] == "hf").get("_clip_s")
        assert want(c), f"clip dòng chữ đứng yên: {c} s (word_times={wt})"
    # lớp hiện đúng giây 0: lệnh ẩn và lệnh hiện không được trùng thời điểm (GSAP giữ trạng thái ẩn → dòng nguồn mất hẳn)
    t3 = copy.deepcopy(t2)
    t3["scenes"][0]["objects"][0].pop("word_times", None)
    t3["scenes"][0]["events"] = [{"object_id": "bar", "action": "reveal", "start_s": 0, "end_s": 0.3, "style": "fade"}]
    tl = R.Timeline(t3, d)
    hfbake.bake(tl)
    js = next(o for o in tl.objs.values() if o["type"] == "hf")["spec"]["layers"][0]["js"]
    assert "{autoAlpha:0},0)" in js and "{autoAlpha:1.0},0.01)" in js, "lớp hiện từ giây 0 bị ẩn hẳn: " + js[-300:]
    # còn lỗi → không được mở trình duyệt / dựng clip
    old = M.validate, M._timeline, R.check_hf
    called = []
    try:
        M.validate = lambda p: [("error", "lỗi thử")]
        M._timeline = lambda p: R.Timeline(copy.deepcopy(tl0), d)
        R.check_hf = lambda *a, **k: called.append(1) or []
        iss = M._soat(d, deep=False)
        assert any(m == "lỗi thử" for _, m in iss) and len(iss) > 1, "phải báo gộp cả lỗi kế hoạch lẫn lỗi soát tĩnh trong một lần"
        assert not called and not (d / "hf_jobs").exists()
    finally:
        M.validate, M._timeline, R.check_hf = old
    # tua thẳng tới khung cần = đọc tuần tự
    mov = d / "dem.mov"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=108x192:r=30:d=8", "-c:v", "prores_ks", "-profile:v", "4444",
                    "-pix_fmt", "yuva444p10le", str(mov)], check=True)
    r1, r2 = _Reader(str(mov), 108, 192, 30), _Reader(str(mov), 108, 192, 30)
    seq = {i: r1.frame(i).copy() for i in range(0, 240)}
    for i in (200, 201, 15, 120, 239, 0):
        assert np.array_equal(r2.frame(i), seq[i]), f"tua tới khung {i} ra sai hình"
    assert np.array_equal(r2.frame(500), seq[239]), "quá cuối clip phải giữ khung cuối"
    r1.close(); r2.close()
    # hai lớp giống hệt nhau dựng song song → chỉ một lượt chạy tại một thời điểm
    import threading
    from thagent.hyper.job import Job
    now, peak = [0], [0]

    class J(Job):
        def _run(self, *a, **k):
            now[0] += 1; peak[0] = max(peak[0], now[0]); time.sleep(0.1); now[0] -= 1
            return {}
    tl = R.Timeline(copy.deepcopy(tl0), d)
    hfbake.bake(tl)
    sp = R.hf_spec(tl, next(o for o in tl.objs.values() if o["type"] == "hf"))
    ths = [threading.Thread(target=J(sp, d / "trung").run) for _ in range(3)]
    [t.start() for t in ths]; [t.join() for t in ths]
    assert peak[0] == 1, "hai lớp trùng nội dung dựng chồng lên nhau"
    return f"{len(b)} clip, sửa 1 cảnh dựng lại 1"


@case("th", "khung tự nhận theo clip gốc (ngang → 1920×1080 không kéo dãn) + Motion Graphics bản mới (HyperFrames, dọc & ngang, qua bộ kiểm)")
def _frame_mg2():
    from types import SimpleNamespace as NS
    from thagent import pipeline as Pp, mg2 as M
    assert Pp.frame_of(NS(width=1920, height=1080, rotation=0)) == (1920, 1080)
    assert Pp.frame_of(NS(width=1920, height=1080, rotation=90)) == (1080, 1920), "video điện thoại xoay 90° phải là khung dọc"
    assert Pp.frame_of(NS(width=1080, height=1920, rotation=0)) == (1080, 1920)
    src = WORK / "landscape.mp4"                       # clip ngang từ fixture → proxy 1920×1080, kế hoạch 1920×1080
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(FIX / "presenter.mp4"), "-t", "4", "-vf",
                    "scale=-2:1080,pad=1920:1080:(ow-iw)/2:0", "-c:a", "copy", str(src)], check=True)
    pid = "e2e_land"
    Pp.PROJECTS = Path(os.environ["CCUT_PROJECTS"])
    shutil.rmtree(Pp.PROJECTS / pid, ignore_errors=True)
    c = Pp.Ctx(pid, log=lambda m: None)
    Pp.step_ingest(c, str(src))
    w, h = probe(c.project.proxy)["w"], probe(c.project.proxy)["h"]
    assert (w, h) == (1920, 1080) and c.project.style.get("frame") == [1920, 1080], f"proxy {w}x{h} — clip ngang phải dựng khung ngang"
    from thagent.schema import Plan                     # design.py tạo Plan() mặc định dọc → nạp/lưu phải tự theo khung dự án (lỗi 2.1.0: video sọc)
    c.project.plan = Plan(); c.save()
    assert (Pp.Ctx(pid).project.plan.width, Pp.Ctx(pid).project.plan.height) == (1920, 1080), "kế hoạch không theo khung ngang"
    kinds = {"chart": dict(value_from=5, value_to=64, label="tăng", title="Doanh thu", icon="3d:chart", bg="charcoal"),
             "chips": dict(items=[{"icon": "3d:f-fire", "text": "Sưởi ấm"}, {"icon": "3d:f-snowflake", "text": "Làm mát"}])}
    pl = NS(mg2=[], mg=[], duration_frames=900, width=1080, height=1920, fps=30)
    pl.mg2 = [dict(id="x", kind="chart", start=0, end=90, bg="rối"), dict(id="z", kind="chart", start=100, end=130, bg="dots")]
    errs = [m for sv, m in M.check(pl, 30, need_rhythm=False) if sv == "error"]
    assert any("nền" in m for m in errs) and any("2.5–8s" in m for m in errs), f"không bắt nền sai / cảnh quá ngắn: {errs}"
    pl.mg2 = [dict(id="y", kind="chart", start=60, end=150, bg="charcoal")]
    assert [m for sv, m in M.check(pl, 30) if "không có Motion Graphics" in m], "nói > 12s không MG mà không báo"
    if not hyper_ready():
        return "khung OK · bỏ qua render MG2 (HyperFrames chưa sẵn sàng)"
    from thagent.hyper.job import Job
    n = 0
    for k, a in kinds.items():
        for W, H in ((1080, 1920), (1920, 1080)):
            out = WORK / "mg2" / f"{k}_{W}.mov"
            Job(M.spec(NS(width=W, height=H, fps=30), dict(id=f"{k}{W}", kind=k, start=0, end=90, tone="gold", **a), out), WORK / "mg2_jobs").run(
                progress=lambda m: None)
            p = probe(out)
            assert (p["w"], p["h"]) == (W, H), f"MG2 {k} {W}x{H}: ra {p['w']}x{p['h']}"
            n += 1
    return f"khung ngang OK · {n} cảnh MG2 qua bộ kiểm"


@case("voice", "giọng đọc: tải model ghim phiên bản → giọng có sẵn đọc Việt + Anh → nhân bản giọng từ video (bắt buộc xác nhận quyền) → đọc bằng giọng nhân bản")
def _voice():
    import soundfile as sf
    from thagent import voice as V
    for k in range(3):                                   # máy chủ tải model đôi khi giới hạn lượt → thử lại
        try:
            V.download()
            break
        except V.VoiceError:
            if k == 2:
                raise
            time.sleep(30 * (k + 1))
    assert V.ready(), "chưa tải xong bộ giọng đọc"
    ids = [v["id"] for v in V.voices()]
    assert V.DEFAULT in ids, ids
    out = WORK / "voice"
    w = V.say("Giá căn hộ 3,5 tỷ đồng. Welcome to C-Cut.", V.DEFAULT, out / "preset.wav", 1.1)
    x, sr = sf.read(str(w))
    assert sr == V.SR and 1.0 < len(x) / sr < 15, f"giọng có sẵn đọc sai độ dài {len(x) / sr:.1f}s"
    try:
        V.clone(FIX / "presenter.mp4", "Giọng kiểm thử", consent=False)
        raise AssertionError("nhân bản không cần xác nhận quyền")
    except V.VoiceError:
        pass
    c = V.clone(FIX / "presenter.mp4", "Giọng kiểm thử", consent=True)
    assert c["id"] in [v["id"] for v in V.voices()] and 4.0 <= c["ref_seconds"] <= 8.0, c
    text = "Đây là giọng được nhân bản từ đoạn video mẫu, đọc một câu đủ dài để so sánh chất giọng với người nói gốc."
    enc = V.engine().engine.speaker_encoder
    emb = lambda f: enc.embed(*sf.read(str(f)))
    cos = lambda a, b: float(a @ b / (abs(a @ a) ** 0.5 * abs(b @ b) ** 0.5))
    src = enc.embed(V._load_audio(FIX / "presenter.mp4")[: V.SR * 30], V.SR)
    sim = cos(emb(V.say(text, c["id"], out / "clone.wav")), src)
    other = cos(emb(V.say(text, V.DEFAULT, out / "default.wav")), src)
    V.remove(c["id"])
    assert sim > other + 0.1, f"giọng nhân bản không giống giọng gốc hơn giọng có sẵn (nhân bản {sim:.2f} · giọng có sẵn {other:.2f})"
    return f"giọng có sẵn + nhân bản (độ giống {sim:.2f}, giọng khác {other:.2f})"


@case("voice", "Text to Video: tách file nhiều kịch bản → đọc thành giọng tốc độ 1.1 → mốc từng từ đúng chữ kịch bản; dùng lại hình chỉ khi nói đúng vật")
def _t2v():
    import soundfile as sf
    from thagent import t2v as TV, entities as E
    vids = TV.split("Video 1: Son\nBạn đã thử cây son kem lì này chưa? Đầu cọ mềm, tán đều chỉ một lần quẹt.\n\n"
                    "Video 2: Nhà\nThời lượng: 30s\nCăn hộ hai phòng ngủ rộng bảy mươi lăm mét vuông, cách trung tâm mười lăm phút đi xe.")
    assert [v["title"] for v in vids] == ["Video 1: Son", "Video 2: Nhà"] and "Thời lượng" not in vids[1]["text"], vids
    p = WORK / "t2v"
    shutil.rmtree(p, ignore_errors=True)
    m = TV.prepare(p, vids[0]["text"], "nam_huong_dan", progress=lambda x: None)
    tr = json.loads((p / "transcript.json").read_text(encoding="utf-8"))
    x, sr = sf.read(str(p / "voice.wav"))
    assert abs(len(x) / sr - tr["duration_s"]) < 0.1 and m["speed"] == 1.1, m
    assert " ".join(w["text"] for w in tr["words"]) == " ".join(s["text"] for s in TV.sentences(vids[0]["text"])), "phụ đề không đúng chữ kịch bản"
    assert all(a["start"] <= b["start"] + 0.01 for a, b in zip(tr["words"], tr["words"][1:])), "mốc từ không tăng dần"
    # dùng lại clip: được khi cảnh nói lại đúng vật, lỗi khi nói ý khác
    (p / "assets_web").mkdir(exist_ok=True)
    import numpy as np
    from PIL import Image
    Image.fromarray(np.zeros((8, 8, 3), np.uint8)).save(p / "assets_web" / "i_dau_co.jpg")
    (p / "assets_web" / "illus_sources.json").write_text(json.dumps({"i_dau_co.jpg": "https://x.vn/a"}))
    (p / "assets_web" / "illus_check.json").write_text(json.dumps({"i_dau_co.jpg": {"noi_dung_anh": "cận cảnh đầu cọ son", "vat": "đầu cọ son"}}, ensure_ascii=False), encoding="utf-8")
    (p / "entities.json").write_text("[]")
    ws = [("đầu", 1.0), ("cọ", 1.2), ("mềm", 1.4), ("đầu", 5.0), ("cọ", 5.2), ("vát", 5.4), ("giá", 9.0), ("rẻ", 9.2)]
    sc = lambda i, a, b: {"id": i, "t0": a, "t1": b, "text": "", "images": [{"file": "i_dau_co.jpg", "label": "", "real": False}]}
    errs = lambda scenes: [m for sv, m in E.check(p, ws, scenes, lambda im: im["real"]) if sv == "error" and "dùng lại" in m]
    assert not errs([sc("A", 0.5, 3), sc("B", 4.6, 7)]), "nói lại đầu cọ mà không cho dùng lại clip"
    assert errs([sc("A", 0.5, 3), sc("C", 8.6, 10)]), "nói ý khác mà vẫn cho chèn lại clip đầu cọ"
    return f"{len(vids)} video tách đúng · giọng {m['duration_s']:.1f}s · chống lặp hình đúng ngữ cảnh"


@case("common", "giọng Việt đọc tên tiếng Anh: tên lạ (Harvard, Zuckerberg, Moskovitz) đọc theo phát âm, không đánh vần; tên lạ không giao cho VieNeu")
def _en_names():
    from thagent import voice_en as EN
    lex = EN._lex()
    letters = {EN._pick(lex[c]) for c in "RVDS" if c in lex}            # tên chữ cái: "ɑɹ", "vi", "di", "ɛs"
    for w, want in (("Harvard", "hɑɹvɑɹd"), ("Zuckerberg", "zʌkɜɹbɜɹɡ"), ("Moskovitz", "mɑskɑvɪts")):
        ph = EN.phonemes(w).replace("ˈ", "").replace("ˌ", "")
        assert ph == want, f"{w} → {ph} (muốn {want})"
    assert "vi" not in EN.phonemes("Harvard"), "Harvard còn đánh vần chữ V"
    assert EN.phonemes("CEO").count(" ") == 2, "viết tắt CEO phải đánh vần"
    from thagent.vi_norm import tts_text
    t = tts_text("Dán link bài báo, chọn Text to Video, đăng TikTok và YouTube, sinh viên Harvard.")
    assert "linh" in t and "tếch tu vi đê ô" in t and "tích tốc" in t and "diu túp" in t and "Harvard" in t, f"từ thông dụng chưa đọc kiểu Việt: {t}"
    seg = EN.split_mixed("Zuckerberg ra mắt Thefacebook.")
    assert ("en", "Zuckerberg") in seg, f"tên lạ bị giao cho VieNeu: {seg}"
    return f"{len(letters)} tên chữ cái không lọt vào tên riêng · {seg}"


@case("common", "Talking Head: kế hoạch chỉ ghi tên ảnh logo → app tự tìm trong dự án, không ra cảnh trống")
def _logo_path():
    from thagent import pipeline as PL, schema as SC
    p = PL.PROJECTS / "e2e_logo"
    shutil.rmtree(p, ignore_errors=True)
    (p / "assets_web").mkdir(parents=True)
    (p / "assets_web" / "logo_x.png").write_bytes(b"x")
    c = PL.Ctx("e2e_logo")
    c.project.plan = SC.Plan(mg2=[{"id": "a", "kind": "brand", "logo": "logo_x.png", "items": [{"icon": "assets_web/logo_x.png"}, {"icon": "3d:star"}, {"icon": "khong_co.png"}]}])
    c.save()
    m = PL.Ctx("e2e_logo").project.plan.mg2[0]
    shutil.rmtree(p, ignore_errors=True)
    du = str((p / "assets_web" / "logo_x.png").resolve())
    assert m["logo"] == du and [i["icon"] for i in m["items"]] == [du, "3d:star", "khong_co.png"], m
    return "tên tệp / đường dẫn ngắn đều ra đủ"


@case("common", "từ mượn (link, video, deadline, feedback…) mọi giọng Việt đọc kiểu Việt, không chêm giọng Anh; “bên kia” không thành hãng xe; tên riêng giữ nguyên")
def _viet_hoa():
    from thagent import viet_hoa as VH, vi_norm as N, voice as V, voice_en as EN
    sai = [(k, v) for d in (VH.MUON, N.WORDS) for k, v in d.items() for x in v.split() if not N.is_vi_syllable(x) and k in VH.MUON]
    assert not sai, f"bảng từ mượn có chữ không phải âm tiết Việt: {sai[:5]}"
    anh = lambda t: [x for l, x in EN.split_mixed(t) if l == "en"]
    for t in ("Dán đường link bài báo rồi xem video ở bên kia sông.", "Deadline của team là ngày mai, nhớ gửi feedback cho khách.",
              "Shop có combo mới, freeship toàn quốc, đặt online trên website.", "Budget nhỏ vẫn làm được podcast, caffeine không phải thuốc."):
        r = N.tts_text(t)
        assert not anh(r), f"còn chêm giọng Anh: {anh(r)} ← {t}"
        assert N.tts_text(r) == r, f"đọc hai lần ra khác nhau: {r}"
    assert "bên kia sông" in N.tts_text("Rồi bên kia sông."), "“bên kia” bị đọc thành hãng xe"
    assert "một trên năm trăm" in N.tts_text("công bố quy hoạch 1/500") and "ngày mười lăm tháng một" in N.tts_text("khởi công ngày 15/1")
    for t in ("Sinh viên Harvard rất giỏi.", "Tổng thống Trump và Zuckerberg gặp nhau."):
        assert N.tts_text(t) == t, f"tên riêng bị Việt hoá: {N.tts_text(t)}"
    goc, nhan = V._vieneu, []                                 # "Đọc thử", nhân bản giọng, video… đều qua V.say → phải Việt hoá ngay trong đó
    V._vieneu = lambda t, d: (nhan.append(t), __import__("numpy").full(V.SR, 0.1, "float32"))[1]
    try:
        giong = [v["id"] for v in V.voices() if not v["id"].startswith("en_")]
        for g in giong:
            V.say("Dán link rồi xem video bên kia.", g, WORK / "viet_hoa.wav", 1.0)
    finally:
        V._vieneu = goc
    assert len(nhan) == len(giong) and all(x == "Dán linh rồi xem vi đê ô bên kia." for x in nhan), nhan
    return f"{len(VH.MUON)} từ mượn · {len(giong)} giọng Việt"


@case("common", "đa ngôn ngữ: tự nhận tiếng Anh/Trung khi chép lời, ghi language.json, font Noto + vẽ chữ Trung/Ả Rập/Thái, nhãn ảnh đúng ngôn ngữ")
def _multilang():
    import numpy as np
    from thagent import fonts as FT, transcribe as TR, typography as TY
    from thagent.v2m import draw as D
    got = {}
    old = os.environ.get("CCUT_LANG")               # đọc TRƯỚC: FT.set_language bên dưới cũng đổi biến này
    for lang in ("en", "zh"):
        wav = WORK / f"speech_{lang}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(FIX / f"speech_{lang}.mp3"), "-ac", "1", "-ar", "16000", str(wav)], check=True)
        ws, _ = TR.transcribe(str(wav), language=None)
        assert ws and TR.LAST["language"] == lang, f"không nhận ra {lang}: {TR.LAST}"
        p = WORK / f"ml_{lang}"
        FT.set_language(p, TR.LAST["language"])
        assert json.loads((p / "language.json").read_text())["language"] == lang
        got[lang] = len(ws)
    try:
        for lang, text in (("zh", "房地产 价格 太高"), ("ar", "أسعار العقارات"), ("th", "ราคา บ้าน")):
            os.environ["CCUT_LANG"] = lang
            path, _ = FT.pick("Montserrat-VF.ttf", 700)
            assert "Noto" in path and Path(path).exists(), f"{lang}: chưa có font Noto ({path})"
            spr = TY._sprite(text, list(TY.FONT_ROLES)[0], 48, "#ffffff", 0.0, 0.0)
            assert spr[..., 3].max() > 0.5, f"{lang}: vẽ chữ rỗng"
            w, _, _ = D.word_sprite(text.split()[0], "display", 48, "#ffffff", 0, 0)
            assert w[..., 3].max() > 0.5, f"{lang}: vẽ từ rỗng"
        os.environ["CCUT_LANG"] = "zh"
        assert FT.clean("房 地 产 价格") == "房地产价格" and FT.label() == "示意图"
        os.environ["CCUT_LANG"] = "en"
        assert FT.label(True) == "Actual image" and FT.clean("a b") == "a b"
    finally:
        os.environ["CCUT_LANG"] = old or "vi"
    return f"en {got['en']} từ · zh {got['zh']} từ · vẽ chữ Trung/Ả Rập/Thái"


@case("common", "API app (FastAPI): trang chính, thiết lập, trạng thái, kênh")
def _api():
    from thagent.server import app
    try:
        from fastapi.testclient import TestClient
        c = TestClient(app)
    except Exception:                      # bản đóng gói không kèm httpx → chạy server thật, gọi HTTP
        import threading
        import urllib.request
        import uvicorn

        class _R:
            def __init__(self, code, body):
                self.status_code, self.text = code, body

            def json(self):
                return json.loads(self.text)

        srv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8799, log_level="error"))
        threading.Thread(target=srv.run, daemon=True).start()
        for _ in range(100):
            if srv.started:
                break
            time.sleep(0.1)

        import http.cookiejar
        import urllib.error

        class _C:                            # giữ cookie phiên của giao diện (API chặn lệnh không có cookie / khoá)
            def __init__(self, cookies=True):
                hs = [urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())] if cookies else []
                self.op = urllib.request.build_opener(*hs)

            def _do(self, method, path, body=None, headers=None):
                req = urllib.request.Request("http://127.0.0.1:8799" + path, method=method, headers=dict(headers or {}),
                                             data=None if body is None else json.dumps(body).encode())
                if body is not None:
                    req.add_header("content-type", "application/json")
                try:
                    with self.op.open(req, timeout=60) as r:
                        return _R(r.status, r.read().decode("utf-8"))
                except urllib.error.HTTPError as e:
                    return _R(e.code, e.read().decode("utf-8"))

            def get(self, path, headers=None):
                return self._do("GET", path, headers=headers)

            def post(self, path, json=None, headers=None):
                return self._do("POST", path, json if json is not None else {}, headers)

            def put(self, path, json=None, headers=None):
                return self._do("PUT", path, json if json is not None else {}, headers)

            def delete(self, path, headers=None):
                return self._do("DELETE", path, headers=headers)
        c = _C()
        c.raw = _C(cookies=False)
    out = {}
    raw = getattr(c, "raw", None)
    if raw is None:                          # TestClient: client riêng không cookie = phần mềm ngoài
        from fastapi.testclient import TestClient
        raw = TestClient(app)
    assert raw.get("/api/ccut/state").status_code == 401, "API phải chặn lệnh không có khoá"
    for path in ("/", "/api/ccut/setup", "/api/ccut/state", "/api/ccut/channels", "/api/ccut/workspace"):
        r = c.get(path)
        assert r.status_code == 200, f"GET {path} → {r.status_code} {r.text[:300]}"
        out[path] = r.status_code
    st = c.get("/api/ccut/setup").json()
    os.environ["CCUT_PROJECTS"] = str(WORK / "projects")      # server đặt lại CCUT_PROJECTS theo thư mục đang mở — trả về cho các mục sau
    assert "hyperframes" in st, "thiết lập thiếu mục HyperFrames"
    html = c.get("/").text
    for k in ("rvCat", "cong_nghe", "my_pham", "am_thuc", "instHF", "apiKeys"):
        assert k in html, f"giao diện thiếu {k}"
    # khoá API: tạo → phần mềm ngoài gọi được; tắt API → 403; đổi / xoá khoá → khoá cũ 401; ngoài không quản lý khoá được
    k = c.post("/api/ccut/apikeys", json={"name": "E2E"}).json()["created"]
    H = {"X-CCut-Key": k["key"], "X-CCut-Client": "E2E"}
    assert raw.get("/api/ccut/state", headers=H).status_code == 200, "khoá đúng phải gọi được"
    assert raw.get("/api/ccut/apikeys", headers=H).status_code == 403, "phần mềm ngoài không được xem khoá"
    c.put("/api/ccut/apikeys", json={"enabled": False})
    assert raw.get("/api/ccut/state", headers=H).status_code == 403, "API tắt phải chặn"
    c.put("/api/ccut/apikeys", json={"enabled": True})
    k2 = c.post(f"/api/ccut/apikeys/{k['id']}/rotate").json()["created"]
    assert raw.get("/api/ccut/state", headers=H).status_code == 401, "khoá cũ sau khi đổi phải hết hiệu lực"
    assert raw.get("/api/ccut/state", headers={"X-CCut-Key": k2["key"]}).status_code == 200, "khoá mới phải dùng được"
    c.delete(f"/api/ccut/apikeys/{k['id']}")
    assert raw.get("/api/ccut/state", headers={"X-CCut-Key": k2["key"]}).status_code == 401, "khoá đã xoá phải hết hiệu lực"
    return f"{len(out)} endpoint · khoá API tạo/đổi/xoá/tắt đúng"


# ===================== HyperFrames =====================
@case("hyper", "doctor + spec chặn spotlight không có track + render lớp phủ + lưu đệm + huỷ + timeout")
def _hyper():
    if not hyper_ready():
        from thagent.capabilities import prompt_block, _CACHE
        _CACHE.pop("hyperframes", None)
        assert "CHƯA SẴN SÀNG" in prompt_block("review-editor"), "HF không sẵn sàng nhưng prompt không báo"
        return f"BỎ QUA render (HyperFrames chưa cài: {CTX['hyper'].get('problems')}) — đã kiểm báo 'chưa sẵn sàng'"
    from thagent.hyper import spec as S
    from thagent.hyper.job import Job, HyperError, cancel
    bad = S.normalize({"width": 1080, "height": 1920, "duration": 2, "output": {"path": str(WORK / "x.mov")},
                       "layers": [{"type": "spotlight", "start": 0, "duration": 2}]})
    assert any("bám vật" in m for lv, m in S.validate(bad) if lv == "error"), "spotlight không track phải là lỗi"
    out = WORK / "hyper" / "ov.mov"
    sp = {"job_id": "e2e-ov", "width": 1080, "height": 1920, "fps": 30, "duration": 2, "output": {"path": str(out), "format": "mov"},
          "layers": [{"type": "text", "text": "Kiểm thử tiếng Việt: ắ ằ ẳ ẵ ặ ữ", "font": "black", "size": 60, "stroke": 5, "x": "50%",
                      "y": "20%", "max_w": 900, "start": 0, "duration": 2},
                     {"type": "spotlight", "start": 0.1, "duration": 1.8, "track": [{"t": 0, "x": 300, "y": 800, "w": 300, "h": 260},
                                                                                    {"t": 1.8, "x": 420, "y": 860, "w": 300, "h": 260}]},
                     {"type": "callout", "text": "Nhãn", "start": 0.2, "duration": 1.7, "target_track": [{"t": 0, "x": 450, "y": 800},
                                                                                                         {"t": 1.7, "x": 570, "y": 860}]},
                     {"type": "table", "title": "So sánh", "cols": ["A", "B"], "rows": [["Pin", "5.000", "4.500"]], "win": [1],
                      "x": "50%", "y": 1400, "start": 0.2, "duration": 1.8},
                     {"type": "bars", "items": [{"label": "1", "value": 2}, {"label": "2", "value": 4}], "x": "50%", "y": 1150,
                      "w": 600, "h": 300, "start": 0.3, "duration": 1.7}]}
    st = Job(sp, WORK / "hyper" / "jobs").run(progress=lambda m: None)
    q = expect_video(out, 1080, 1920, 2.0, audio=False, tol=0.05)
    assert q["pix"].startswith("yuva"), f"mov không có alpha ({q['pix']})"
    t0 = time.time()
    st2 = Job(sp, WORK / "hyper" / "jobs").run(progress=lambda m: None)
    assert time.time() - t0 < 5 and st2["status"] == "done", "chạy lại không dùng kết quả lưu đệm"
    # huỷ: job 20s, huỷ khi đang render
    long = dict(sp, job_id="e2e-cancel", duration=20, output={"path": str(WORK / "hyper" / "long.mov"), "format": "mov"},
                layers=[dict(sp["layers"][0], duration=20)])
    j = Job(long, WORK / "hyper" / "jobs")
    import threading

    def killer():
        for _ in range(600):
            time.sleep(0.5)
            if j.state().get("stage") == "render" and j.state().get("pid"):
                time.sleep(2); cancel(j.dir); return
    threading.Thread(target=killer, daemon=True).start()
    try:
        j.run(progress=lambda m: None, check=False)
        raise AssertionError("huỷ không có tác dụng")
    except HyperError as e:
        assert "huỷ" in str(e), f"lỗi khác khi huỷ: {e}"
    assert j.state()["status"] == "cancelled"
    # timeout
    j2 = Job(dict(long, job_id="e2e-timeout"), WORK / "hyper" / "jobs")
    try:
        j2.run(progress=lambda m: None, check=False, timeout=3)
        raise AssertionError("timeout không có tác dụng")
    except HyperError as e:
        assert "thời gian" in str(e), f"lỗi khác khi quá giờ: {e}"
    return f"render 2s ok, cache ok, huỷ ok, timeout ok ({st['probe']['pix_fmt']})"


@case("hyper", "máy dựng kẹt, không chịu dừng: quá giờ / huỷ thì app buộc dừng cả cây tiến trình, không treo")
def _hyper_ket():
    # 31/12: máy Mac chip M trên GitHub đứng gần 6 tiếng vì app chỉ xin dừng rồi đợi mãi
    import threading
    import psutil
    from thagent.hyper import runtime as RT
    from thagent.hyper.job import HyperError, Job, cancel
    d = WORK / "hyper_ket"; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    ket = ("import signal,subprocess,sys,time,os\n"
           "if os.name!='nt': signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
           "if 'con' not in sys.argv: subprocess.Popen([sys.executable, __file__, 'con'], **({} if os.name=='nt' else {'start_new_session': True}))\n"
           "open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pid_%d' % os.getpid()), 'w').close()\n"
           "print('dang ve', flush=True)\ntime.sleep(600)\n")
    (d / "ket.py").write_text(ket, encoding="utf-8")
    goc, RT.cli_cmd = RT.cli_cmd, lambda: [sys.executable, str(d / "ket.py")]
    try:
        for kieu in ("quá giờ", "huỷ"):
            for f in d.glob("pid_*"): f.unlink()
            j = Job({"job_id": f"ket-{len(kieu)}", "width": 320, "height": 320, "fps": 30, "duration": 1, "output": {"path": str(d / "ra.mov"), "format": "mov"}, "layers": []}, d / "jobs")
            j.dir.mkdir(parents=True, exist_ok=True)
            j._save(status="running")

            def dung():
                for _ in range(300):
                    time.sleep(.2)
                    if len(list(d.glob("pid_*"))) == 2:
                        cancel(j.dir); return
            if kieu == "huỷ":
                threading.Thread(target=dung, daemon=True).start()
            t0 = time.time()
            try:
                j._render(d, d / "ra.mov", 20 if kieu == "quá giờ" else 300, lambda m: None)
                raise AssertionError("máy dựng kẹt mà vẫn báo xong")
            except HyperError as e:
                assert ("thời gian" if kieu == "quá giờ" else "huỷ") in str(e), e
            assert time.time() - t0 < 75, f"{kieu}: đợi quá lâu ({time.time() - t0:.0f} giây)"
            pids = [int(f.name[4:]) for f in d.glob("pid_*")]
            assert len(pids) == 2, f"bài thử chưa dựng đủ hai tiến trình: {pids}"
            time.sleep(.5)
            con = [p for p in pids if psutil.pid_exists(p) and psutil.Process(p).status() != psutil.STATUS_ZOMBIE]
            assert not con, f"{kieu}: còn tiến trình sót lại {con}"
    finally:
        RT.cli_cmd = goc


@case("hyper", "lệnh CLI: validate, render, status, render-dir")
def _hyper_cli():
    if not hyper_ready():
        return "BỎ QUA (HyperFrames chưa cài)"
    (WORK / "hyper").mkdir(parents=True, exist_ok=True)
    spf = WORK / "hyper" / "cli_spec.json"
    spf.write_text(json.dumps({"job_id": "e2e-cli", "width": 1920, "height": 1080, "fps": 30, "duration": 1.5,
                               "background": "#0A1626", "output": {"path": "cli_out.mp4", "format": "mp4"},
                               "layers": [{"type": "text", "text": "Ngang 16:9 — chữ Việt", "size": 72, "x": "50%", "y": "50%",
                                           "start": 0, "duration": 1.5, "enter": {"type": "up"}}]}, ensure_ascii=False), encoding="utf-8")
    run("thagent.hyper", "validate", spf)
    out = run("thagent.hyper", "render", spf, timeout=900)
    d, _ = json.JSONDecoder().raw_decode(out[out.index("{"):])
    assert d["ok"], out[-1500:]
    expect_video(WORK / "hyper" / "cli_out.mp4", 1920, 1080, 1.5, audio=False, tol=0.05)
    st = run("thagent.hyper", "status", Path(d["log"]).parent)
    assert '"done"' in st
    rd = run("thagent.hyper", "render-dir", Path(d["log"]).parent / "project", "--output", WORK / "hyper" / "dir.mov", timeout=900)
    assert (WORK / "hyper" / "dir.mov").exists(), rd[-800:]
    return "4 lệnh"


# ===================== Voice to Motion =====================
@case("v2m", "init → words → clean/restore → speed → check → stills → render dọc + ngang (+ lớp HyperFrames)")
def _v2m():
    P = WORK / "v2m"
    shutil.rmtree(P, ignore_errors=True)
    run("thagent.v2m", "init", FIX / "voice_vi.mp3", P, timeout=1800)
    w = run("thagent.v2m", "words", P)
    assert "@" in w, "không có lời"
    run("thagent.v2m", "clean", P, timeout=900)
    run("thagent.v2m", "restore", P)
    run("thagent.v2m", "speed", P, "1.0")
    D = float(json.loads((P / "transcript.json").read_text(encoding="utf-8")).get("duration_s") or 13.1)
    use_hf = hyper_ready()
    for fmt, (W, H) in {"9x16": (1080, 1920), "16x9": (1920, 1080)}.items():
        objs, evs = [], []
        beats = [x * D / 6 for x in range(6)]
        for k, t in enumerate(beats):
            objs.append({"id": f"t{k}", "type": "text", "text": ["Phở bò", "Nước dùng trong", "Rau thơm", "Bánh phở mềm", "45.000đ", "Mở cửa 6 giờ"][k],
                         "font": "display", "size": 90 if fmt == "9x16" else 80, "space": "screen", "x": W / 2, "y": H * 0.3})
            evs += [{"object_id": f"t{k}", "action": "reveal", "start_s": round(t + 0.05, 2), "end_s": round(t + 0.45, 2), "style": "up"},
                    {"object_id": f"t{k}", "action": "hide", "start_s": round(t + D / 6 - 0.3, 2), "end_s": round(t + D / 6 - 0.05, 2), "style": "fade"}]
        objs.append({"id": "cnt", "type": "counter", "value": 0, "suffix": "đ", "font": "display", "size": 80, "space": "screen",
                     "x": W / 2, "y": H * 0.55, "color": "#F5C443"})
        evs += [{"object_id": "cnt", "action": "reveal", "start_s": 0.2, "end_s": 0.6, "style": "fade"},
                {"object_id": "cnt", "action": "count", "start_s": 0.6, "end_s": 2.0, "to": {"value": 45000}}]
        if use_hf:
            objs.append({"id": "hfl", "type": "hf", "spec": {"layers": [
                {"type": "bars", "items": [{"label": "Sáng", "value": 3}, {"label": "Trưa", "value": 5}, {"label": "Tối", "value": 4}],
                 "x": "50%", "y": "78%" if fmt == "9x16" else "75%", "w": 700, "h": 320, "start": 0.3, "duration": D - 0.6},
                {"type": "shape", "shape": "circle", "fill": "rgba(51,209,224,.2)", "w": 200, "h": 200, "x": "15%", "y": "15%",
                 "start": 0, "duration": D - 0.1, "keyframes": [{"t": 0, "x": "15%", "y": "15%"}, {"t": D - 0.2, "x": "25%", "y": "20%"}]}]}})
        tl = {"project_id": "e2e", "version": 1, "audio": {"path": "voice.mp3", "duration_s": D, "preserve_timing": True},
              "canvas": {"width": W, "height": H, "fps": 30, "format": fmt},
              "theme": {"bg": "#0A1626", "text": "#FFFFFF", "muted": "#9FB0C6", "accent": "#F5C443", "alt": "#33D1E0"},
              "scenes": [{"id": "S01", "start_s": 0, "end_s": D, "objects": objs, "events": evs}], "assets": [], "limitations": []}
        (P / f"timeline_{fmt}.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.copy2(P / "timeline_9x16.json", P / "timeline.json")
    chk = run("thagent.v2m", "check", P, timeout=900, ok_codes=(0, 1))
    assert "0 lỗi" in chk, chk[-1500:]
    run("thagent.v2m", "stills", P, "1", "5", timeout=900)
    run("thagent.v2m", "render", P, "both", timeout=3600)
    outs = {f: next(P.glob(f"*_{f}.mp4"), None) for f in ("9x16", "16x9")}
    expect_video(outs["9x16"], 1080, 1920, D, tol=0.4)
    expect_video(outs["16x9"], 1920, 1080, D, tol=0.4)
    v = sorted((P / "versions").glob("v*"))[-1]
    for f in ("9x16", "16x9"):
        qa = json.loads((v / f"qa_{f}.json").read_text(encoding="utf-8"))
        assert not qa.get("errors"), f"QA v2m {f}: {qa.get('errors')}"
    return f"{D:.1f}s × 2 tỷ lệ{' + HyperFrames' if use_hf else ''}"


@case("v2m", "Voice to Motion: mẫu MG bố cục + chuyển động (s.mg), nền đơn giản, icon 3D — check 0 lỗi + dựng dọc/ngang")
def _v2m_mg():
    P = WORK / "v2m_mg"
    shutil.rmtree(P, ignore_errors=True)
    run("thagent.v2m", "init", FIX / "voice_vi.mp3", P, timeout=1800)
    from thagent.v2m.kit import Kit
    for fmt in ("9x16", "16x9"):
        K = Kit(P, fmt)
        D = K.T
        q = D / 4                                                    # mỗi cảnh ≤ 6 giây, một mẫu MG
        s = K.scene(0, q, "a", bg={"style": "spot", "color": "#FF8C28", "color2": "#2a1206"})
        s.title("PHỞ BÒ", 0.1)
        s.mg("chips", 0.8, q - 0.1, items=[{"icon": "3d:f-steaming-bowl", "text": "Nước dùng trong"}, {"icon": "3d:f-cut-of-meat", "text": "Ngọt vị xương"}],
             at=[0.9, 1.6])
        s = K.scene(q, 2 * q, "b")
        s.mg("compare", q + 0.1, 2 * q - 0.1, a={"value": "30k", "sub": "trước"}, b={"value": "45k", "sub": "nay"})
        s = K.scene(2 * q, 3 * q, "c", bg={"style": "charcoal"})
        s.mg("money", 2 * q + 0.1, 3 * q - 0.1, value_from=30000, value_to=45000, decimals=0, unit="đ", title="Một tô phở bò", badge="6:00",
             icon="3d:f-steaming-bowl")
        s = K.scene(3 * q, D, "d")
        s.mg("checklist", 3 * q + 0.1, D - 0.1, title="ĐÚNG VỊ", items=["Rau thơm", "Bánh mềm"], at=[3 * q + 0.6, 3 * q + 1.5])
        K.save()
    shutil.copy2(P / "timeline_9x16.json", P / "timeline.json")
    (P / "y_tuong.md").write_text("Motif: tô phở bốc khói, chữ viết tay bảng giá quán.\n", encoding="utf-8")
    for fmt in ("9x16", "16x9"):
        chk = run("thagent.v2m", "check", P, fmt, timeout=900, ok_codes=(0, 1))
        assert "0 lỗi" in chk, chk[-1200:]
    if not hyper_ready():
        return "check OK · bỏ qua dựng (HyperFrames chưa sẵn sàng)"
    run("thagent.v2m", "render", P, "both", timeout=3600)
    for f, (W, H) in (("9x16", (1080, 1920)), ("16x9", (1920, 1080))):
        expect_video(next(P.glob(f"*_{f}.mp4")), W, H, None, tol=0.4)
    return "2 tỷ lệ + mẫu MG + nền đơn giản"


@case("common", "tự tải giọng đọc + chép lời: mất mạng tự thử lại, video đợi rồi chạy tiếp, bấm Dừng được, đầy ổ báo rõ, tải dở không tính là xong")
def _autodl():
    import threading
    from thagent import autodl as A, voice as V
    d = WORK / "autodl"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    keep = {k: getattr(A, k) for k in ("_have", "_complete", "_fetch", "_dir_bytes", "_space")}
    old_dir, th, env = V.MODEL_DIR, A._TH, os.environ.pop("CCUT_ASR_MODEL", None)
    got, calls, gate = set(), [], threading.Event()

    def fetch(k):
        calls.append(k)
        if calls.count(k) == 1:
            raise OSError("mất mạng")
        gate.wait(20)
        got.add(k)
    try:
        A._TH = None
        A._have = A._complete = lambda k: k in got
        A._fetch, A._dir_bytes, A._space = fetch, lambda k: int(A.BYTES[k] * .4), lambda k: None
        for st in A.STATE.values():
            st.update(running=False, error=None, full=False, fresh=False)
        A.start(); time.sleep(.3)
        assert calls == ["voice", "whisper"] and "thử lại" in A.status("voice")["error"], (calls, A.status("voice"))
        logs, n = [], [0]

        def stop():
            n[0] += 1
            if n[0] > 3:
                raise RuntimeError("cancelled")
        try:                                              # người dùng bấm Dừng trong lúc đợi
            A.need(logs.append, "voice", tick=stop, poll=.05)
            raise AssertionError("bấm Dừng mà video vẫn đợi")
        except RuntimeError as e:
            assert str(e) == "cancelled", e
        threading.Timer(.4, gate.set).start()
        A.need(logs.append, "voice", "whisper", poll=.05)  # có video đợi → thử lại ngay, không chờ 30 giây
        assert got == {"voice", "whisper"} and any("40%" in m for m in logs), logs
        got.clear(); A._TH.join(5); A._TH = None
        A._space = lambda k: "Ổ đĩa còn trống 1 GB"
        try:
            A.need(logs.append, "voice", poll=.05)
            raise AssertionError("đầy ổ đĩa mà không báo")
        except RuntimeError as e:
            assert "Ổ đĩa" in str(e), e
        V.MODEL_DIR = d                                   # tắt app giữa chừng: còn thiếu bộ giải mã → chưa tính là xong
        m, c = V._model_paths()
        (m / V.FULL).mkdir(parents=True); c.mkdir(parents=True)
        for f in ("vieneu_prefill.onnx", "vieneu_decode_step.onnx", "vieneu_acoustic_cached.onnx", "vieneu_backbone_shared.data", "vieneu_v3_heads.npz", "config.json"):
            (m / V.FULL / f).touch()
        (m / "speaker_encoder.onnx").touch(); (c / "moss_audio_tokenizer_encode.onnx").touch()
        assert not V.ready(), "bộ giọng đọc tải dở mà app coi là xong"
    finally:
        A._have = A._complete = lambda k: True            # cho luồng tải của bài kiểm dừng hẳn
        A._WAKE.set(); time.sleep(.2)
        for k, v in keep.items():
            setattr(A, k, v)
        V.MODEL_DIR, A._TH = old_dir, None
        for st in A.STATE.values():
            st.update(running=False, error=None, full=False, fresh=False)
        if env is not None:
            os.environ["CCUT_ASR_MODEL"] = env
    return "thử lại ngay khi có video đợi"


@case("common", "sửa đâu dựng lại đó (kho đoạn): xuất lại y nguyên = 0 khung, sửa một cảnh chỉ dựng cảnh đó, đánh số lại lớp không dựng lại, đoạn cũ hỏng thì tự dựng lại")
def _sua_doan():
    import copy
    import numpy as np
    from PIL import Image
    from thagent.v2m import render as R
    d = WORK / "sua_doan"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    rng = np.random.default_rng(1)
    for i in range(4):
        Image.fromarray(np.kron(rng.integers(0, 255, (8, 6, 3), np.uint8), np.ones((40, 40, 1), np.uint8))).save(d / f"i{i}.png")
    tl0 = {"project_id": "sua", "canvas": {"width": 360, "height": 640, "fps": 30}, "audio": {"path": "", "duration_s": 6.0}, "theme": {"idle": False},
           "scenes": [{"id": f"S{i}", "start_s": i * 2.0, "end_s": i * 2.0 + 2, "bg": {"color": "#102030"}, "events": [],
                       "objects": [{"id": f"o{i}", "type": "image", "src": f"i{i}.png", "x": 180, "y": 320, "w": 240, "h": 320, "space": "world",
                                    "kb": {"z": [1.0, 1.2]}}]} for i in range(3)]}

    def go(t, name):
        L = []
        st = R.render_video(R.Timeline(copy.deepcopy(t), d), d / name, L.append, store_dir=d / "kho")
        r_ = subprocess.run(["ffmpeg", "-v", "error", "-i", str(d / name), "-f", "framemd5", "-"], capture_output=True, text=True).stdout
        return st, [x.split(",")[-1].strip() for x in r_.splitlines() if not x.startswith("#")]
    s1, f1 = go(tl0, "a.mp4")
    assert len(f1) == 180 and s1["rebuilt"] == s1["parts"] == 3, (len(f1), s1["rebuilt"], s1["parts"])
    s2, f2 = go(tl0, "b.mp4")
    assert s2["rebuilt"] == 0 and f2 == f1, "xuất lại y nguyên mà vẫn dựng lại / khác hình"
    t = copy.deepcopy(tl0)
    t["scenes"][1]["objects"][0]["src"] = "i3.png"
    t["scenes"][2]["objects"][0]["id"] = "o9"            # số thứ tự lớp nhảy theo
    s3, f3 = go(t, "c.mp4")
    assert s3["rebuilt"] == 1 and f3[:60] == f1[:60] and f3[120:] == f1[120:] and f3[60:120] != f1[60:120], (s3["rebuilt"], "phần không sửa bị đổi")
    time.sleep(0.02)
    shutil.copyfile(d / "i0.png", d / "i2.png")          # thay file ảnh cùng tên → đúng cảnh dùng ảnh đó dựng lại
    s4, f4 = go(t, "d.mp4")
    assert s4["rebuilt"] == 1 and f4[:120] == f3[:120] and f4[120:] != f3[120:], "thay ảnh cùng tên mà không dựng lại"
    k = json.loads((d / "kho" / "lan_xuat.json").read_text(encoding="utf-8"))[0][0]
    (d / "kho" / f"{k}.mp4").write_bytes(b"hong")
    s5, f5 = go(t, "e.mp4")
    assert s5["rebuilt"] == 1 and f5 == f4, "đoạn cũ hỏng không tự dựng lại"
    return "3 cảnh · sửa 1 cảnh dựng lại 1 đoạn"


# ===================== Review =====================
def _rv_edit(P, hf=False):
    from thagent.review.edit import media
    M = media(P)
    talk = next(k for k, m in M.items() if m.get("words"))
    br = next(k for k in M if k != talk)
    ws = M[talk]["words"]
    dur = float(M[talk]["duration"])
    allw = list(ws)
    ws = [w for w in ws if w["end"] <= dur - 0.7]                 # kết ở chữ còn đủ chỗ giữ hình
    after = [w["start"] for w in allw if w["start"] > ws[-1]["end"]]
    end = round(min(dur - 0.05, ws[-1]["end"] + 0.6, (after[0] - 0.1) if after else 1e9), 2)
    gaps = [(ws[i + 1]["start"] - ws[i]["end"], i) for i in range(2, len(ws) - 3)]
    mid_t = (ws[0]["start"] + ws[-1]["end"]) / 2
    g, i = min((x for x in gaps if x[0] >= 0.3), key=lambda x: abs(ws[x[1]]["end"] - mid_t), default=max(gaps))   # nghỉ gần giữa clip
    cut = round(ws[i]["end"] + min(0.25, g / 2), 2)
    nxt = round(max(cut + 0.01, ws[i + 1]["start"] - 0.15), 2)
    a = max(0.0, round(ws[0]["start"] - 0.15, 2))
    hfx = {"engine": "hyperframes"} if hf else {}
    e = {"category": "cong_nghe", "style": "truc_tiep", "intensity": "can_bang", "formats": ["9x16", "16x9"], "fps": 30, "subtitles": True,
         "auto_zoom": True, "keep_terms": ["mAh"],
         "segments": [
             {"id": "S1", "src": talk, "in": a, "out": end, "role": "talk", "clean": False, "say": "mở hộp + so sánh", "why": "kiểm thử",
              "cutaways": [{"src": br, "in": 0.2, "at": 2.6, "dur": 1.6, "why": "cầm máy"}],
              "texts": [{"role": "emph", "text": "Mở hộp điện thoại", "sub": "Công nghệ", "at": 0.15, "dur": 1.0},
                        {"role": "label", "text": "Hộp máy", "track": "obj", "at": 1.2, "dur": 1.3, **hfx},
                        {"role": "spotlight", "track": "obj", "at": 1.2, "dur": 1.3, **hfx},
                        {"role": "compare", "title": "So với đời trước", "cols": ["Mới", "Cũ"],
                         "rows": [["Màn hình", "6,7 inch", "6,1 inch"], ["Pin", "5.000 mAh", "4.500 mAh"]], "win": [1, 1],
                         "at": 4.6, "dur": 2.4, **hfx},
                        {"role": "info", "text": "Kịch bản mẫu", "sub": "Ghi chú", "at": 7.3, "dur": 1.3, **hfx},
                        {"role": "stat", "value": 5000, "unit": "mAh", "label": "Pin", "at": 8.9, "dur": 1.3}]}]}
    return e


@case("common", "Cụm chữ chung mọi skill: dòng nhỏ sát chữ chính, dấu không đè nhau, đủ dấu, không tràn bề rộng (Review, Voice to Motion, Text to Video)")
def _cum_chu():
    import numpy as np
    from thagent import cum_chu as C, kho_nen as N
    n = 0
    for mau in list(N.MAU)[::9]:
        for chinh, dan, phu, dv in (("Lợi nhuận kỹ nghệ ẩm thực", "giữ được", "suốt cả năm", ""), ("5.000", "Pin", "mỗi lần sạc", "mAh"), ("Mở hộp", "Công nghệ", "", ""), ("68%", "", "khách quay lại", "")):
            for cỡ, rộng in ((150, 900), (110, 420)):
                spr, m, c, hop = C.cum(chinh, dan, phu, cỡ, mau, rộng, dv)
                assert m[2] - m[0] <= rộng * 1.04, f"{chinh}: rộng {m[2] - m[0]} > {rộng}"
                h = {t: b for t, *b in hop}
                ch = [b for t, *b in hop if t == "chinh"]
                if dan:
                    assert -0.35 * c < ch[0][1] - h["dan"][3] < c * .2, f"{chinh}: dòng trên cách {ch[0][1] - h['dan'][3]} px (cỡ {c})"
                if phu:
                    assert -0.35 * c < h["phu"][1] - ch[-1][3] < c * .2, f"{chinh}: dòng dưới cách {h['phu'][1] - ch[-1][3]} px (cỡ {c})"
                a = spr[..., 3]
                assert max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max()) < .25, f"{chinh}: chữ bị cắt ở mép ảnh"
                n += 1
    a, b = C.cum("5.000", "Pin", "", 130, "gold", 900, "mAh")[1], C.cum("1.234", "Pin", "", 130, "gold", 900, "mAh", "5.000")[1]
    assert a == b, f"số chạy làm xô bố cục: {a} {b}"
    from thagent.v2m import looks as LK
    cu = os.environ.get("CCUT_FONT")
    try:
        os.environ["CCUT_FONT"] = str(LK.font_file(LK.MINIMAL[0]))
        assert "Anton" in str(C._phong("display", 90).path), f"giao diện mặc định của Voice to Motion làm mất phông chung: {C._phong('display', 90).path} · {os.environ.get('CCUT_LANG')} · {C._rieng()}"
    finally:
        os.environ.pop("CCUT_FONT", None) if cu is None else os.environ.update(CCUT_FONT=cu)
    return f"{n} cụm"


@case("review", "inventory → media → words → takes → frames → motion → hands → track → joins → fixjoins → clean → keyinfo → check → stills → render 2 tỷ lệ")
def _review():
    P = WORK / "review"
    shutil.rmtree(P, ignore_errors=True)
    P.mkdir()
    run("thagent.review", "inventory", P, FIX / "presenter.mp4", FIX / "broll.mp4", timeout=3600)
    out = run("thagent.review", "media", P)
    from thagent.review.edit import media
    M = media(P)
    talk = next(k for k, m in M.items() if m.get("words"))
    assert M[talk]["words"], "không chép được lời"
    run("thagent.review", "media", P, talk)
    run("thagent.review", "words", P, talk, 0, 5)
    run("thagent.review", "takes", P)
    run("thagent.review", "frames", P, talk, 1, 3)
    run("thagent.review", "motion", P, talk, 0, 4)
    run("thagent.review", "hands", P, talk, 0, 4, timeout=900)
    run("thagent.review", "track", P, "obj", talk, 2.0, "0.62,0.43,0.16,0.09", 0.8, 3.6, timeout=900)
    e = _rv_edit(P)
    (P / "review" / "edit.json").write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
    run("thagent.review", "joins", P)
    run("thagent.review", "fixjoins", P)
    run("thagent.review", "clean", P, timeout=1800)
    run("thagent.review", "keyinfo", P)
    chk = run("thagent.review", "check", P, ok_codes=(0, 1))
    errs = [l for l in chk.splitlines() if l.startswith("[error]")]
    assert not errs, "check Review báo lỗi:\n" + "\n".join(errs)
    run("thagent.review", "stills", P, "9x16", 1, 3, timeout=900)
    run("thagent.review", "stills", P, "16x9", 1, 3, timeout=900)
    r = run("thagent.review", "render", P, timeout=3600)
    v = sorted((P / "review" / "versions").glob("v*"))[-1]
    from thagent.review.edit import load, duration
    T = duration(load(P))
    for f, (W, H) in {"9x16": (1080, 1920), "16x9": (1920, 1080)}.items():
        expect_video(v / f"review_{f}.mp4", W, H, T, tol=0.2)
        qa = json.loads((v / f"qa_{f}.json").read_text(encoding="utf-8"))
        assert qa.get("ok") and not qa.get("errors"), f"QA Review {f}: {qa.get('errors')}"
    e["segments"][0]["texts"][4]["text"] = "Kịch bản khác"       # sửa một chữ → chỉ dựng lại đoạn có chữ đó
    (P / "review" / "edit.json").write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
    r = run("thagent.review", "render", P, "9x16", timeout=3600)
    assert "Chỉ dựng lại đoạn có thay đổi" in r, "sửa một chữ mà Review dựng lại cả video"
    v2 = sorted((P / "review" / "versions").glob("v*"))[-1]
    expect_video(v2 / "review_9x16.mp4", 1080, 1920, T, tol=0.2)
    CTX["review_P"] = P
    return f"{T:.1f}s × 2 tỷ lệ, 5 loại chữ + spotlight/nhãn bám track, 2 lĩnh vực"


@case("review", "Review chế độ lồng tiếng: file giọng + clip quay sẵn → giọng liền, tắt tiếng clip, phụ đề từ giọng, cảnh cuối tự khớp")
def _rv_vo():
    P = WORK / "review_vo"
    shutil.rmtree(P, ignore_errors=True)
    run("thagent.review", "inventory", P, FIX / "voice_vi.mp3", FIX / "broll.mp4", FIX / "presenter.mp4", timeout=1800)
    from thagent.review import edit as RE
    RE.media.__defaults__[0].pop(str(P), None)
    inv = json.loads((P / "review" / "inventory.json").read_text(encoding="utf-8"))
    ids = {Path(m["path"]).name: m["id"] for m in inv["media"]}
    vo, br, pr = ids["voice_vi.mp3"], ids["broll.mp4"], ids["presenter.mp4"]
    M = RE.media(P)
    L = float(M[vo]["duration"])
    e = {"category": "san_pham", "formats": ["9x16"], "fps": 30, "subtitles": True, "voiceover": {"src": vo},
         "segments": [{"id": "S01", "src": br, "in": 0.0, "out": min(2.0, float(M[br]["duration"]) - 0.1), "say": "mở", "why": "cảnh mở"},
                      {"id": "S02", "src": pr, "in": 0.0, "out": 1.5, "say": "phần còn lại", "why": "cảnh cuối tự khớp"}]}
    (P / "review" / "edit.json").write_text(json.dumps(e, ensure_ascii=False), encoding="utf-8")
    ed = RE.load(P)
    assert abs(RE.duration(ed) - L) < 0.35 or float(M[pr]["duration"]) < L - 1.9, f"cảnh cuối không tự khớp giọng: {RE.duration(ed)} vs {L}"
    errs = [m for lv, m in RE.validate(P, ed) if lv == "error"]
    assert not errs or all("≠ giọng lồng" in m for m in errs), errs
    ws = RE.words_out(ed, P)
    assert ws and ws[0]["grp"] == "VO", "phụ đề không lấy từ giọng lồng"
    assert all(s["audio"] == "mute" and s["role"] == "broll" for s in ed["segments"]), "tiếng clip phải tắt mặc định"
    return f"giọng {L:.1f}s · {len(ws)} từ phụ đề · cảnh cuối tự khớp"


@case("review", "Review với HyperFrames (nhãn/spotlight bám track thật, bảng so sánh) — 2 tỷ lệ")
def _review_hf():
    if not hyper_ready():
        return "BỎ QUA (HyperFrames chưa cài)"
    P = CTX.get("review_P")
    assert P, "cần chạy mục Review trước"
    e = _rv_edit(P, hf=True)
    (P / "review" / "edit.json").write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
    chk = run("thagent.review", "check", P, ok_codes=(0, 1))
    errs = [l for l in chk.splitlines() if l.startswith("[error]")]
    assert not errs, "check báo lỗi:\n" + "\n".join(errs)
    run("thagent.review", "render", P, timeout=3600)
    v = sorted((P / "review" / "versions").glob("v*"))[-1]
    n = 0
    for f, (W, H) in {"9x16": (1080, 1920), "16x9": (1920, 1080)}.items():
        expect_video(v / f"review_{f}.mp4", W, H)
        qa = json.loads((v / f"qa_{f}.json").read_text(encoding="utf-8"))
        assert qa.get("ok"), f"QA {f}: {qa.get('errors')}"
        n += sum(1 for s in qa.get("spotlights", []) if s.get("engine") == "hyperframes")
    assert n >= 6, f"chỉ {n} lớp HyperFrames được ghép (cần ≥ 6)"
    return f"{n} lớp HyperFrames"


# ===================== Talking Head =====================
@case("th", "ingest → chép lời → tách nền → kế hoạch → preflight → dựng (+ lớp HyperFrames trước/sau nhân vật)")
def _th():
    from thagent import pipeline as Pp
    from thagent.preflight import check
    pid = "e2e_th"
    Pp.PROJECTS = Path(os.environ["CCUT_PROJECTS"])     # bài API (load_settings) có thể đã trỏ PROJECTS sang thư mục làm việc của app
    shutil.rmtree(Pp.PROJECTS / pid, ignore_errors=True)
    c = Pp.Ctx(pid, log=lambda m: None)
    Pp.step_ingest(c, str(FIX / "presenter.mp4"))
    Pp.step_transcribe(c)
    assert c.project.words, "không chép được lời"
    Pp.step_matting(c)
    Pp.step_plan(c)
    pl = c.project.plan
    assert pl and pl.duration_frames > 30, "kế hoạch rỗng"
    use_hf = hyper_ready()
    if use_hf:
        from thagent.th_hf import words_tl
        f1 = min(pl.duration_frames, 150)
        ws = words_tl(pid, 0, f1)
        pl.hf = [{"id": "cap", "start": 0, "end": f1, "layer": "front", "spec": {"layers": [
                     {"type": "text", "text": " ".join(w for w, _ in ws) or "Phụ đề", "word_times": [t for _, t in ws] or None,
                      "reveal": "words" if ws else None, "font": "bold", "size": 58, "stroke": 6, "max_w": 940, "x": "50%", "y": "80%",
                      "active_color": "#FFD34D", "start": 0, "duration": round(f1 / 30, 3)}]}},
                 {"id": "title", "start": 10, "end": min(pl.duration_frames, 100), "layer": "behind_subject", "spec": {"layers": [
                     {"type": "text", "text": "SERUM", "font": "black", "size": 130, "x": "50%", "y": "40%", "start": 0,
                      "duration": round((min(pl.duration_frames, 100) - 10) / 30, 3), "enter": {"type": "pop"}}]}}]
        D = pl.duration_frames                   # đoạn kết: hình nhân vật + chữ kết (quy tắc mở đầu/kết của Talking Head)
        pl.hf.append({"id": "outro", "start": max(0, D - 60), "end": D, "layer": "front", "spec": {"layers": [
            {"type": "text", "text": "ĐĂNG KÝ KÊNH", "font": "black", "size": 96, "x": "50%", "y": "70%", "start": 0,
             "duration": round(min(D, 60) / 30, 3), "enter": {"type": "pop"}}]}})
        for L in pl.hf[0]["spec"]["layers"]:
            for k in [k for k, v in L.items() if v is None]:
                L.pop(k)
        c.save()
    from thagent.schema import TextGroup as G, TextSpan as S, VideoFxEvent as FX   # theo mẫu đã duyệt: chữ 2 tầng + zoom theo từ nhấn
    D = pl.duration_frames
    pl.callouts, pl.stage = [], []
    pl.mg2 = [m for m in pl.mg2 if m.get("kind") not in TR_OLD]
    pl.text_groups = [g for g in pl.text_groups if g.start > 45] + [G(id="g_e2e_hook", preset="staggered_phrase", zone="chest",
                      layer="front_of_subject", anchor_x=0.5, start=0, end=min(D, 50), hit=8, spans=[
                      S(text="hôm nay", style="neon", neon_role="display", size=112, palette="gold", motion="pop", delay_frames=2),
                      S(text="Ý CHÍNH", style="neon", neon_role="display", size=112, palette="gold", motion="pop", dy=114, delay_frames=6)])] + \
        [G(id="g_e2e_cta", preset="staggered_phrase", zone="chest", layer="front_of_subject", anchor_x=0.5, start=max(0, D - 70), end=D,
           hit=max(0, D - 62), spans=[S(text="nhớ", style="neon", neon_role="display", size=112, palette="gold", motion="pop", delay_frames=2),
                                      S(text="ĐĂNG KÝ", style="neon", neon_role="display", size=112, palette="gold", motion="pop", dy=114, delay_frames=6)])]
    pl.text_groups += [G(id=f"g_e2e_nhip{i}", preset="staggered_phrase", zone="chest", layer="front_of_subject", anchor_x=0.5, start=f, end=f + 60, hit=f + 8,   # nhịp nhấn bằng chữ (zoom không còn tính là nhịp)
                         spans=[S(text="điểm", style="neon", neon_role="display", size=112, palette="gold", motion="pop", delay_frames=2),
                                S(text=f"SỐ {i + 1}", style="neon", neon_role="display", size=112, palette="gold", motion="pop", dy=114, delay_frames=6)])
                       for i, f in enumerate(range(100, D - 140, 100))]
    pl.fx = [x for x in pl.fx if x.type != "flash"] + [FX(id=f"z_e2e{i}", type="zoom", start=f, end=min(D, f + 24),
                                                          params={"scale": 1.12, "mode": "punch"}) for i, f in enumerate(range(40, D - 10, 70))]
    c.save()
    errs = [m for lv, m in check(pid) if lv == "error"]
    assert not errs, "preflight lỗi: " + "; ".join(errs)
    c.project.style["formats"] = ["9x16", "16x9"]          # cài đặt cũ đòi cả hai khổ → dự án mới vẫn chỉ xuất đúng khung gốc
    r = Pp.step_render(c, frame_range=(0, min(pl.duration_frames, 150)), label="e2e")
    f = Path(c.project.renders[-1]["file"])
    f = f if f.is_absolute() else Pp.PROJECTS.parent / f
    if not f.exists():
        f = next(x for x in (Pp.PROJECTS / pid / "renders").glob("*e2e*/*.mp4") if "16x9" not in x.name)
    expect_video(f, 1080, 1920, min(pl.duration_frames, 150) / 30, tol=0.2)
    fw = next((Pp.PROJECTS / pid / "renders").glob("*e2e*/*_16x9.mp4"), None)
    assert not fw, "clip dọc chỉ xuất đúng khung gốc 9:16 (không kéo sang 16:9)"
    out = run("thagent.tools", "where", pid)
    assert "duration" in out
    run("thagent.tools", "words", pid)
    run("thagent.tools", "frames", pid, 1, 2)
    if use_hf:
        run("thagent.tools", "hfwords", pid, 0, 60)
    return f"{c.project.renders[-1].get('issues')} vấn đề QA{' + HyperFrames' if use_hf else ''}"



# ===================== tiện ích giọng thử =====================
TR_OLD = {"money", "compare", "checklist", "doc", "notif", "chips", "iconrow", "question", "chart", "headline"}


def _clip_voice(pdir: Path, secs: float, ff: str = "ffmpeg"):
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(FIX / "voice_vi.mp3"), "-t", str(secs), "-ac", "1", "-ar", "24000",
                    str(pdir / "voice.wav")], check=True)


# ===================== Motion Maps =====================
@case("maps", "Motion Maps: tự cài bộ dựng (Remotion + Chrome + bản đồ nền) → dự án mới → kiểm kiểu khuôn → ảnh tĩnh → dựng 2 giây có tiếng → sửa một đoạn, chỉ dựng lại đoạn đó")
def _maps():
    from PIL import Image, ImageStat
    from thagent import motion_maps as M
    M.ensure(log=lambda m: None)
    st = M.status()
    assert M.is_ready(st), f"chưa sẵn sàng: {st}"
    pdir = WORK / "projects" / "e2e_maps"
    shutil.rmtree(pdir, ignore_errors=True); pdir.mkdir(parents=True)
    sc = M.SKILL / "scripts"

    def py(*a, timeout=900, cwd=None):
        r = subprocess.run([M.py(), *map(str, a)], cwd=str(cwd or M.ROOT), env=M._env(), capture_output=True, timeout=timeout)
        out = (r.stdout or b"").decode("utf-8", "replace") + (r.stderr or b"").decode("utf-8", "replace")
        assert r.returncode == 0, f"{Path(str(a[0])).name} {' '.join(map(str, a[1:]))} → mã {r.returncode}\n{out[-2500:]}"
        return out
    py(sc / "new_project.py", pdir)
    kit = pdir / "rmap"
    py(sc / "render.py", kit, "--typecheck")
    st_img = Path((st.get("ready") or {}).get("selftest") or "")              # bước dựng thử lúc cài (bản đồ TP.HCM)
    lum = {"setup": round(ImageStat.Stat(Image.open(st_img).convert("L")).mean[0], 1)} if st_img.is_file() else {}
    py("-c", "import json, sys; sys.path.insert(0, 'tools'); from mapdata import Frame, plates; fr = Frame(10.7769, 106.7009); "
             "open('src/selftest.json', 'w').write(json.dumps({'plates': plates(fr, ['vn_base', 'hcm_wide']), 'pin': fr.loc(10.7769, 106.7009)}))",
       cwd=kit)
    for comp, fr in (("SelfTest", 45),):          # DuAn (khuôn Palm River) cần bản đồ sát dự án do agent tải — chỉ kiểm kiểu
        f = pdir / f"{comp}_{fr}.jpg"
        py(sc / "render.py", kit, comp, "--still", fr, f)
        assert f.exists() and f.stat().st_size > 20_000, f"ảnh tĩnh {comp} trống"
        lum[comp] = round(ImageStat.Stat(Image.open(f).convert("L")).mean[0], 1)
        assert lum[comp] > 25, f"ảnh tĩnh {comp} gần như đen (độ sáng {lum[comp]}) — bản đồ nền không lên"
    _clip_voice(pdir, 2.0)
    out = M.render(pdir, "SelfTest", "voice.wav", log=lambda m: None, frames=(0, 59))
    expect_video(out, 1080, 1920, 2.0, tol=0.15)
    _clip_voice(pdir, 3.0)                                  # xuất cả (giữ chuỗi khung) → sửa một đoạn: chỉ được dựng lại đoạn đó
    M.render(pdir, "SelfTest", "voice.wav", log=lambda m: None)
    logs: list[str] = []
    out = M.render(pdir, "SelfTest", "voice.wav", log=lambda m: logs.append(str(m)), fix=[[1.0, 1.5]])
    assert any("Chỉ dựng lại" in x for x in logs), f"không dựng lại được từng đoạn (đã dựng cả video): {logs}"
    # phông tới chậm thì hình vẫn phải y hệt (31/12: máy chậm đo chữ trước khi phông tới, thẻ chỗ rộng chỗ hẹp)
    from PIL import ImageChops
    ph, anh = kit / "src" / "kit" / "phong.ts", []
    nguon = ph.read_text(encoding="utf-8")
    a_ = 'import { loadFont } from "@remotion/fonts";'
    assert a_ in nguon and "export const PHONG" in nguon, "khuôn không còn chờ phông trước khi dựng"
    try:
        for cham in (False, True):
            if cham:
                ph.write_text(nguon.replace(a_, 'import { loadFont as tai } from "@remotion/fonts";').replace("export const PHONG", "const loadFont: typeof tai = async (o) => { await new Promise((r) => setTimeout(r, 3000)); await tai(o); };\nexport const PHONG"), encoding="utf-8")
            f = pdir / f"phong_{cham}.jpg"
            py(sc / "render.py", kit, "SelfTest", "--still", 60, f)
            anh.append(Image.open(f).convert("RGB"))
    finally:
        ph.write_text(nguon, encoding="utf-8")
    h = ImageChops.difference(*anh).convert("L").histogram()
    assert sum(h[33:]) <= sum(h) * .0005, f"phông tới chậm làm đổi hình: {sum(h[33:]) / sum(h):.2%} điểm ảnh"
    q = expect_video(out, 1080, 1920, 3.0, tol=0.15)
    return f"base_maps {len(st['base_maps'])}/{st['base_maps_total']} · độ sáng ảnh tĩnh {lum} · video {q['dur']:.2f}s"


@case("maps", "Motion Maps 3D: dò mặt bằng tầng mẫu (plan3d) + khu đất tự tạo (không cần mạng) → soát (chặn khi thiếu mặt bằng) → ảnh tĩnh → chốt tiếng → dựng 2 giây Khu3D")
def _maps3d():
    from PIL import Image, ImageStat
    from thagent import motion_maps as M
    M.ensure(log=lambda m: None)
    pdir = WORK / "projects" / "e2e_maps3d"
    shutil.rmtree(pdir, ignore_errors=True); pdir.mkdir(parents=True)
    sc = M.SKILL / "scripts"; ex = M.SKILL / "references" / "3d" / "vi-du-palm-heights"

    def py(*a, timeout=900, cwd=None, ok=True):
        r = subprocess.run([M.py(), *map(str, a)], cwd=str(cwd or M.ROOT), env={**M._env(), "MM3D_LICH_SU": str(pdir / "lich_su.json")},
                           capture_output=True, timeout=timeout)
        out = (r.stdout or b"").decode("utf-8", "replace") + (r.stderr or b"").decode("utf-8", "replace")
        assert (r.returncode == 0) == ok, f"{Path(str(a[0])).name} {' '.join(map(str, a[1:]))} → mã {r.returncode}\n{out[-2500:]}"
        return out
    py(sc / "new_project.py", pdir)
    kit = pdir / "rmap"; tl = kit / "tools"; m3d = tl / "m3d.py"
    inp = kit / "input" / "e2e"; inp.mkdir(parents=True)
    for f in ("plan_cfg.json", "plan_t1.png"):
        shutil.copy2(ex / f, inp / f)
    for du in ("e2e", "e2e_trong"):
        (kit / "public" / "khu3d" / du).mkdir(parents=True)
    out = py(tl / "plan3d.py", inp / "plan_cfg.json", kit / "public" / "khu3d" / "e2e" / "plan.json")   # mặt bằng tầng thật (T1 Palm Heights)
    py("-c", "import json, sys; sys.path.insert(0, 'tools'); from mapdata import Frame, plates; fr = Frame(10.7769, 106.7009); "
             "s = json.dumps({'origin': [10.7769, 106.7009], 'center': [0, 0], 'plates': plates(fr, ['vn_base', 'hcm_wide']), 'water': [], 'roads': [], "
             "'buildings': [], 'trees': [], 'lots': [{'id': 'lo', 'pts': [[-120, -60], [120, -60], [120, 60], [-120, 60]]}], 'areas': [], 'drives': [], "
             "'zone': [], 'towers': [{'id': 'T%d' % (i + 1), 'c': [x, 0], 'b': 0, 'floors': 30, 'sx': 1, 'flip': False} for i, x in enumerate((-70, 0, 70))]}); "
             "[open('public/khu3d/%s/site.json' % d, 'w').write(s) for d in ('e2e', 'e2e_trong')]; "
             "open('public/khu3d/e2e_trong/plan.json', 'w').write(json.dumps({'footprint': [[-20, -10], [20, -10], [20, 10], [-20, 10]], "
             "'body': [[-20, -10], [20, -10], [20, 10], [-20, 10]], 'scale': 1, 'size': [40, 20], 'walls': [], 'wood': [], 'units': [], "
             "'core': [], 'balconies': [], 'furniture': []}))", cwd=kit)
    v = {"du_an": "e2e", "mau": "", "kieu": {}, "dai": 13.6, "nguon": ["e2e"], "canh": [
        {"loai": "vi_tri", "tu": 0, "dan": ["Khu đất", "thử nghiệm"], "chinh": "E2E"},
        {"loai": "mat_bang", "tu": 3.5, "toa": 1, "tang": 15, "can": ["2"], "dan": ["Mặt bằng", "tầng 15"], "chinh": "8 CĂN / TẦNG"},
        {"loai": "can_ho", "tu": 7.6, "can": ["2"], "dan": ["Căn số 2,", "3 phòng ngủ"]},
        {"loai": "tong_quan", "tu": 10.2, "dan": ["Tổng quan"], "chinh": "E2E", "goc": "Quy mô", "so": [{"v": 3, "don_vi": "toà", "nhan": "Số toà"}]}]}
    vj = pdir / "video.json"; vj.write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
    py(m3d, "chon", vj, "--mau-du-an", "#4ade80")
    trong = pdir / "trong.json"; trong.write_text(json.dumps({**json.loads(vj.read_text(encoding="utf-8")), "du_an": "e2e_trong"}, ensure_ascii=False), encoding="utf-8")
    assert "mặt bằng tầng thật" in py(m3d, "kiem", trong, ok=False), "thiếu mặt bằng tầng thật mà bộ soát không chặn 3D"
    py(m3d, "kiem", vj)
    py(m3d, "xem", vj, pdir / "xem.jpg", "--giay", "2,6,9")
    lum = round(ImageStat.Stat(Image.open(pdir / "xem.jpg").convert("L")).mean[0], 1)
    assert lum > 20, f"ảnh tĩnh 3D gần như đen (độ sáng {lum})"
    _clip_voice(pdir, 13.6)
    py(m3d, "chot", vj)
    assert (kit / "src" / "video3d.json").exists() and (pdir / "voice_sfx.wav").exists(), "chot chưa ghi video3d.json / voice_sfx.wav"
    out = M.render(pdir, "Khu3D", "voice_sfx.wav", log=lambda m: None, frames=(180, 239))      # giữa cảnh mở tầng
    q = expect_video(out, 1080, 1920, 2.0, tol=0.15)
    return f"mặt bằng 8 căn · độ sáng ảnh tĩnh {lum} · video {q['dur']:.2f}s"


# ===================== Cartoon (explainer-video) =====================
_EV_HTML = """<!doctype html><html lang="vi"><head><meta charset="utf-8">
<script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js"}}</script></head><body><script type="module">
import { ExplainerStage } from "/core/runtime/stage.js";
import { createRng } from "/core/runtime/motion.js";
import * as THREE from "three";
import { ccutSetup, drawSub, drawHeadline } from "/ccut/ccut.js";
const data = await ccutSetup();
const st = new ExplainerStage({ id: "e2e", title: "e2e", duration: data.dur, fps: 30, bg: "#203050",
  events: [{ t: 0.1, sfx: "whoosh", gain: .5 }, { t: 1.0, sfx: "pop", gain: .5 }] });
const c = st.ctx, rng = createRng(7), army = Array.from({ length: 300 }, () => [rng(), rng()]);
const v = new THREE.Vector3(1, 2, 2);                      // three nạp được qua importmap
st.start((t) => {
  c.fillStyle = "#E9D9B0"; c.fillRect(0, 0, st.W, st.H);
  for (const [x, y] of army) { const s = 6 + y * 18; c.fillStyle = "#5A3A22"; c.beginPath(); c.arc(x * st.W, st.H * (.4 + y * .2) + Math.sin(t * 6 + x * 40) * 3, s, 0, 7); c.fill(); }
  drawHeadline(st, t, { kicker: "năm " + Math.round(v.length() * 596), main: "Hành quân", t0: 0, y: st.H * .24 });
  drawSub(st, t, data.words, { hot: ["thần tốc"] });
});
</script></body></html>"""


@case("explainer", "Cartoon: Node + Chrome của HyperFrames → cảnh mẫu (font Việt, three, phụ đề theo mốc giọng) → check + ảnh tĩnh → dựng 2 giây có tiếng; thư viện 132 mẫu; init đúng demo; lệch mẫu bị chặn, 2 khung hình")
def _explainer():
    from PIL import Image, ImageStat
    from thagent import explainer as EX
    if NO_HYPER:
        return "bỏ qua (--no-hyper)"
    assert hyper_ready(), f"HyperFrames chưa sẵn sàng: {CTX.get('hyper')}"
    EX.engine()
    pdir = WORK / "projects" / "e2e_explainer"
    shutil.rmtree(pdir, ignore_errors=True); (pdir / "ev").mkdir(parents=True)
    _clip_voice(pdir, 2.0, EX.ffmpeg())
    ws = ["Quân", "Tây", "Sơn", "hành", "quân", "thần", "tốc."]
    (pdir / "transcript.json").write_text(json.dumps({"words": [{"text": w, "start": i * .27, "end": i * .27 + .25} for i, w in enumerate(ws)]},
                                                     ensure_ascii=False), encoding="utf-8")
    (pdir / "script.json").write_text(json.dumps({"duration_s": 2.0, "sentences": [{"i": 0, "text": " ".join(ws), "start": 0, "end": 2.0}]},
                                                 ensure_ascii=False), encoding="utf-8")
    (pdir / "ev" / "index.html").write_text(_EV_HTML, encoding="utf-8")
    c = EX.check(pdir, "0.5,1.6")
    assert c["ok"], f"check báo lỗi: {c['errors']}"
    assert len(c["events"]) == 2, f"không đọc được events: {c['events']}"
    lum = round(ImageStat.Stat(Image.open(c["stills"][0]).convert("L")).mean[0], 1)
    assert lum > 60, f"ảnh tĩnh quá tối ({lum}) — cảnh không vẽ"
    (pdir / "ev" / "index.html").write_text(_EV_HTML.replace("drawSub(st, t", "Math.random(); drawSub(st, t").replace(
        'kicker: "năm "', 'kicker: undefinedVar + "năm "'), encoding="utf-8")
    bad = EX.check(pdir, "0.5")
    assert not bad["ok"] and any("JS" in e for e in bad["errors"]), f"lỗi JS trong cảnh không bị bắt: {bad['errors']}"
    (pdir / "ev" / "index.html").write_text(_EV_HTML, encoding="utf-8")
    outs = EX.render(pdir, log=lambda m: None)
    q = expect_video(outs[0], 1080, 1920, 2.0, tol=0.15)
    # sửa đâu dựng lại đó: khai đoạn sửa → chỉ dựng đoạn đó; khai thiếu → tự phát hiện, dựng cả
    d_ = json.loads((pdir / "render" / "doan" / "9x16" / "ban_truoc.json").read_text(encoding="utf-8"))["n"] / 30
    k0 = json.loads((pdir / "render" / "doan" / "9x16" / "ban_truoc.json").read_text(encoding="utf-8"))["keys"]
    for color, cond, fix, same in (("#C02020", "t >= 1.3 && t < 1.7", [[1.3, 1.7]], True), ("#2020C0", "t >= 0.2 && t < 1.9", [[1.3, 1.7]], False)):
        (pdir / "ev" / "index.html").write_text(_EV_HTML.replace("  drawSub(st, t", f'  if ({cond}) {{ c.fillStyle = "{color}"; c.fillRect(80, 80, 400, 300); }}\n  drawSub(st, t'),
                                                encoding="utf-8")
        EX._silent(pdir, "9x16", d_, pdir / "render" / "sua.mp4", fix, lambda s_: None, None, lambda m: None)
        k1 = json.loads((pdir / "render" / "doan" / "9x16" / "ban_truoc.json").read_text(encoding="utf-8"))["keys"]
        assert k1[1] != k0[1] and (k1[0] == k0[0]) == same, f"Cartoon dựng lại sai đoạn: {k0} → {k1}"
    (pdir / "ev" / "index.html").write_text(_EV_HTML, encoding="utf-8")
    # thư viện mẫu: 8 mục + YouTube Benchmark + 3D nổi bật, 132 mẫu đủ demo + ảnh xem trước
    cat = EX.catalog()
    assert len(cat["styles"]) >= 132 and len(cat["groups"]) == 10, f"thư viện thiếu: {len(cat['styles'])} mẫu, {len(cat['groups'])} nhóm"
    miss = [s["id"] for s in cat["styles"] if not (EX.ENGINE / "styles" / s["id"] / "demo" / "index.html").exists()
            or not (EX.ENGINE / "ccut" / "cards" / f"{s['id']}.webp").exists()]
    assert not miss, f"mẫu thiếu demo / ảnh: {miss[:5]}"
    # chọn mẫu → init chép đúng demo; cảnh tự vẽ (không theo mẫu) bị chặn "KHÔNG GIỐNG MẪU"; chính demo qua
    p2 = WORK / "projects" / "e2e_explainer_style"
    shutil.rmtree(p2, ignore_errors=True); p2.mkdir(parents=True)
    for f in ("voice.wav", "transcript.json", "script.json"):
        shutil.copy2(pdir / f, p2 / f)
    EX.prepare(p2, style="teded-editorial-cutout", formats=["9x16", "16x9"])
    EX.init(p2)
    assert "teded-editorial-cutout" in (p2 / "ev" / "index.html").read_text(encoding="utf-8")
    ok = EX.check(p2, "4,9,15,20")
    assert ok["ok"], f"demo của chính mẫu không qua check: {ok['errors'][:3]}"
    sm = ok["style_match"]
    (p2 / "ev" / "index.html").write_text(_EV_HTML, encoding="utf-8")
    bad = EX.check(p2, "0.5,1.6")
    assert any("KHÔNG GIỐNG MẪU" in e for e in bad["errors"]), f"cảnh lệch mẫu không bị chặn: {bad.get('style_match')}"
    assert any("KHÔNG DÙNG HỆ HÌNH" in e for e in bad["errors"]), f"cảnh tự vẽ lại không bị chặn (giữ mã {bad.get('code_keep')})"
    # chốt "đúng mẫu" theo mã (chỉ đọc mã, không dựng): mọi demo qua chốt của chính nó; nộp demo mẫu B cho mẫu A → bị chặn
    H = {s["id"]: (EX.ENGINE / "styles" / s["id"] / "demo" / "index.html").read_text(encoding="utf-8") for s in cat["styles"]}

    def _blocked(a, html):
        k, o, v, n = EX.style_identity(a, html)
        return (n >= 6 and k < EX.DIST_MIN) or bool(o and v >= EX.DIST_MIN and v > k + .10)
    own_bad = [a for a in H if _blocked(a, H[a])]
    assert not own_bad, f"demo bị chặn oan ở chốt đúng mẫu: {own_bad[:5]}"
    leak = [(a, b) for a in H for b in H if a != b and not _blocked(a, H[b])]
    assert not leak, f"nộp nhầm mẫu mà không bị chặn: {leak[:5]}"
    # init xong mà chưa thay nội dung (mẫu có chữ thoại tiếng Anh) → bị chặn vì còn chữ của demo
    p3 = WORK / "projects" / "e2e_explainer_leftover"
    shutil.rmtree(p3, ignore_errors=True); p3.mkdir(parents=True)
    for f in ("voice.wav", "transcript.json", "script.json"):
        shutil.copy2(pdir / f, p3 / f)
    EX.prepare(p3, style="oversimplified-history-stage", formats=["9x16"])
    EX.init(p3)
    lo = EX.check(p3, "1.3,10.7,22.5")
    assert any("CÒN CHỮ" in e for e in lo["errors"]), f"chữ của demo còn sót không bị chặn: {lo['errors'][:3]}"
    return (f"độ sáng ảnh tĩnh {lum} · video {q['dur']:.2f}s · {len(cat['styles'])} mẫu · giống mẫu demo {sm} / lệch {bad.get('style_match')}"
            f" · giữ mã {ok.get('code_keep')} / {bad.get('code_keep')} · bắt chữ demo sót · {len(H) * (len(H) - 1)} cặp nhầm mẫu đều bị chặn")


if __name__ == "__main__":
    print(f"C-Cut e2e · python {sys.version.split()[0]} · {sys.platform} · làm việc: {WORK}", flush=True)
    _seed = _signing_seed()
    if _seed:                          # skill bán (Review, Voice to Motion) cần bản quyền để xuất → cấp mã combo thử cho máy kiểm
        from thagent import license as _L
        _L._save({"tokens": [_test_token(_seed, "all", _L.device_id())], "verified": time.time()})   # máy chủ giả (cổng đóng) → dùng hạn offline
    else:
        print("CHÚ Ý: không có khoá ký bản quyền (CCUT_TEST_SIGNING_KEY) — bài dựng Review/Voice to Motion sẽ bị chặn", flush=True)
    for fn in CASES:
        fn()
    rep = WORK / "e2e_report.json"
    rep.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding="utf-8")
    bad = [r for r in RESULTS if not r["ok"]]
    print(f"\n{len(RESULTS) - len(bad)}/{len(RESULTS)} PASS · báo cáo: {rep}")
    sys.exit(1 if bad else 0)
