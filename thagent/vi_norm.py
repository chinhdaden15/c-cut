"""Kịch bản → LỜI ĐỌC tiếng Việt cho bộ đọc (TTS). Phụ đề vẫn giữ chữ gốc của kịch bản.

Bộ đọc tiếng Việt đoán sai chữ số, ký hiệu, chữ viết tắt, tên hãng tiếng Anh ("1/11/2026", "1,5", "25.000đ", "60m²", "kWh",
"VAT", "PVcomBank"…) → đọc sai chữ và bị đọc lại vô ích. Ở đây đổi hết sang chữ tiếng Việt đọc tự nhiên:
  1/11/2026 → ngày một tháng mười một năm hai nghìn không trăm hai mươi sáu · 10,7 triệu → mười phẩy bảy triệu
  1.901 → một nghìn chín trăm linh một · 30–40% → ba mươi đến bốn mươi phần trăm · 25.000đ → hai mươi lăm nghìn đồng
  60m² → sáu mươi mét vuông · VAT → vê a tê · CafeF → cà phê ép
Dùng chung cho so khớp chép lời ↔ kịch bản (t2v._align) để đọc đúng không bị coi là đọc sai."""
from __future__ import annotations

import re
import unicodedata

_DIG = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]

LETTER = {"a": "a", "b": "bê", "c": "xê", "d": "đê", "e": "e", "f": "ép", "g": "gờ", "h": "hát", "i": "i", "j": "gi",
          "k": "ca", "l": "lờ", "m": "em", "n": "en", "o": "o", "p": "pê", "q": "quy", "r": "rờ", "s": "ét", "t": "tê",
          "u": "u", "v": "vê", "w": "vê kép", "x": "ích", "y": "i", "z": "dét", "đ": "đê"}

