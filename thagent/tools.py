"""Lệnh có sẵn cho Claude khi lập kế hoạch — dùng thay vì tự viết script phụ.
  python -m thagent.tools where  <pid>                         đường dẫn + thời lượng + số từ
  python -m thagent.tools words  <pid> [t0 t1]                 transcript kèm giây (lọc khoảng)
  python -m thagent.tools fix    <pid> '<json>'                sửa chữ: [{"t":32.73,"to":"chính"}, {"t":40.1,"to":"insulin","n":2}]
                                                               (từ gần giây t nhất; n = gộp n từ liên tiếp thành 1)
  python -m thagent.tools frames <pid> t1 t2 ...               ảnh ghép các khung ở giây nguồn → work/frames.jpg (Read để xem)
  python -m thagent.tools imgsearch <pid> "<từ khoá>" [n]      tìm ảnh web → ảnh ghép đánh số work/imgsearch.jpg (Read để chọn)
  python -m thagent.tools imgpage <pid> <link trang>            mọi ảnh lớn trong một bài báo / trang dự án → ảnh ghép đánh số như trên
  python -m thagent.tools img    <pid> <url|#số> <tên_file> [nguồn] tải ảnh vào assets_web/, ghi nguồn vào illus_sources.json
                                                               (#số = ảnh số đó của lần imgsearch gần nhất, nguồn tự ghi)
  python -m thagent.tools icon3d <từ khoá tiếng Anh>            tra kho icon 3D dùng chung (mọi skill) → "icon": "3d:<id>"
  python -m thagent.tools speed  <pid> 1.1                     tốc độ cả video lúc xuất (0.8–1.5; 1 = gốc), giọng giữ cao độ
  python -m thagent.tools channel <pid> <kênh>                 gán kênh: bat-dong-san|suc-khoe|giao-duc|chia-se|lam-dep|fnb|none
  python -m thagent.tools hfwords <pid> <frame_đầu> <frame_cuối>  lớp phụ đề HyperFrames (chữ + word_times theo timeline ĐÃ cắt)
                                                               → dán vào plan.hf[i].spec.layers (thagent/th_hf.py)
"""
from __future__ import annotations

import json
import subprocess
import sys
import urllib.request

from . import pipeline as P


def where(pid):
    c = P.Ctx(pid)
    print(json.dumps({"pdir": str(c.path()), "proxy": c.project.proxy, "duration": c.project.source.duration,
                      "words": len(c.project.words), "alpha": str(c.path("work", "alpha.mp4"))}, ensure_ascii=False))


def words(pid, t0=0, t1=1e9):
    c = P.Ctx(pid)
    print(" ".join(f"{w.text}@{w.source_start:.2f}" for w in c.project.words if float(t0) <= w.source_start <= float(t1)))


def fix(pid, spec):
    c = P.Ctx(pid)
    W = c.project.words
    for f in json.loads(spec):
        i = min(range(len(W)), key=lambda k: abs(W[k].source_start - f["t"]))
        n = int(f.get("n", 1))
        old = " ".join(w.text for w in W[i:i + n])
        W[i].text = f["to"]
        if n > 1:
            W[i].source_end = W[i + n - 1].source_end
            del W[i + 1:i + n]
        print(f"{W[i].source_start:.2f}: “{old}” → “{f['to']}”")
    for s in c.project.sentences:          # câu lấy lại chữ từ các từ đã sửa
        ws = [w for w in W if s.source_start - 0.01 <= w.source_start < s.source_end]
        if ws:
            s.text = " ".join(w.text for w in ws)
    tj = c.path("work", "transcript.json")
    d = json.loads(tj.read_text(encoding="utf-8"))
    d["words"] = [w.model_dump() for w in W]
    tj.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    c.save()


