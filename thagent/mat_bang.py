"""Motion Maps — TỰ TÌM MẶT BẰNG DỰ ÁN trên mạng (người dùng chốt 2026-12-29: "người dùng không rảnh gửi vào thì app phải tự đi tìm").

- python -m thagent.mat_bang tim <dự án> "<tên dự án>" ["tên khác / tên tiếng Anh / tên cũ" …] [link trang …] [--toa "T1|T2"]
    link = trang WebSearch tìm được (chủ đầu tư, trang dự án, môi giới, báo) — NGUỒN CHÍNH: app lục hết ảnh trong từng trang và tự đi tiếp
    vào mục Mặt bằng / Layout cùng website; kèm nhiều câu tìm ảnh chạy song song. Tải bản gốc, bỏ ảnh nhỏ / ảnh trùng / ảnh chụp,
    xếp ảnh giống bản vẽ lên trước → work/mat_bang/bang.jpg (đánh số, Read để chọn) + work/mat_bang/tim.json (nguồn từng ảnh).
    Chạy lại với tên khác thì cộng dồn, không mất ảnh cũ.
- python -m thagent.mat_bang lay <dự án> <số> <tên.jpg>          chép bản gốc đã chọn vào assets_web/ kèm nguồn
- python -m thagent.mat_bang ket_luan <dự án> co <tên.jpg> "<nguồn, toà, đối chiếu gì>"
                                         … khong "<đã tìm ở đâu>" <link trang đã mở> <link> <link> …
                                         … khong_can "<vì sao: đất nền, hạ tầng, cả khu đô thị…>"
                                         … dung_2d "<có mặt bằng mà vẫn 2D: người dùng muốn 2D / bản vẽ thiếu diện tích…>"
- kiem(): app gọi trước khi xuất video Motion Maps mới — chưa tìm mà đã làm 2D thì trả việc lại cho Claude.
"""
from __future__ import annotations

import io
import itertools
import json
import re
import shutil
import sys
import time
import unicodedata
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, TimeoutError as QuaHan, as_completed
from pathlib import Path

CAU = ("mặt bằng tầng điển hình {t}", "mặt bằng căn hộ {t}", "mặt bằng tầng {t} diện tích căn", "layout căn hộ {t}", "{t} floor plan",
       "{t} typical floor plan apartment", "mặt bằng tổng thể {t}")
CAU_TOA = ("mặt bằng {t} tháp {o}", "mặt bằng tầng {t} toà {o}")
TU_VE = re.compile(r"mat[-_ ]?bang|floor[-_ ]?plan|layout|tang[-_ ]?dien[-_ ]?hinh|typical|site[-_ ]?plan|can[-_ ]?ho|\bmb\b", re.I)
BO = re.compile(r"logo|icon|avatar|banner|sprite", re.I)
KIEU = {"co", "khong", "khong_can", "dung_2d"}
TOI_DA = 28                       # số ảnh trên bảng
LUC = 8                           # số trang tự lục thêm từ kết quả tìm ảnh
SAU = 4                           # mỗi website đi tiếp tối đa chừng này trang con (mục Mặt bằng…)
ANH = re.compile(r"""(?:https?:)?//[^\s"'<>\\()]+?\.(?:jpe?g|png|webp)|(?<=["'(=])/[^\s"'<>\\()]+?\.(?:jpe?g|png|webp)""", re.I)


def _ascii(s: str) -> str:
    return unicodedata.normalize("NFKD", str(s).replace("đ", "d").replace("Đ", "D")).encode("ascii", "ignore").decode().lower()


def _co_ten(r: dict, tens: list[str]) -> bool:
    """tên dự án có trong tiêu đề / link ảnh / link trang không (bỏ dấu, bỏ khoảng trắng)."""
    x = re.sub(r"[^a-z0-9]", "", _ascii(urllib.parse.unquote(f"{r.get('title')} {r.get('url')} {r.get('page')}")))
    return any(re.sub(r"[^a-z0-9]", "", _ascii(t)) in x for t in tens)