# tên riêng / chữ viết tắt hay gặp → cách người Việt đọc (khoá viết thường, bỏ dấu chấm)
WORDS = {
    "vat": "vê a tê", "gdp": "gờ đê pê", "cpi": "xê pê i", "ceo": "xi i âu", "atm": "a tê em", "usd": "u ét đê",
    "vnd": "việt nam đồng", "vnđ": "việt nam đồng", "eur": "ơ rô", "ai": "a i", "app": "áp", "online": "on lai",
    "bđs": "bất động sản", "tnhh": "trách nhiệm hữu hạn", "tp": "thành phố", "tp.hcm": "thành phố hồ chí minh", "tphcm": "thành phố hồ chí minh",
    "hcm": "hồ chí minh", "sjc": "ét gi xê", "pnj": "pê en gi", "doji": "đô gi", "btmc": "bê tê em xê",
    "cbre": "xê bê e rờ e", "savills": "sa vin", "cafef": "cà phê ép", "vnexpress": "vi en ếch prét", "vneconomy": "vi en i cô nô mi",
    "pvcombank": "pê vê com banh", "vietcombank": "việt com banh", "techcombank": "tếch com banh", "vietinbank": "viết tin banh",
    "vpbank": "vê pê banh", "tpbank": "tê pê banh", "mbbank": "em bê banh", "mb": "em bê", "acb": "a xê bê", "bidv": "bê i đê vê",
    "agribank": "a gờ ri banh", "sacombank": "sa com banh", "hdbank": "hát đê banh", "vib": "vê i bê", "shb": "ét hát bê",
    "ocb": "o xê bê", "msb": "em ét bê", "seabank": "si banh", "shinhan": "sin han", "cake": "kếch", "timo": "ti mô",
    "momo": "mô mô", "zalopay": "da lô pây", "vnpay": "vê en pây", "mbs": "em bê ét", "ssi": "ét ét i", "vndirect": "vi en đai rếch",
    "vps": "vê pê ét", "hose": "hô xê", "hnx": "hát en ích", "vn-index": "vi en in đếch", "vnindex": "vi en in đếch",
    "grab": "gráp", "shopee": "sốp pi", "lazada": "la da đa", "tiki": "ti ki", "tiktok": "tích tốc", "youtube": "diu túp",
    "facebook": "phây búc", "zalo": "da lô", "google": "gu gồ", "iphone": "ai phôn", "samsung": "sam sung", "apple": "áp pồ",
    "vinfast": "vin phát", "vinhomes": "vin hôm", "vingroup": "vin grúp", "vinamilk": "vi na min", "viettel": "viết ten",
    "fpt": "ép pê tê", "chatgpt": "chát gi pi ti", "openai": "âu pần a i", "claude": "cờ lốt", "canva": "can va", "capcut": "cáp cát",
    "evn": "e vê en", "ev": "i vi", "suv": "ét u vê", "toyota": "tô yô ta", "honda": "hon đa", "hyundai": "huyn đai",
    "mazda": "mát đa", "ford": "pho", "tesla": "tét la", "byd": "bê i đi", "wifi": "oai phai", "ok": "ô kê",
    # từ tiếng Anh người Việt dùng hằng ngày → đọc kiểu Việt cho tự nhiên (không chêm giọng Anh giữa câu Việt);
    # tên riêng / từ khó (Harvard, Zuckerberg…) vẫn đi đường giọng Anh chuẩn ở voice.py
    "link": "linh", "links": "linh", "video": "vi đê ô", "videos": "vi đê ô", "clip": "cờ líp", "file": "phai", "files": "phai", "folder": "phôn đơ", "web": "uép", "website": "uép sai",
    "style": "xì tai", "zoom": "dum", "click": "cờ líc", "like": "lai", "share": "se", "comment": "còm men", "view": "viu",
    "sale": "seo", "sales": "seo", "marketing": "ma két tinh", "content": "con ten", "livestream": "lai trim", "live": "lai",
    "email": "i meo", "mail": "meo", "metro": "mê trô", "flycam": "phờ lai cam", "sonnet": "xon nét", "cartoon": "ca tun",
    "logo": "lô gô", "trend": "tren", "follow": "phô lô", "studio": "xờ tu đi ô", "camera": "ca mê ra", "laptop": "láp tốp",
    "hashtag": "hát tắc", "kol": "ca o eo", "koc": "ca o xê", "reels": "riu", "shorts": "sót", "channel": "chen nồ",
    "c-cut": "xi cắt", "ccut": "xi cắt", "review": "ri viu", "skill": "xờ kiu", "skills": "xờ kiu", "model": "mô đen", "meta": "mê ta", "thefacebook": "đờ phây búc", "facemash": "phây mát",
    "instagram": "in xờ ta gram", "messenger": "mét xen giơ", "netflix": "nét phờ lích", "spotify": "xờ pô ti phai",
    "android": "an đờ roi", "windows": "uyn đâu", "macbook": "mác búc", "ipad": "ai pát", "chrome": "crôm",
}

# cụm tiếng Anh nhiều chữ đọc kiểu Việt (khớp không phân biệt hoa thường, trước khi tách từ)
PHRASES = {"text to video": "tếch tu vi đê ô", "voice to motion": "voi tu mô sần", "talking head": "tóc kinh hét",
           "motion maps": "mô sần máp", "motion map": "mô sần máp", "motion graphics": "mô sần gờ ráp phích",
           "motion graphic": "mô sần gờ ráp phích", "google maps": "gu gồ máp", "news feed": "niu phít",
           "chữ the": "chữ đờ"}

