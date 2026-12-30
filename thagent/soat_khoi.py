"""Soát KHỐI ĐÈ / DÍNH NHAU trước khi xuất, chung mọi skill (người dùng chốt 29/12/2026: khối không đè, không dính, luôn hở một chút;
chỉ lớp nền đã làm mờ phía sau mới nằm dưới khối nhấn). Dựng mọi cảnh HyperFrames trong MỘT trình duyệt ẩn, tua tới vài mốc rồi đo bằng do_khoi.js.
Motion Maps dùng cùng bộ đo qua render.py --soat. Dự án đã xuất bằng bản cũ không soát (giữ nguyên như lúc đã chốt)."""
from __future__ import annotations

import hashlib
import html as HT
import json
import re
import shutil
import subprocess
from pathlib import Path

from .paths import ROOT

JS = ROOT / "assets" / "kiem" / "do_khoi.js"                  # trong assets: bản đóng gói (đã biên dịch) vẫn mang theo
LO = 24                                                        # số cảnh mỗi lần mở trình duyệt
_GOC = '<script src="assets/gsap.min.js"></script>'


def ham() -> str:
    s = JS.read_text(encoding="utf-8")
    return s[s.index("()=>"):].strip()


JS_DAU = JS.with_name("do_dau.js")                            # đo dấu tiếng Việt bị xén (người dùng chốt 29/12/2026: dấu phải hiện đủ)


def ham_dau() -> str:
    s = JS_DAU.read_text(encoding="utf-8")
    return s[s.index("()=>"):].strip()


DAU = .7                                                       # giây: tới lúc này đầu cảnh phải có hình / chữ
_TRONG = """()=>{const mo=e=>{let o=1;for(let p=e;p&&p.nodeType==1;p=p.parentElement){const s=getComputedStyle(p);if(s.display=='none'||s.visibility=='hidden')return 0;o*=+s.opacity}return o};
const to=(r,a)=>r.width*r.height>a&&r.right>0&&r.bottom>0&&r.left<innerWidth&&r.top<innerHeight,k=innerWidth*innerHeight;
for(const e of document.body.querySelectorAll('*')){if(['SCRIPT','STYLE'].includes(e.tagName))continue;const r=e.getBoundingClientRect(),s=getComputedStyle(e);
const chu=[...e.childNodes].some(n=>n.nodeType==3&&n.data.trim())&&parseFloat(s.fontSize)>=24,hinh=['IMG','VIDEO','CANVAS'].includes(e.tagName)||s.backgroundImage.includes('url(');
let net=false;if(e.getTotalLength&&e.closest('svg')){try{const L=e.getTotalLength(),h=parseFloat(s.strokeDashoffset)||0,D=parseFloat(s.strokeDasharray)||0;net=(s.stroke!='none'||s.fill!='none')&&!(D>=L*.9&&Math.abs(h)>L*.9)}catch(_){}}
if((chu&&to(r,k*.0012)||(hinh||net)&&to(r,k*.012))&&mo(e)>.35)return false}return true}"""


def _trang(p: Path, k: int, moc: list[float]) -> None:
    h = p.read_text(encoding="utf-8").replace(_GOC, "<script>window.__timelines={}</script>" + _GOC)
    js = ("<script>document.fonts.ready.then(()=>{const DO=" + ham() + ",DD=" + ham_dau() + f",M={json.dumps(moc)},R=[];let i=0;"
          "const toi=()=>{if(i>=M.length)return parent.postMessage({k:" + str(k) + ",r:R},'*');const t=M[i];"
          "for(const l of Object.values(window.__timelines)){l.pause();l.seek(t,false)}"
          "document.querySelectorAll('.clip').forEach(e=>{const a=+e.dataset.start||0,b=a+(+e.dataset.duration||1e9);e.style.visibility=t>=a&&t<b?'visible':'hidden'});"
          "setTimeout(()=>{R.push([t,DO().concat((" + _TRONG + ")()?[['trống','','',0]]:[]).concat(DD().filter(x=>x[1]=='∅'||x[2]>.03||x[3]>.03).map(x=>['mất dấu',x[0],x[1],Math.round(Math.max(x[2],x[3])*100)]))]);i++;toi()},120)};setTimeout(toi,250)})</script></body>")
    p.write_text(h.replace("</body>", js), encoding="utf-8")