def _ve(im) -> float:
    """0..1: giống bản vẽ (nền phẳng một màu, ít màu) chứ không phải ảnh chụp."""
    import numpy as np
    a = np.asarray(im.convert("RGB").resize((160, 160)), np.int16)
    q = (a // 24).reshape(-1, 3)
    _, n = np.unique(q[:, 0] * 400 + q[:, 1] * 20 + q[:, 2], return_counts=True)
    phang = n.max() / n.sum()                                         # mảng màu lớn nhất
    sang = float((a.min(2) > 200).mean())
    return float(min(1.0, phang * 1.4 + sang * 0.35))


def _van_tay(im) -> int:
    import numpy as np
    g = np.asarray(im.convert("L").resize((17, 16)), np.int16)         # 256 điểm: hai toà vẽ gần giống nhau vẫn phải tách được (đo: cùng ảnh ≤ 4, khác toà ≥ 45)
    return int("".join("1" if x else "0" for x in (g[:, 1:] > g[:, :-1]).ravel()), 2)


def _goc(u: str) -> list[str]:
    """link bản lớn nhất có thể (bỏ đuôi cỡ nhỏ của WordPress) rồi tới link gốc."""
    to = re.sub(r"-\d{2,4}x\d{2,4}(?=\.(?:jpe?g|png|webp)\b)", "", u, flags=re.I)
    return list(dict.fromkeys([to, u]))


def _tai(r: dict):
    from PIL import Image
    for u in _goc(r["url"]):
        try:
            im = Image.open(io.BytesIO(_lay(u, 12))); im.load()
            if im.mode in ("RGBA", "LA", "P"):                        # bản vẽ nền trong suốt → nền trắng (không thì nét đen trên nền đen)
                im = im.convert("RGBA"); nen = Image.new("RGBA", im.size, "white"); im = Image.alpha_composite(nen, im)
            return {**r, "url": u}, im.convert("RGB")
        except Exception:
            continue
    return r, None


def _song_song(fn, xs, han: float, luong=12) -> list:
    """chạy song song, hết hạn thì lấy những gì đã xong (một trang treo không giữ cả lệnh)."""
    ex = ThreadPoolExecutor(luong); out = []
    fs = [ex.submit(fn, x) for x in xs]
    try:
        for f in as_completed(fs, timeout=han):
            try:
                out.append(f.result())
            except Exception:
                pass
    except (QuaHan, TimeoutError):                                    # Python < 3.11: hai lớp khác nhau
        pass
    ex.shutdown(wait=False, cancel_futures=True)
    return out


def _lay(u: str, han: float) -> bytes:
    """tải có thử lại: mạng yếu hay rớt một lần rồi được (bị web từ chối 4xx thì thôi, không thử lại)."""
    from .imgsearch import _get
    for lan in range(3):
        try:
            return _get(u, han)
        except Exception as e:
            if lan == 2 or 400 <= (getattr(e, "code", 0) or 0) < 500:
                raise
            time.sleep(0.7 * (lan + 1))
    raise OSError(u)


def _trang(u: str, tens: list[str]) -> tuple[str, list[dict], list[str], str]:
    """đọc một trang → (link, ảnh trong trang, link con nên xem tiếp, lỗi)."""
    import html
    try:
        doc = _lay(u, 15).decode("utf-8", "ignore")
    except Exception as e:
        return u, [], [], f"{type(e).__name__} {getattr(e, 'code', '') or getattr(e, 'reason', '')}".strip()[:90]
    doc = html.unescape(doc).replace("\\/", "/")
    td = html.unescape((re.search(r"<title[^>]*>([^<]*)", doc, re.I) or [None, ""])[1]).strip()
    trong = _co_ten({"title": doc[:400000]}, tens)                      # trang có nhắc tên dự án không
    anh: dict[str, dict] = {}
    for tag in re.findall(r"<img\b[^>]*>", doc, re.I):                 # chú thích ảnh hay ghi rõ "mặt bằng tầng…"
        m = ANH.search(tag); alt = re.search(r'\balt=["\']([^"\']*)', tag, re.I)
        if m and alt and alt.group(1).strip():
            anh[urllib.parse.urljoin(u, m.group(0))] = {"title": alt.group(1).strip(), "rieng": True}
    for m in ANH.finditer(doc):
        anh.setdefault(urllib.parse.urljoin(u, m.group(0)), {"title": td})
    rs = [{"url": x, "page": u, "title": v["title"], "rieng": v.get("rieng", False), "trong_trang": trong} for x, v in anh.items() if not BO.search(x)]
    con = []
    if trong:
        goc = urllib.parse.urlparse(u).netloc
        for h, chu in re.findall(r'<a\b[^>]*href=["\']([^"\'#]+)[^>]*>(.*?)</a>', doc, re.I | re.S):
            v = urllib.parse.urljoin(u, h)
            if urllib.parse.urlparse(v).netloc == goc and v != u and not re.search(r"\.(?:jpe?g|png|webp|pdf|gif)$", v, re.I) and re.search(r"mat[-_ ]?bang|layout|floor[-_ ]?plan", _ascii(v + " " + re.sub("<[^>]+>", " ", chu))) \
                    and _co_ten({"title": re.sub("<[^>]+>", " ", chu), "url": v}, tens) and not re.search(r"cho[-_ ]thue|\bban[-_]nha|\?", _ascii(v)):
                con.append(v)
    return u, rs, list(dict.fromkeys(con))[:SAU], ""


def tim(pdir, tens: list[str], toa: list[str] | None = None, link: list[str] | None = None) -> dict:
    from . import imgsearch as IS
    d = Path(pdir) / "work" / "mat_bang"; d.mkdir(parents=True, exist_ok=True)
    f = d / "tim.json"
    cu = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"cau": [], "ten": [], "anh": []}
    cau = [c.format(t=t) for t in tens for c in CAU] + [c.format(t=tens[0], o=o) for o in toa or [] for c in CAU_TOA]
    cau = [c for c in dict.fromkeys(cau) if c not in cu["cau"]]
    moi: dict[str, dict] = {}
    for rs in _song_song(lambda q: IS.results(q, 30), cau, 40, 6):
        for r in rs:
            moi.setdefault(r["url"], r)
    ten = list(dict.fromkeys(cu["ten"] + tens))
    # trang người gọi đưa + trang có tên dự án trong kết quả tìm ảnh → lục hết ảnh, rồi đi tiếp vào mục Mặt bằng cùng website
    diem: dict[str, int] = {}
    for r in moi.values():
        if r.get("page") and _co_ten(r, ten):
            diem[r["page"]] = diem.get(r["page"], 0) + 1 + 2 * bool(TU_VE.search(_ascii(r["page"])))
    da_luc = cu.setdefault("trang", {})
    lot = [u for u in dict.fromkeys([*(link or []), *sorted(diem, key=lambda p: -diem[p])[:LUC]]) if not str(da_luc.get(u, "")).endswith("ảnh")]      # trang lần trước rớt mạng thì mở lại
    for _ in range(2):
        con = []
        for u, rs, tiep, loi in _song_song(lambda x: _trang(x, ten), lot, 35, 12):
            da_luc[u] = loi or f"{len(rs)} ảnh"
            con += tiep
            for r in rs:
                moi.setdefault(r["url"], r)
        for u in lot:
            da_luc.setdefault(u, "quá hạn, chưa đọc được")
        lot = [u for u in dict.fromkeys(con) if u not in da_luc][:16]
        if not lot:
            break
    da = {a["url"] for a in cu["anh"]}
    ung = [r for r in moi.values() if r["url"] not in da and not BO.search(r["url"])]
    diem0 = lambda r: 2 * _co_ten(r, ten) + 2 * bool(TU_VE.search(_ascii(f"{r.get('title')} {urllib.parse.unquote(r['url'])}"))) + 2 * bool(r.get("trong_trang"))
    ung = sorted((r for r in ung if _co_ten(r, ten) or r.get("trong_trang")), key=lambda r: -diem0(r))
    # web hay để 5–6 cỡ của một ảnh (…-600x424.jpg): chỉ tải cỡ lớn nhất, để dành suất cho ảnh khác
    co = lambda u: next((int(m[1]) for m in [re.search(r"-(\d{2,4})x\d{2,4}(?=\.\w+$)", u)] if m), 99999)
    nhom: dict[str, dict] = {}
    for r in ung:
        k0 = re.sub(r"-\d{2,4}x\d{2,4}(?=\.\w+$)", "", r["url"])
        if k0 not in nhom:
            nhom[k0] = dict(r)
        else:
            g = nhom[k0]
            if co(r["url"]) > co(g["url"]):
                g["url"] = r["url"]
            if r.get("rieng") and not g.get("rieng"):
                g.update(title=r["title"], rieng=True)
    # chia đều suất cho từng trang, trang nhiều ảnh không chiếm hết
    theo: dict[str, list] = {}
    for r in nhom.values():
        theo.setdefault(r.get("page") or "", []).append(r)
    ung = [r for hang in itertools.zip_longest(*theo.values()) for r in hang if r][:180]
    tay = [(a["van_tay"], a) for a in cu["anh"]]
    for r, im in _song_song(_tai, ung, 60, 20):
        if im is None or max(im.size) < 640 or min(im.size) < 360:
            continue
        v = _van_tay(im)
        trung = next((a for h, a in tay if bin(h ^ v).count("1") <= 12), None)
        a = {"url": r["url"], "trang": r.get("page") or r["url"], "tieu_de": r.get("title", "")[:120], "co": list(im.size), "van_tay": v,
             "ve": round(_ve(im), 2)}
        rieng = f"{a['tieu_de'] if r.get('rieng', True) else ''} {urllib.parse.unquote(urllib.parse.urlparse(a['url']).path)}"      # chữ của CHÍNH tấm ảnh; tiêu đề trang không tính (ảnh dự án khác hay nằm cùng trang)
        a["dung_ten"], a["chu_ve"] = _co_ten({"title": rieng}, ten), bool(TU_VE.search(_ascii(rieng)))
        if a["ve"] < 0.3 and not TU_VE.search(_ascii(a["tieu_de"] + urllib.parse.unquote(a["url"]))):      # ảnh chụp phong cảnh / nội thất
            continue
        if trung is not None:                                         # cùng một ảnh: giữ bản lớn hơn
            if im.width * im.height <= trung["co"][0] * trung["co"][1]:
                continue
            a["so"] = trung["so"]; cu["anh"].remove(trung); tay = [(h, x) for h, x in tay if x is not trung]
        else:
            a["so"] = 1 + max([x["so"] for x in cu["anh"]] or [0])
        a["tep"] = f"{a['so']:03d}.jpg"
        im.save(d / a["tep"], quality=94)
        cu["anh"].append(a); tay.append((v, a))
    cu.update(ten=ten, cau=cu["cau"] + cau, luc=time.strftime("%Y-%m-%d %H:%M"))
    cu["anh"].sort(key=lambda a: -(a["ve"] + 0.5 * a["dung_ten"] + 0.35 * a["chu_ve"] - 1.0 * (a["ve"] < 0.3 and not a["chu_ve"]) + min(0.3, max(a["co"]) / 8000)))
    f.write_text(json.dumps(cu, ensure_ascii=False, indent=1), encoding="utf-8")
    if cu["anh"]:
        _bang(d, cu["anh"][:TOI_DA])
    return cu