UNIT = {  # đơn vị dính sau số (khoá viết thường)
    "%": "phần trăm", "đ": "đồng", "₫": "đồng", "vnd": "đồng", "vnđ": "đồng", "k": "nghìn", "tr": "triệu", "ty": "tỷ", "tỷ": "tỷ",
    "m²": "mét vuông", "m2": "mét vuông", "m³": "mét khối", "m3": "mét khối", "km²": "ki lô mét vuông", "km2": "ki lô mét vuông",
    "km": "ki lô mét", "m": "mét", "cm": "xen ti mét", "mm": "mi li mét", "ha": "héc ta", "kg": "ki lô gam", "g": "gam",
    "kwh": "ki lô oát giờ", "kw": "ki lô oát", "w": "oát", "mw": "mê ga oát", "km/h": "ki lô mét một giờ", "l": "lít", "ml": "mi li lít",
    "usd": "đô la", "$": "đô la", "h": "giờ", "p": "phút", "s": "giây", "x": "lần", "tuổi": "tuổi",
}


def _say3(n: int, full: bool) -> list[str]:
    h, t, u = n // 100, n // 10 % 10, n % 10
    out = []
    if h or full:
        out += [_DIG[h], "trăm"]
    if t == 0:
        if u and (h or full):
            out += ["linh", _DIG[u]]
        elif u:
            out += [_DIG[u]]
    elif t == 1:
        out += ["mười"] + ([{5: "lăm"}.get(u, _DIG[u])] if u else [])
    else:
        out += [_DIG[t], "mươi"] + ([{1: "mốt", 4: "tư", 5: "lăm"}.get(u, _DIG[u])] if u else [])
    return out


def say_int(n: int) -> str:
    """số nguyên → chữ đọc tự nhiên (2026 → hai nghìn không trăm hai mươi sáu, 25 → hai mươi lăm)."""
    if n == 0:
        return "không"
    if n < 0:
        return "âm " + say_int(-n)
    if n >= 10 ** 9:
        hi, lo = divmod(n, 10 ** 9)
        return say_int(hi) + " tỷ" + ((" " + _below_billion(lo, True)) if lo else "")
    return _below_billion(n, False)


def _below_billion(n: int, full: bool) -> str:
    out = []
    first = not full
    for div, unit in ((10 ** 6, "triệu"), (10 ** 3, "nghìn"), (1, "")):
        g = n // div % 1000
        if g:
            out += _say3(g, not first) + ([unit] if unit else [])
            first = False
        elif not first and div == 1:
            pass
    return " ".join(w for w in out if w)


def say_dec(intpart: str, frac: str | None) -> str:
    s = say_int(int(intpart.replace(".", "")))
    if frac:
        if len(frac) <= 2 and not frac.startswith("0"):
            s += " phẩy " + say_int(int(frac))
        else:
            s += " phẩy " + " ".join(_DIG[int(c)] for c in frac)
    return s


_NUM = r"\d{1,3}(?:\.\d{3})+|\d+"
_RE_DATE3 = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_RE_DATE2 = re.compile(r"^(\d{1,2})/(\d{1,2})$")
_RE_MY = re.compile(r"^(\d{1,2})/(\d{4})$")
_RE_TIME = re.compile(r"^(\d{1,2}):(\d{2})$")
_SPORT = [False]       # câu đang đọc nói về trận đấu (có từ thắng / thua / hòa / trận / tỷ số…) → "a-b" là tỷ số
_RE_SPORT = re.compile(r"(?i)\b(trận|thắng|thua|hòa|hoà|tỷ số|tỉ số|bàn thắng|hiệp|bóng đá|vs)\b")
_RE_SCORE = re.compile(r"^(\d{1,2})\s*[–\-—]\s*(\d{1,2})$")
SCORE_PREV = {"số", "thắng", "thua", "hòa", "hoà", "dẫn", "bại", "vs", "dẫn", "trận", "tỉ", "tỷ", "đấu", "vượt", "ngược", "bằng", "đánh", "bại", "thắng:", "hiệp", "chung", "kết", "quả", "với", "là"}
_RE_RANGE = re.compile(rf"^({_NUM})(?:,(\d+))?\s*[–\-—]\s*({_NUM})(?:,(\d+))?(.*)$")
_RE_NUMU = re.compile(rf"^([$]?)({_NUM})(?:,(\d+))?(.*)$")


