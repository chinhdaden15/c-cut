"""Từ mượn tiếng Anh trong câu tiếng Việt → đọc KIỂU VIỆT (người dùng chốt nhiều lần, gần nhất 2026-12-28):
"đường link", "video", "deadline", "feedback"… đọc như người Việt nói hằng ngày, KHÔNG chuyển sang giọng Anh giữa câu.
Chỉ đọc giọng Anh: tên riêng (Harvard, Proxima Centauri), cụm dài tiếng Anh, từ rất dài (≥ 4 âm tiết) không có trong bảng.

doc(từ) → bảng MUON (chép tay, ưu tiên) → tự phiên từ phát âm trong từ điển Anh (phien). None = không đổi."""
from __future__ import annotations

import re

MUON = {  # khoá viết thường
    # mạng, phần mềm
    "app": "áp", "apps": "áp", "update": "ấp đết", "upgrade": "ấp gờ rết", "upload": "ấp lốt", "download": "đao lốt", "online": "on lai",
    "offline": "óp lai", "internet": "in tơ nét", "website": "uép sai", "web": "uép", "blog": "bờ lóc", "vlog": "vờ lóc", "blogger": "bờ lóc gơ", "vlogger": "vờ lóc gơ",
    "podcast": "pót cát", "login": "lóc in", "logout": "lóc ao", "password": "pát uốt", "account": "ác cao", "admin": "át min", "user": "diu dơ",
    "server": "sơ vơ", "cloud": "cờ lao", "data": "đa ta", "code": "cốt", "coder": "cốt đơ", "bug": "bấc", "test": "tét", "demo": "đê mô", "beta": "bê ta",
    "menu": "mê niu", "icon": "ai con", "sticker": "xờ tích cơ", "emoji": "e mô gi", "avatar": "a va ta", "banner": "ban nơ", "poster": "pốt tơ",
    "template": "tem lét", "render": "ren đơ", "export": "ích pót", "import": "im pót", "format": "pho mát", "preset": "pờ ri xét", "setup": "sét ấp",
    "slide": "xờ lai", "chatbot": "chát bót", "chat": "chát", "bot": "bót", "robot": "rô bốt", "prompt": "pờ rom", "token": "tô ken", "drone": "đờ rôn",
    "sensor": "xen xơ", "pin": "pin", "smartphone": "sờ mát phôn", "phone": "phôn", "tablet": "tép lét", "bluetooth": "bờ lu tút", "wifi": "oai phai",
    "internet banking": "in tơ nét banh kinh", "terabyte": "tê ra bai", "gigabyte": "ghi ga bai", "megabyte": "mê ga bai", "pixel": "pích xeo",
    "version": "vơ sần", "timeline": "tham lai", "background": "bách gờ rao", "frame": "phờ rem", "script": "xờ cờ ríp", "footage": "phút tịt",
    "voice": "voi", "subtitle": "súp tai tồ", "plugin": "pờ lắc in", "tool": "tun", "tools": "tun", "tab": "táp", "copy": "cóp pi", "paste": "pết",
    # nghề nội dung, bán hàng
    "team": "tim", "teams": "tim", "leader": "li đơ", "boss": "bót", "manager": "ma ni giơ", "freelancer": "phờ ri lan xơ", "intern": "in tơn",
    "deadline": "đét lai", "feedback": "phít bách", "meeting": "mít tinh", "brief": "bờ ríp", "plan": "pờ lan", "task": "tát", "report": "ri pót",
    "target": "ta ghét", "insight": "in sai", "trend": "tren", "trending": "tren đinh", "viral": "vai rồ", "caption": "cáp sần", "post": "pốt", "story": "xờ to ri",
    "stories": "xờ to ri", "idol": "ai đồ", "fan": "phan", "fanpage": "phan pết", "group": "gờ rúp", "page": "pết", "ads": "át", "campaign": "cam pên",
    "brand": "bờ ren", "branding": "bờ ren đinh", "slogan": "sờ lô gân", "designer": "đi dai nơ", "design": "đi dai", "editor": "e đi tơ", "edit": "ê đít",
    "influencer": "in phờ lu en xơ", "creator": "cờ ri ây tơ", "review": "ri viu", "reviewer": "ri viu ơ", "unbox": "ăn bóc", "unboxing": "ăn bóc xinh",
    "shop": "sóp", "store": "xờ to", "order": "o đơ", "ship": "síp", "shipper": "síp pơ", "freeship": "phờ ri síp", "combo": "com bô", "voucher": "vao chơ",
    "flash": "phờ lát", "hotline": "hót lai", "booking": "búc kinh", "check": "chéc", "check-in": "chéc in", "checkin": "chéc in", "checkout": "chéc ao",
    "size": "sai", "mix": "mích", "hot": "hót", "top": "tóp", "vip": "víp", "pro": "pờ rô", "max": "mác", "mini": "mi ni", "plus": "pờ lớt", "full": "phun",
    "free": "phờ ri", "premium": "pờ ri mi um", "deal": "điu", "event": "i ven", "show": "sô", "workshop": "uốt sóp", "ticket": "tích két", "tour": "tua",
    "gift": "ghíp", "budget": "bắt giệt", "startup": "xờ ta ắp", "case": "kết", "tip": "típ", "tips": "típ", "list": "lít", "stream": "xờ trim",
    "streamer": "xờ trim mơ", "livestreamer": "lai trim mơ", "gamer": "ghêm mơ", "game": "ghêm", "games": "ghêm", "music": "miu dích", "remix": "ri mích", "beat": "bít",
    "quiz": "quít", "hashtag": "hát tắc", "sale": "seo", "sales": "seo", "gen": "gien", "gene": "gien", "genes": "gien", "genome": "gien nôm", "tag": "tắc", "stress": "xờ trét", "sorry": "so ri", "bye": "bai",
    "cute": "kiu", "cool": "cun", "style": "xì tai", "fashion": "phát sần", "model": "mô đồ", "vintage": "vin tịt", "luxury": "lắc xu ri", "logic": "lô gích",
    # nhà đất, đời sống
    "villa": "vi la", "penthouse": "pen hao", "condotel": "con đô ten", "resort": "ri sót", "mall": "mo", "shophouse": "sóp hao", "duplex": "đu lếch",
    "block": "bờ lóc", "view": "viu", "layout": "lây ao", "lobby": "lóp bi", "sky": "xờ kai", "homestay": "hôm xờ tây", "smarthome": "sờ mát hôm",
    "decor": "đê co", "bar": "ba", "pub": "pắp", "coffee": "cóp phi", "cafe": "cà phê", "café": "cà phê", "buffet": "bíp phê", "pizza": "pít da",
    "hamburger": "hăm bơ gơ", "snack": "xờ nách", "cocktail": "cóc tai", "gym": "gim", "yoga": "do ga", "spa": "xờ pa", "detox": "đi tóc", "serum": "xê rum",
    "skincare": "xờ kin ke", "makeup": "mếch ắp", "cushion": "cút sần", "gel": "gieo", "shampoo": "sam pu", "caffeine": "ca phê in", "caffein": "ca phê in",
    "adenosine": "a đê nô xin", "vitamin": "vi ta min", "protein": "pờ rô tê in", "collagen": "co la gien", "calo": "ca lo", "calories": "ca lo ri",
    "taxi": "tắc xi", "bus": "buýt", "container": "công ten nơ", "logistics": "lô gít tích", "showroom": "sô rum", "container's": "công ten nơ",
    "container-xe": "công ten nơ", "tivi": "ti vi", "tv": "ti vi", "camera": "ca mê ra", "radio": "ra đi ô", "remote": "ri mốt", "pickleball": "pích cồ bon",
    "marathon": "ma ra tông", "golf": "gôn", "tennis": "ten nít", "futsal": "phút san", "trailer": "trây lơ", "series": "xê ri", "clip": "cờ líp", "clips": "cờ líp",
    "blockchain": "bờ lóc chên", "bitcoin": "bít coi", "crypto": "cờ ríp tô", "broker": "bờ rốc cơ", "margin": "ma gin", "trader": "trây đơ",
    "zoom": "dum", "pop": "póp", "rock": "rốc", "rap": "rép", "jazz": "gia", "album": "an bum", "single": "xinh gồ", "live": "lai", "talkshow": "tóc sô",
    "headline": "hét lai", "hook": "húc", "highlight": "hai lai", "motion": "mô sần", "graphic": "gờ ráp phích", "graphics": "gờ ráp phích", "effect": "ép phéc",
    "backup": "bách ắp", "office": "óp phít", "market": "mác két", "family": "pham mi li", "sofa": "xô pha", "drama": "đờ ra ma", "bonus": "bô nớt",
    "partner": "pát nơ", "keyword": "ki uốt", "concept": "con xép", "summer": "xăm mơ", "mindset": "mai xét", "bikini": "bi ki ni", "logo": "lô gô",
    "enable": "in nây bồ", "disable": "đít xây bồ", "create": "cờ ri ết", "manage": "ma nịt", "submit": "sắp mít", "cancel": "can xồ", "delete": "đi lít",
    "save": "xếp", "share": "se", "like": "lai", "follow": "pho lâu", "comment": "com men", "search": "xớt", "home": "hôm", "next": "nếch", "start": "xờ tát", "stop": "xờ tốp",
    "key": "ki", "air": "e", "ultra": "ân trờ", "galaxy": "ga lắc xi", "note": "nốt",
    "sample": "xem pồ", "feature": "phi chờ", "support": "súp pót", "service": "sơ vít", "project": "pờ rô gieo", "profile": "pờ rô phai", "message": "mét xịt",
}