def _bang(d: Path, anh: list[dict]) -> None:
    from PIL import Image, ImageDraw, ImageFont
    cols, cw, ch = 4, 460, 400
    b = Image.new("RGB", (cols * cw, ((len(anh) + cols - 1) // cols) * ch), (24, 24, 24)); dr = ImageDraw.Draw(b)
    try:
        fo = ImageFont.load_default(26)
    except TypeError:                                                 # Pillow cũ
        fo = ImageFont.load_default()
    for i, a in enumerate(anh):
        x, y = i % cols * cw, i // cols * ch
        im = Image.open(d / a["tep"]); im.thumbnail((cw - 10, ch - 10))
        b.paste(im, (x + (cw - im.width) // 2, y + (ch - im.height) // 2))
        dr.rectangle([x + 4, y + 4, x + 58, y + 38], fill=(255, 200, 0)); dr.text((x + 10, y + 6), str(a["so"]), fill=(0, 0, 0), font=fo)
    b.save(d / "bang.jpg", quality=88)


def in_ra(d: Path, k: dict) -> None:
    hong = [f"{u} ({v})" for u, v in (k.get("trang") or {}).items() if not v.endswith("ảnh")]
    if hong:
        print("Trang không đọc được (chặn máy / quá hạn) — mở bằng WebFetch hoặc tìm trang khác:\n  " + "\n  ".join(hong[:8]))
    if not k["anh"]:
        print("KHÔNG thấy ảnh nào — chưa phải là không có: WebSearch \"mặt bằng <tên>\", \"<tên> floor plan\", \"dự án <tên>\" rồi chạy lại lệnh này kèm "
              "các LINK trang tìm được; thử cả tên thương mại, tên tiếng Anh, tên cũ, khu đô thị + mã toà.")
        return
    print(f"{d / 'bang.jpg'}  ← Read bảng này, tìm MẶT BẰNG TẦNG (nhiều căn quanh lõi thang, có mã căn / diện tích). Bản gốc: {d}/<số>.jpg")
    for a in k["anh"][:TOI_DA]:
        print(f"{a['so']:>3}  {a['co'][0]}x{a['co'][1]:<5} {'đúng tên  ' if a['dung_ten'] else 'theo trang'}  {urllib.parse.urlparse(a['trang']).netloc:<26} {a['tieu_de'][:70]}")
    print("đúng tên = chú thích / tên tệp của chính tấm ảnh có tên dự án; theo trang = chỉ nằm trong trang nhắc tới dự án, có thể là DỰ ÁN KHÁC: "
          "phải thấy tên dự án hoặc mã toà ngay trên bản vẽ mới dùng.")
    print(f"đã tìm {len(k['cau'])} câu, lục {len(k.get('trang', []))} trang. Ảnh môi giới hay gắn nhầm dự án khác: đối chiếu hình chân toà với ảnh vệ tinh trước khi dùng.")


def lay(pdir, so: int, ten: str) -> Path:
    d = Path(pdir) / "work" / "mat_bang"
    k = json.loads((d / "tim.json").read_text(encoding="utf-8"))
    a = next((x for x in k["anh"] if x["so"] == so), None)
    if a is None:
        raise SystemExit(f"không có ảnh số {so}")
    w = Path(pdir) / "assets_web"; w.mkdir(exist_ok=True)
    from PIL import Image
    Image.open(d / a["tep"]).save(w / Path(ten).name, quality=95)
    sj = w / "illus_sources.json"
    s = json.loads(sj.read_text(encoding="utf-8")) if sj.exists() else {}
    s[Path(ten).name] = a["trang"]
    sj.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    return w / Path(ten).name


def ket_luan(pdir, kieu: str, *a: str) -> dict:
    if kieu not in KIEU:
        raise SystemExit(f"kết luận “{kieu}” không có: {' | '.join(sorted(KIEU))}")
    pdir = Path(pdir)
    if kieu == "co":
        if len(a) < 2 or not (pdir / "assets_web" / a[0]).exists() and not (pdir / "tu_lieu" / a[0]).exists():
            raise SystemExit("co: cần tên tệp mặt bằng có thật trong assets_web/ hoặc tu_lieu/ + câu ghi nguồn")
        k = {"kieu": kieu, "tep": a[0], "ghi": a[1]}
    else:
        link = [x for x in a[1:] if x.startswith("http")]
        if not a or len(a[0]) < 12:
            raise SystemExit(f"{kieu}: ghi rõ lý do")
        if kieu == "khong":
            if not (pdir / "work" / "mat_bang" / "tim.json").exists():
                raise SystemExit("khong: chưa chạy lệnh `tim` — tìm trước rồi mới kết luận")
            if len(set(link)) < 3:
                raise SystemExit("khong: ghi ≥ 3 link trang đã mở ra xem (trang chủ đầu tư, trang dự án, môi giới / báo)")
        k = {"kieu": kieu, "ghi": a[0], "link": link}
    d = pdir / "work" / "mat_bang"; d.mkdir(parents=True, exist_ok=True)
    (d / "ket_luan.json").write_text(json.dumps(k, ensure_ascii=False, indent=1), encoding="utf-8")
    return k


def doc(pdir) -> dict | None:
    try:
        return json.loads((Path(pdir) / "work" / "mat_bang" / "ket_luan.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def kiem(pdir, comp: str) -> str | None:
    """trước khi xuất video Motion Maps MỚI → lời trả việc nếu Claude bỏ qua bước tìm mặt bằng; None = được xuất."""
    pdir = Path(pdir)
    if comp.startswith("Khu3D") or (pdir / "out.mp4").exists() or (pdir / "plan_ready.used.json").exists():      # đã 3D, hoặc đang sửa video đã xuất
        return None
    k, pid = doc(pdir), pdir.name
    if k is None:
        return (f"CHƯA TÌM MẶT BẰNG mà đã làm kiểu 2D. Chạy `.venv/bin/python -m thagent.mat_bang tim {pid} \"<tên dự án>\" \"<tên khác>\"`, Read bảng ảnh, "
                "tìm thêm theo references/3d/du-lieu.md §2, rồi ghi `mat_bang ket_luan`. Có mặt bằng tầng thật thì dựng 3D (video dài cũng vậy, §7). "
                "Chủ đề là đất nền / hạ tầng / cả khu đô thị thì ghi `ket_luan khong_can \"<lý do>\"` và giữ bản 2D.")
    if k.get("kieu") == "co":
        return (f"Đã có mặt bằng tầng thật ({k.get('tep')}) mà vẫn xuất 2D. Dựng 3D (SKILL.md §7), hoặc nếu có lý do chính đáng thì ghi "
                f"`.venv/bin/python -m thagent.mat_bang ket_luan {pid} dung_2d \"<lý do>\"`.")
    return None


def main() -> None:
    from . import pipeline as P
    a = sys.argv[1:]
    if len(a) < 3 or a[0] not in ("tim", "lay", "ket_luan"):
        print(__doc__); return
    pdir = P.PROJECTS / a[1]
    if not pdir.is_dir():
        raise SystemExit(f"không có dự án {a[1]}")
    if a[0] == "tim":
        x, toa = a[2:], []
        if "--toa" in x:
            i = x.index("--toa"); toa = [t.strip() for t in "".join(x[i + 1:i + 2]).split("|") if t.strip()]; del x[i:i + 2]
        link = [t for t in x if t.startswith("http")]
        in_ra(pdir / "work" / "mat_bang", tim(pdir, [t for t in x if t.strip() and t not in link] or [pdir.name], toa, link))
    elif a[0] == "lay":
        print(lay(pdir, int(a[2].lstrip("#")), a[3]))
    else:
        print("đã ghi kết luận:", json.dumps(ket_luan(pdir, *a[2:]), ensure_ascii=False))


if __name__ == "__main__":
    main()