def _unit(u: str) -> str | None:
    u0 = u.strip()
    if not u0:
        return ""
    k = u0.lower()
    if k in UNIT:
        return UNIT[k]
    if "/" in k:                                             # "đ/kWh", "triệu/m²", "km/h"
        a, b = k.split("/", 1)
        ua = UNIT.get(a, WORDS.get(a, a)) if a else ""
        ub = UNIT.get(b, WORDS.get(b, b))
        return (ua + " " if ua else "") + "một " + ub
    return None


_DATE_PREV = {"ngày", "hạn", "vào", "từ", "đến", "tới", "lúc", "hết", "sinh", "trước", "sau", "hôm", "tính", "kể", "cuối", "đầu", "khoảng",
              "sáng", "tối", "chiều", "đêm", "đúng", "bán", "chốt", "mở", "diễn", "ra", "nay", "hẹn", "ngày:", "tháng", "sớm", "muộn"}
_RE_DOT3 = re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})$")
_RE_DOT2 = re.compile(r"^(\d{1,2})\.(\d{1,2})$")


_TYLE = [False]        # câu đang nói về quy hoạch / bản vẽ → "1/500", "1/2000" là tỷ lệ, không phải ngày tháng
_RE_TYLE = re.compile(r"(?i)quy hoạch|tỷ lệ|tỉ lệ|bản đồ|bản vẽ|mặt bằng")


def _num_token(tok: str, prev: str) -> str | None:
    m = re.match(r"^1/(\d{3,6}|\d{1,3}\.\d{3})$", tok)
    if m:
        n = int(m.group(1).replace(".", ""))
        if n % 100 == 0 and prev != "tháng" and (n < 1900 or n > 2100 or _TYLE[0]):
            return "một trên " + say_int(n)
    m = _RE_DOT3.match(tok)                                  # "30.11.2026" → ngày tháng năm
    if m and 1 <= int(m.group(1)) <= 31 and 1 <= int(m.group(2)) <= 12:
        s = f"{say_int(int(m.group(1)))} tháng {say_int(int(m.group(2)))} năm {say_int(int(m.group(3)))}"
        return s if prev in ("ngày", "hôm") else "ngày " + s
    m = _RE_DOT2.match(tok)                                  # "1.12", "30.11" (có từ báo ngày trước) → ngày tháng; không thì giữ như số (phiên bản, giá…)
    if m and prev in _DATE_PREV and 1 <= int(m.group(1)) <= 31 and 1 <= int(m.group(2)) <= 12:
        d, mo = int(m.group(1)), int(m.group(2))
        return f"{say_int(d)} tháng {say_int(mo)}" if prev in ("ngày", "hôm") else f"ngày {say_int(d)} tháng {say_int(mo)}"
    m = _RE_DATE3.match(tok)
    if m and 1 <= int(m.group(1)) <= 31 and 1 <= int(m.group(2)) <= 12:
        s = f"{say_int(int(m.group(1)))} tháng {say_int(int(m.group(2)))} năm {say_int(int(m.group(3)))}"
        return s if prev in ("ngày", "hôm") else "ngày " + s
    m = _RE_MY.match(tok)
    if m and 1 <= int(m.group(1)) <= 12:
        s = f"{say_int(int(m.group(1)))} năm {say_int(int(m.group(2)))}"
        return s if prev == "tháng" else "tháng " + s
    m = _RE_DATE2.match(tok)
    if m:
        d, mo = int(m.group(1)), int(m.group(2))
        if (prev in ("ngày", "từ", "đến", "hôm", "tới", "trước", "sau", "vào", "hạn", "lúc", "hết", "ngày:", "sinh", "tính", "kể", "cuối", "đầu", "khoảng")
                or d >= mo) and 1 <= d <= 31 and 1 <= mo <= 12:      # "12/10", "25/11" → ngày tháng (d ≥ m); phân số chỉ khi tử < mẫu: "1/2", "3/4"
            return f"{say_int(d)} tháng {say_int(mo)}" if prev in ("ngày", "hôm") else f"ngày {say_int(d)} tháng {say_int(mo)}"
        return f"{say_int(d)} phần {say_int(mo)}"
    m = _RE_TIME.match(tok)
    if m and int(m.group(1)) < 24 and int(m.group(2)) < 60:
        return f"{say_int(int(m.group(1)))} giờ" + (f" {say_int(int(m.group(2)))}" if int(m.group(2)) else "")
    m = _RE_SCORE.match(tok)
    if m and (prev in SCORE_PREV or _SPORT[0]):
        return f"{say_int(int(m.group(1)))} {say_int(int(m.group(2)))}"       # tỷ số trận đấu "0-2", "10-0" → "không hai", "mười không" (không đọc "đến")
    m = _RE_RANGE.match(tok)
    if m:
        u = _unit(m.group(5))
        if u is not None:
            return f"{say_dec(m.group(1), m.group(2))} đến {say_dec(m.group(3), m.group(4))}" + (f" {u}" if u else "")
    m = _RE_NUMU.match(tok)
    if m:
        cur, ip, fr, rest = m.groups()
        u = _unit(rest)
        if u is None:
            return None
        s = say_dec(ip, fr)
        if cur == "$":
            u = (u + " " if u else "") + "đô la"
        return s + (f" {u}" if u else "")
    return None