# âm Anh (bảng của misaki) → vần Việt: (vần mở, vần có âm cuối)
_V = {"i": ("i", "i"), "ɪ": ("i", "i"), "ɛ": ("e", "e"), "æ": ("a", "a"), "ɑ": ("a", "o"), "ɔ": ("o", "o"), "ʊ": ("u", "u"), "u": ("u", "u"),
      "ʌ": ("ơ", "ă"), "ə": ("ơ", "ơ"), "ᵊ": ("ơ", "ơ"), "ɜ": ("ơ", "ơ"), "ᵻ": ("i", "i"),
      "A": ("ây", "ê"), "O": ("ô", "ô"), "I": ("ai", None), "W": ("ao", None), "Y": ("oi", None)}
_ON = {"b": "b", "p": "p", "t": "t", "d": "đ", "k": "c", "ɡ": "g", "f": "ph", "v": "v", "s": "x", "z": "d", "ʃ": "s", "ʒ": "gi", "ʧ": "ch", "ʤ": "gi",
       "h": "h", "m": "m", "n": "n", "l": "l", "ɹ": "r", "w": "u", "j": "d", "θ": "th", "ð": "đ", "ɾ": "t", "ŋ": "ng", "T": "t"}
_COD = {"p": "p", "b": "p", "f": "p", "v": "p", "t": "t", "d": "t", "ɾ": "t", "T": "t", "s": "t", "z": "t", "ʃ": "t", "ʒ": "t", "ʧ": "t", "ʤ": "t", "θ": "t", "ð": "t",
        "k": "c", "ɡ": "c", "m": "m", "n": "n", "ŋ": "ng"}