def frames(pid, *ts):
    c = P.Ctx(pid)
    out = c.path("work", "frames.jpg")
    ins, fl = [], []
    for k, t in enumerate(ts):
        ins += ["-ss", str(t), "-i", c.project.proxy]
        fl.append(f"[{k}:v]trim=end_frame=1,scale=270:-2[f{k}]")
    n = len(ts)
    cols = min(n, 6)
    rows = (n + cols - 1) // cols
    lay = "|".join(f"{(k % cols) * 270}_{(k // cols) * 480}" for k in range(n))
    fc = ";".join(fl) + ";" + "".join(f"[f{k}]" for k in range(n)) + (
        f"xstack=inputs={n}:layout={lay}:fill=black[o]" if n > 1 else "null[o]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-map", "[o]", "-frames:v", "1", str(out)],
                   check=True)
    print(out, f"({cols}x{rows}, mỗi ô 270px, trái→phải, trên→dưới: " + ", ".join(f"{float(t):.1f}s" for t in ts) + ")")


def imgsearch(pid, query, n=12):
    from . import imgsearch as IS
    IS.print_results(*IS.search(P.Ctx(pid).path("work"), query, int(n)))


def imgpage(pid, page_url, n=16):
    from . import imgsearch as IS
    IS.print_results(*IS.from_page(P.Ctx(pid).path("work"), page_url, int(n)))


def img(pid, url, name, source=""):
    c = P.Ctx(pid)
    if url.startswith("#"):
        from .imgsearch import resolve
        url, page = resolve(c.path("work"), url)
        source = source or page
    d = c.path("assets_web")
    d.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    (d / name).write_bytes(urllib.request.urlopen(req, timeout=30).read())
    from . import imgio
    im = imgio.imread(d / name)
    if im is None:
        (d / name).unlink(missing_ok=True)
        raise SystemExit(f"LỖI: {url} không phải ảnh (trang web/bị chặn) — chọn link ảnh khác (đuôi .jpg/.png)")
    imgio.imwrite(d / name, im, [1, 92])   # chuẩn hóa về đúng định dạng theo đuôi file (webp/avif → jpg…)
    sj = d / "illus_sources.json"
    src = json.loads(sj.read_text(encoding="utf-8")) if sj.exists() else {}
    src[name] = source or url
    sj.write_text(json.dumps(src, ensure_ascii=False, indent=1), encoding="utf-8")
    print(d / name)


def speed(pid, v):
    c = P.Ctx(pid)
    if c.project.plan is None:
        raise SystemExit("chưa có plan — chạy design.py trước")
    c.project.plan.speed = min(1.5, max(0.8, float(v)))
    c.save()
    print(f"tốc độ xuất ×{c.project.plan.speed:g} — app áp lúc xuất, không cần đổi timing chữ/MG")


def channel(pid, ch):
    from . import channels as CH
    if ch not in CH.NAMES and ch != "none":
        raise SystemExit("kênh phải là một trong: " + "|".join(CH.NAMES) + "|none")
    d = CH.assign(P.PROJECTS / pid, ch, "claude")
    if d.get("source") == "user":
        print(f"người dùng đã chọn kênh {CH.NAMES.get(d['channel'], 'không kênh')} — giữ nguyên")
    else:
        print(f"kênh: {CH.NAMES.get(d['channel'], 'không kênh (nền xanh mặc định)')}" + (f" · nền {d['bg']}" if d.get("bg") else "")
              + " — app tự áp nền + màu thẻ MG theo kênh, không cần chỉnh tone trong design_mg")


def main():
    # bản đóng gói (nuitka) không chạy được `-m` theo kiểu __main__ → app gọi thẳng main()
    if len(sys.argv) < 2 or sys.argv[1] not in CMDS:
        print(__doc__)
        return
    cmd, *a = sys.argv[1:]
    CMDS[cmd](*a)


def hfwords(pid, f0, f1):
    from .th_hf import words_tl
    ws = words_tl(pid, int(f0), int(f1))
    print(json.dumps({"type": "text", "text": " ".join(w for w, _ in ws), "word_times": [t for _, t in ws], "reveal": "words",
                      "font": "bold", "size": 64, "stroke": 6, "max_w": 940, "x": "50%", "y": "78%", "active_color": "#FFD34D",
                      "start": 0, "duration": round((int(f1) - int(f0)) / 30, 3)}, ensure_ascii=False))


def icon3d(*kw):
    """tra kho icon 3D dùng chung: tools icon3d <từ khoá tiếng Anh> → dùng "icon": "3d:<id>"."""
    from .icons3d import find
    rs = find(" ".join(kw))
    if not rs:
        print("không có — thử từ khoá tiếng Anh khác (vd house, money, pill, chart, food)")
    for e in rs:
        print(f"3d:{e['id']:<30} {e['title']}  [{e['group']}]")