CASE_ONLY = {"ai"}    # viết tắt trùng một từ tiếng Việt: chỉ đọc kiểu viết tắt khi viết HOA


_ENW = {}


def _en_word(w: str) -> bool:
    """từ IN HOA có trong từ điển tiếng Anh như một TỪ đọc liền (có nguyên âm, phiên âm không phải đánh vần từng chữ)."""
    k = w.lower()
    if k not in _ENW:
        try:
            from . import voice_en as EN
            ph = EN._lex().get(k) or ""
        except Exception:
            ph = ""
        _ENW[k] = bool(ph) and bool(re.search(r"[aeiou]", k)) and len(re.findall(r"ˈ|ˌ", ph)) < len(k)
    return _ENW[k]


def _has_vi(w: str) -> bool:
    return any(ord(c) > 127 for c in w)


# một tiếng Việt (đã bỏ dấu): phụ âm đầu + vần (nguyên âm 1–3 + phụ âm cuối) — "NGHE", "CHO", "TIN", "BAN" là chữ, không phải viết tắt
_VI_SYL = re.compile(r"(ngh|ng|nh|ch|gh|gi|kh|ph|qu|th|tr|[bcdđghklmnprstvx])?[aeiouy]{1,3}(ch|ng|nh|[cmnpt])?")