def do(canh: list[tuple[str, dict, list[float]]], d: Path, giu=False, lai=True) -> list[tuple[str, list | None]]:
    """canh = [(tên, spec HyperFrames, [giây…])] → [(tên, [[giây, [[loại, khối A, khối B, px]…]]…])]; cảnh không dựng được → None (kiem báo ra, không im lặng bỏ qua).
    Trình duyệt chưa kịp trả lời cảnh nào (máy đang nặng) → đo lại riêng từng cảnh một lần; vẫn không được → None."""
    from .hyper import compose as C, runtime as R, spec as S
    ch = R.managed_chrome()
    if not ch or not canh:
        return []
    d = Path(d).resolve()
    out = []
    for lo in range(0, len(canh), LO):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        fr, ten = "", {}
        for k, (tag, sp, moc) in enumerate(canh[lo:lo + LO]):
            try:
                p = C.build(S.normalize({**sp, "job_id": f"k{k}"}), d / f"p{k}")       # cảnh thật của các skill còn ở dạng rút gọn (layers)
            except Exception:
                out.append((tag, None))
                continue
            _trang(p, k, moc)
            ten[k] = tag
            fr += f'<iframe src="p{k}/index.html" style="border:0;width:{sp["width"]}px;height:{sp["height"]}px"></iframe>'
        (d / "all.html").write_text("<meta charset=utf-8><pre id=o></pre>" + fr + "<script>const O={};addEventListener('message',e=>{O[e.data.k]=e.data.r;"
                                    "document.getElementById('o').textContent='@@'+JSON.stringify(O)+'@@'})</script>", encoding="utf-8")
        try:
            r = subprocess.run([str(ch), "--headless", f"--user-data-dir={d / 'prof'}", "--no-sandbox", "--allow-file-access-from-files", "--hide-scrollbars",
                                "--virtual-time-budget=20000", "--dump-dom", (d / "all.html").as_uri()], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
            m = re.search(r'<pre id="o">@@(.*?)@@</pre>', r.stdout, re.S)      # chỉ đọc trong <pre>: mã nguồn trang cũng có chữ @@
            co = {int(k): v for k, v in json.loads(HT.unescape(m.group(1))).items()} if m else {}
        except (OSError, ValueError, subprocess.TimeoutExpired):
            co = {}
        for k, t in ten.items():
            if co.get(k) is not None:
                out.append((t, co[k]))
            elif lai:
                out += do([c for c in canh[lo:lo + LO] if c[0] == t], d.with_name(d.name + "_lai"), giu, lai=False)
            else:
                out.append((t, None))
    if not giu:
        shutil.rmtree(d, ignore_errors=True)
    return out


def kiem(canh: list[tuple[str, dict, list[float]]], d: Path) -> list[tuple[str, str]]:
    """lỗi để Claude sửa trước khi xuất. Kết quả nhớ theo nội dung cảnh (d/../soat_khoi.json) nên sửa một cảnh chỉ đo lại cảnh đó."""
    d = Path(d)
    nho_f = d.parent / "soat_khoi.json"
    try:
        nho = json.loads(nho_f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        nho = {}
    v = hashlib.sha1((ham() + _TRONG + ham_dau()).encode()).hexdigest()[:8]
    khoa = {t: v + hashlib.sha1(json.dumps([{k: x for k, x in sp.items() if k not in ("job_id", "output")}, m], sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:16]
            for t, sp, m in canh}
    moi = {khoa[t]: r for t, r in do([c for c in canh if khoa[c[0]] not in nho], d)}
    chua = [t for t, _, _ in canh if khoa[t] in moi and moi[khoa[t]] is None]
    moi = {k: x for k, x in moi.items() if x is not None}
    co = {k: x for k, x in {**nho, **moi}.items() if k in khoa.values()}
    if co != nho:
        nho_f.parent.mkdir(parents=True, exist_ok=True)
        nho_f.write_text(json.dumps(co, ensure_ascii=False), encoding="utf-8")
    out = [("warn", f"{t}: chưa đo được khối đè nhau (cảnh không mở được hoặc máy đang nặng) — xem kỹ ảnh tĩnh của cảnh này") for t in chua]
    for t, _, _ in canh:
        gop: dict = {}
        so = sum(1 for g, _ in co.get(khoa[t]) or [] if g != DAU)
        for giay, ls in co.get(khoa[t]) or []:
            for loai, a, b, px in ls:
                if loai == "trống":
                    if giay == DAU:                          # chỉ mốc đầu cảnh (nơi gọi có xin đo) mới tính
                        out.append(("error", f"{t}: {DAU} giây đầu chưa có gì trên hình (chỉ thấy nền) — cho chữ khoá hoặc hình chính vào ngay từ đầu cảnh, chi tiết theo lời vào sau"))
                    continue
                if giay == DAU:                              # đang bay vào, chưa xét đè / dính
                    continue
                gop.setdefault((loai, a, b), []).append((giay, px))
        for (loai, a, b), g in gop.items():
            if loai == "dính":
                out.append(("warn", f"{t}: khối “{a}” dính sát “{b}” (giây {g[0][0]:.1f} của cảnh) — để hở ít nhất 14 px"))
            elif loai == "mất dấu":
                if len(g) > 1 or so == 1:
                    out.append(("error", f"{t}: chữ “{a}” bị xén mất dấu ở chữ “{b}” (giây {g[0][0]:.1f} của cảnh) — hộp chữ hoặc khung cắt (overflow / clip-path) thấp hơn dấu: "
                                         "thêm padding trên .4em, dưới .34em cho phần tử tô màu và phần tử cắt"))
            elif loai == "ra khung":
                if len(g) > 1 or so == 1:
                    out.append(("error", f"{t}: chữ “{a}” bị mép khung hình cắt {max(p for _, p in g)} px (giây {g[0][0]:.1f} của cảnh) — dời vào trong / thu nhỏ"))
            elif len(g) > 1 or so == 1:            # chỉ thấy ở một mốc = lướt qua lúc đang chuyển động
                out.append(("error", f"{t}: {'chữ “' + a + '” vắt qua mép khối' if loai == 'chữ đè' else 'chữ “' + a + '” chồng lên chữ' if loai == 'chữ đè chữ' else 'khối “' + a + '” đè lên khối'} “{b}” {max(p for _, p in g)} px (giây {g[0][0]:.1f} của cảnh) — dời / thu lại cho hở ít nhất 14 px"))
    return out


def moc(giay: float, dau=False) -> list[float]:
    """mốc đo của một cảnh dài `giay`: lúc đã hiện gần đủ và lúc đã đủ (chưa vào phần rút lui). dau=True: đo thêm đầu cảnh có trống không."""
    m = {round(max(.1, giay * x), 2) for x in (.55, .72, .84)} - {DAU}
    return sorted(m | ({DAU} if dau and giay >= 1.6 else set()))


def du_an_cu(pdir) -> bool:
    try:
        from .kho_kieu import ban_cu
        return bool(ban_cu(Path(pdir)))
    except Exception:
        return False