def taste(cmd="list", *a):
    """taste add "<lời người dùng>" [skill|all] · taste list [skill] · taste forget <id> — gu người dùng (thagent/taste.py)."""
    from . import taste as TS
    if cmd == "add":
        it = TS.add(a[0], a[1] if len(a) > 1 else "all")
        print(f"đã ghi {it['id']}: “{it['text']}” ({it['style']})")
    elif cmd == "forget":
        print("đã bỏ" if TS.forget(a[0]) else "không có góp ý này")
    else:
        for it in TS.active(a[0] if a else ""):
            print(f"{it['id']}  [{it['style']}]  {it['text']}")


def brand(pid, url, slug=None):
    """brand <dự-án> <url> [slug] — logo, icon, og:image, màu thương hiệu → assets_web/brand_<slug>/ (thagent/brandkit.py)."""
    from . import brandkit as BK
    BK.brand(_pdir(pid), url, slug)


def webshot(pid, url, name=None, w=1280, h=800):
    """webshot <dự-án> <url> [tên.jpg] [rộng] [cao] — ảnh chụp trang web thật → assets_web/."""
    from . import brandkit as BK
    BK.webshot(_pdir(pid), url, name, int(w), int(h))


def cutout(pid, src, name=None):
    """cutout <dự-án> <ảnh> [tên.png] — xoá nền vật thật → PNG trong suốt assets_web/c_<tên>.png (cảnh tối giản m_title / m_object)."""
    from . import brandkit as BK
    BK.cutout(_pdir(pid), src, name)


def paper(pid, src, name=None, mode=""):
    """paper <dự-án> <ảnh> [tên.png] [full] — xoá nền → sticker giấy cắt viền trắng → assets_web/p_<tên>.png.
    Người: tự cắt ngang thắt lưng (bán thân); thêm "full" để giữ cả người (chỉ khi dáng đẹp)."""
    from . import brandkit as BK
    BK.paper(_pdir(pid), src, name if name and name != "full" else None, full=(mode == "full" or name == "full"))


def _pdir(pid):
    from pathlib import Path as _P
    p = _P(pid)
    if p.is_dir():
        return p
    from . import pipeline as P
    return P.PROJECTS / pid


def style(pid, group=None, *why):
    """style <dự-án> [nhóm] [lý do] — tự nhận diện nhóm nội dung → phong cách chủ đạo + điểm nhấn (thagent/contentstyle.py)."""
    from . import contentstyle as CS
    d = CS.choose(_pdir(pid), group, " ".join(why))
    print(f"nhóm: {d['group']} — {d['name']}" + (" (tự nhận diện)" if d.get("auto") else "") + (" · người dùng đã chọn, giữ nguyên" if d["source"] == "user" else ""))
    print(f"chủ đạo: {d['main']}\nđiểm nhấn: {d['accents']}\ngiọng: {d['tone']} → {d['tone_hint']}")
    if d.get("avoid"):
        print("tránh: " + d["avoid"])
    if d.get("scores"):
        print("điểm: " + ", ".join(f"{k} {v}" for k, v in d["scores"].items()) + "  — đọc lời thật; sai thì: tools style <dự-án> <nhóm> <lý do>")


def logo(pid, name, domain=None):
    """logo <dự-án> "<tên app / hãng>" [tên-miền] — logo / icon CHÍNH THỨC → assets_web/logo_<tên>.png (C-Cut: logo trong app)."""
    from . import brandkit as BK
    out = BK.logo(_pdir(pid), name, domain)
    print(f"{out}  → s.photo(\"assets_web/{out.name}\", t, \"\", w=360, h=360, kb=False) hoặc icon cạnh tên (Read để kiểm)")


CMDS = {"brand": brand, "webshot": webshot, "paper": paper, "cutout": cutout, "taste": taste, "icon3d": icon3d, "where": where, "words": words, "fix": fix, "frames": frames, "img": img, "imgsearch": imgsearch, "imgpage": imgpage, "speed": speed, "channel": channel, "hfwords": hfwords, "style": style, "logo": logo}

if __name__ == "__main__":
    main()