def _plain(w: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", w.lower()) if unicodedata.category(c) != "Mn").replace("đ", "d")


def is_vi_syllable(w: str) -> bool:
    return bool(_VI_SYL.fullmatch(_plain(w)))


def _word(w: str) -> str | None:
    """từ chữ (không số) → cách đọc; None = giữ nguyên."""
    k = w.lower().replace(".", "") if w.count(".") and not w.lower().startswith("tp.") else w.lower()
    if k in CASE_ONLY and not w.replace(".", "").isupper():   # "ai"/"Ai" là từ tiếng Việt — chỉ "AI" viết hoa mới đọc "a i"
        return None
    if k in WORDS:
        return WORDS[k]
    if len(w) >= 2 and w.isupper() and "." not in w and (_has_vi(w) or is_vi_syllable(w)):
        return w.lower()          # chữ IN HOA tiếng Việt ("NGHE", "MẠNH NHẤT") → đọc như chữ thường, KHÔNG đánh vần từng chữ cái
    if len(k) >= 2 and k in UNIT and not k.isalpha() or k in ("kwh", "kw", "km", "km²", "km2", "m²", "m³", "kg", "cm", "mm", "ml", "usd", "vnd", "vnđ"):
        return UNIT[k]
    if "/" in w and not re.search(r"\d", w):               # "triệu/m²", "đ/kWh"
        a, _, b = w.partition("/")
        ra, rb = (_word(a) or a) if a else "", _unit(b) or _word(b) or b
        return (ra + " " if ra else "") + "một " + rb
    if w.lower() in WORDS:
        return WORDS[w.lower()]
    if _has_vi(w):
        return None
    if re.fullmatch(r"[A-Z]{3,6}", w) and _en_word(w):      # IN HOA nhưng là TỪ đọc liền (SOHO, NASA, COVID, UNESCO) → đọc như từ, không đánh vần
        return w.capitalize()
    if re.fullmatch(r"[A-Z]{2,5}", w):                      # chữ viết tắt in hoa → đánh vần kiểu Việt
        return " ".join(LETTER[c] for c in w.lower())
    m = re.fullmatch(r"([A-Z]{2,4})([a-z]{3,})", w)          # "VPcom" kiểu ghép: phần in hoa đánh vần
    if m:
        return " ".join(LETTER[c] for c in m.group(1).lower()) + " " + m.group(2)
    return None


_SYM = {"+": "cộng", "=": "bằng", "×": "nhân", "≈": "khoảng", "~": "khoảng", "→": "thành", "&": "và", "÷": "chia", "@": "a còng"}
_SPLIT = re.compile(r"(\s+)")


def _anh(core: list[str]) -> list[str | None]:
    """từng từ của câu → cách đọc KIỂU VIỆT cho từ mượn tiếng Anh; None = để đường cũ quyết (tiếng Việt, số) ; "=" + từ = giữ nguyên cho giọng Anh
    (tên riêng, cụm dài tiếng Anh). Người dùng chốt: từ thông dụng LUÔN Việt hoá, không chêm giọng Anh vào giữa câu."""
    from . import viet_hoa as VH, voice_en as EN
    lex = EN._lex()
    sach = [re.sub(r"^\W+|\W+$", "", x) for x in core]
    loai = [EN._en_word(x, lex) if re.fullmatch(r"[A-Za-z][A-Za-z'’-]*", x or "") else 0 for x in sach]
    ngat = [bool(re.search(r"[,;:.!?…)”\"]$", x)) for x in core]
    biet = lambda x: x.lower() in WORDS or x.lower() in VH.MUON or (x.lower().endswith("s") and (x.lower()[:-1] in VH.MUON or x.lower()[:-1] in WORDS))
    ra: list[str | None] = [None] * len(core)
    i = 0
    while i < len(core):
        if not (loai[i] or (sach[i] and biet(sach[i]))):
            i += 1
            continue
        j = i
        while j + 1 < len(core) and not ngat[j] and (loai[j + 1] or (sach[j + 1] and biet(sach[j + 1]))):
            j += 1
        cum = sach[i:j + 1]
        la = [x for x in cum if not biet(x)]
        hoa = len(cum) >= 2 and all(x[0].isupper() or x.lower() in EN._GLUE for x in cum)
        ca_cum = bool(la) and any(loai[n] == 2 for n in range(i, j + 1)) and (len(cum) >= 3 or hoa)   # cụm dài / tên riêng nhiều chữ
        for n in range(i, j + 1):
            x, k = sach[n], sach[n].lower()
            if k in WORDS or (k in CASE_ONLY):
                continue                                     # đường cũ đọc theo bảng
            dau_cau = n == 0 or bool(re.search(r"[.!?…:]\W*$", core[n - 1]))
            if ca_cum:
                ra[n] = "=" + x if loai[n] else None
            elif biet(x) or x.islower() or (dau_cau and x[1:].islower()):
                ra[n] = VH.doc(x)
        i = j + 1
    return ra


def tts_text(text: str) -> str:
    """câu kịch bản → lời đọc thuần chữ tiếng Việt cho TTS (giữ dấu câu để ngắt nghỉ)."""
    text = unicodedata.normalize("NFC", text)
    for k, v in PHRASES.items():
        text = re.sub(rf"(?i)(?<![\w-]){re.escape(k)}(?![\w-])", v, text)
    _TYLE[0] = bool(_RE_TYLE.search(text))
    _SPORT[0] = bool(_RE_SPORT.search(text))
    text = re.sub(r"(?i)\b(số|thắng|thua|hòa|hoà|dẫn|bại|vs)\s+(\d{1,2})\s*[-–—]\s*(\d{1,2})\b", r"\1 \2-\3", text)   # "tỷ số 2 - 1" → "2-1"
    text = re.sub(r"(\d[\d.,]*)\s*([^\d\s–—\-.,;:!?]{1,6}(?:/[^\d\s–—\-.,;:!?]{1,6})?)\s*[–—\-]\s*(\d[\d.,]*)\s*\2(?![\w/])", r"\1–\3\2", text)   # "50km/h–70km/h" → "50–70km/h"
    text = re.sub(r"(\d)\s*([–—])\s*(\d)", r"\1\2\3", text)          # "30 – 40%" → một token
    text = re.sub(r"(\d)\s+(%)", r"\1\2", text)
    out, prev = [], ""
    parts = _SPLIT.split(text)
    anh = iter(_anh([p for p in parts if p and not p.isspace()]))
    for part in parts:
        if not part or part.isspace():
            out.append(part)
            continue
        va = next(anh)
        lead = re.match(r"^[\"“‘(\[«]*", part).group(0)
        trail = re.search(r"[\"”’)\]».,;:!?…]*$", part).group(0)
        core = part[len(lead):len(part) - len(trail)] if trail else part[len(lead):]
        if core.endswith(".") and _RE_NUMU.match(core[:-1] or "x"):
            core, trail = core[:-1], "." + trail
        rep = None
        if core in _SYM:
            rep = _SYM[core]
        elif re.search(r"\d", core):
            rep = _num_token(core, prev)
            if rep is None and "x" in core.lower():          # "x2", "2x"
                mm = re.fullmatch(r"[xX×](\d+(?:,\d+)?)|(\d+(?:,\d+)?)[xX×]", core)
                if mm:
                    v = mm.group(1) or mm.group(2)
                    a, _, b = v.partition(",")
                    rep = ("gấp " if mm.group(1) else "") + say_dec(a, b or None) + ("" if mm.group(1) else " lần")
            if rep is None:                                  # dãy có số lẫn chữ: đọc từng phần số
                rep = re.sub(rf"({_NUM})(?:,(\d+))?", lambda q: " " + say_dec(q.group(1), q.group(2)) + " ", core).strip()
                rep = re.sub(r"\s+", " ", rep.replace("/", " trên ").replace("-", " "))
                rep = re.sub(r"[A-Za-z]+", lambda q: (LETTER[q.group().lower()] if len(q.group()) == 1 and q.group().isupper() else _word(q.group()) or q.group()), rep)   # "CT2" → "xê tê hai" (không để TTS đoán thành "City")
        elif core and va:
            rep = va[1:] if va[0] == "=" else va
        elif core:
            rep = _word(core)
            if rep is None and "-" in core and not _has_vi(core):
                rep = " ".join(_word(x) or x for x in core.split("-") if x)
        out.append(lead + (rep if rep is not None else core) + trail)
        prev = (core or "").lower()
    s = "".join(out)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def spoken_words(word: str) -> list[str]:
    """một từ kịch bản / chép lời → các từ đọc (chữ thường, bỏ dấu câu) — để so khớp."""
    t = tts_text(word).lower()
    return [x for x in re.split(r"[^\w]+", t) if x]