_SAC = str.maketrans({"a": "á", "ă": "ắ", "e": "é", "ê": "ế", "i": "í", "o": "ó", "ô": "ố", "ơ": "ớ", "u": "ú"})
_CLUS = {"pl", "pɹ", "bl", "bɹ", "kl", "kɹ", "ɡl", "ɡɹ", "fl", "fɹ", "dɹ", "sl", "sp", "st", "sk", "sm", "sn", "sw", "tw", "kw", "vl", "θɹ", "ʃɹ", "tɹ"}


def _on(c: str, nxt: str) -> str:
    o = _ON.get(c, "")
    if o == "c" and nxt[:1] in "ieê":
        return "k"
    if o in ("g", "ng") and nxt[:1] in "ieê":
        return o + "h"
    if o == "gi" and nxt[:1] == "i":
        return "g"
    return o


def phien(ipa: str) -> str | None:
    """phát âm Anh → chữ Việt đọc gần đúng: dˈɛdlˌIn → đét lai · bˈʌʤət → bắt giớt. None = không phiên được."""
    p = [c for c in ipa if c not in "ˈˌː"]
    vi = [i for i, c in enumerate(p) if c in _V]
    if not vi or any(c not in _V and c not in _ON for c in p):
        return None
    out, ons = [], p[:vi[0]]
    for n, i in enumerate(vi):
        v = p[i]
        giua = p[i + 1:vi[n + 1]] if n + 1 < len(vi) else p[i + 1:]
        if n + 1 < len(vi):                               # phụ âm giữa hai nguyên âm: chia cuối tiếng này / đầu tiếng sau
            if len(giua) == 1 and v in "ʌæɛ" and giua[0] in _COD:      # nguyên âm ngắn: gấp đôi phụ âm — happy → háp pi, summer → xăm mơ
                cod, nx = giua, giua
            elif len(giua) <= 1:
                cod, nx = [], giua
            elif "".join(giua[-2:]) in _CLUS:
                cod, nx = giua[:-2], giua[-2:]
            else:
                cod, nx = giua[:-1], giua[-1:]
        else:
            cod, nx = giua, []
        rho = bool(cod) and cod[0] == "ɹ"
        cod = [c for c in cod if c != "ɹ"]
        mo, dong = _V[v]
        if cod and cod[0] == "l":                         # l cuối: deal → điu, sale → xeo, còn lại bỏ
            van = {"i": "iu", "ɪ": "iu", "ɛ": "eo", "A": "eo", "ə": "ồ", "ᵊ": "ồ", "ɔ": "o", "O": "ô", "u": "u", "ʊ": "u"}.get(v, mo)
        elif cod and dong and _COD.get(cod[0]):
            c0 = _COD[cod[0]]
            if v == "ɑ" and rho:
                dong = "a"
            if c0 == "c" and dong in ("i", "ê"):
                c0 = "ch"
            if c0 == "ng" and dong in ("i", "ê"):
                c0 = "nh"
            van = (dong.translate(_SAC) if c0 in ("p", "t", "c", "ch") else dong) + c0
        else:
            van = "a" if v == "ɑ" else mo
            if v == "ʌ" and not cod:
                van = "ơ"
        dau = ""
        while len(ons) > 1:                               # cụm phụ âm đầu: thêm "ờ" (style → xờ tai); "tr" giữ
            if ons[0] == "t" and ons[1] == "ɹ":
                ons = ["ʈ"] + ons[2:]
                break
            dau += _on(ons[0], "ờ") + "ờ "
            ons = ons[1:]
        o = ons[0] if ons else ""
        out.append(dau + ("tr" if o == "ʈ" else _on(o, van)) + van)
        ons = nx
    return " ".join(out)


def doc(w: str) -> str | None:
    """một từ tiếng Anh THƯỜNG (không phải tên riêng) → đọc kiểu Việt; None = để nguyên (tiếng Việt, từ lạ, từ quá dài)."""
    k = w.lower().replace("’", "'")
    k = k[:-2] if k.endswith("'s") else k
    if k in MUON:
        return MUON[k]
    from . import voice_en as EN
    from .vi_norm import WORDS, is_vi_syllable
    if len(k) < 3 or not re.fullmatch(r"[a-z]+", k) or is_vi_syllable(k):
        return None
    if k.endswith("s") and k[:-1] in MUON:
        return MUON[k[:-1]]
    if k.endswith("s") and k[:-1] in WORDS:
        return WORDS[k[:-1]]
    lex = EN._lex()
    if k not in lex:
        return None
    ph = EN._pick(lex[k])
    if not ph or sum(c in _V for c in ph) > 3:            # chữ dài → để giọng Anh đọc
        return None
    return phien(ph)
