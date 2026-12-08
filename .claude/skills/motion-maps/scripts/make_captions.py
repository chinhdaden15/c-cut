"""transcript.json → <out>_t.json: phụ đề theo cụm (không ngắt giữa tên riêng / số) + mốc giây của từ khoá.
Dùng: python make_captions.py <transcript.json> <cues.json> <kit/src/duan_t.json>
cues.json = {"cues": {"ten_moc": "cụm từ" | ["cụm từ", sau_giây]}, "names": ["cụm không được ngắt", …],
             "fix": {"Chữ": "Chữ,"}  (thêm dấu câu cho phụ đề khi giọng đọc không có)}"""
import json, re, sys
T = json.load(open(sys.argv[1])); CFG = json.load(open(sys.argv[2]))
out = [{"t": w["text"], "s": w["start"], "e": w["end"]} for w in T["words"]]
for w in out:
    if w["t"] in CFG.get("fix", {}): w["t"] = CFG["fix"][w["t"]]
caps, cur = [], []
for w in out:
    cur.append(w)
    if w["t"][-1] in ".?!,:" and len(cur) >= 3 and not re.fullmatch(r"[A-ZĐ],", w["t"]):
        caps.append(cur); cur = []
if cur: caps.append(cur)
CONJ = {"và", "nhưng", "hoặc", "mà", "rồi", "đến", "khắp", "kéo", "đưa", "lên", "thành", "sẽ", "về", "vào", "cho", "của", "với", "đang", "nằm", "được", "trải"}
NAMES = set(CFG.get("names", [])) | {"khởi công", "hoàn thành", "sống được", "phân khu", "tỷ đồng", "đô la", "trung chuyển", "ki-lô-mét", "héc-ta", "bến lức", "long thành", "biên hòa", "vũng tàu", "cái mép", "thị vải", "bà rịa", "cần giờ", "vành đai", "đức hòa", "cần giuộc", "nhơn trạch", "phú mỹ", "bình dương", "tây ninh", "bến thành", "bình khánh", "green paradise", "long an", "đồng nai", "palm city", "palm river", "palm residence", "palm heights", "an phú", "bà dạt", "thủ thiêm", "rạch chiếc", "dầu giây", "global city", "dark horse", "lj group", "hướng việt", "quý 4", "mét vuông", "hợp đồng", "mua bán", "thông xe", "hầm chui"}
def bad(c, i):
    a, b = c[i - 1]["t"].lower().strip(",."), c[i]["t"].lower().strip(",.")
    return f"{a} {b}" in NAMES or a == "–" or b == "–" or (b.isdigit() and a in {"đai", "năm", "tháng", "số", "quý"})
def split(c):
    if len(c) <= 12: return [c]
    m = len(c) // 2
    best = min(range(4, len(c) - 3), key=lambda i: abs(i - m) - (8 if c[i]["t"] in CONJ else 0) + (0 if c[i]["t"] in CONJ else 3) + (100 if bad(c, i) else 0))
    return split(c[:best]) + split(c[best:])
caps = [x for c in caps for x in split(c)]
m2 = []
for c in caps:
    if m2 and len(c) <= 3 and c[-1]["t"][-1] in ".?!" and len(m2[-1]) + len(c) <= 14: m2[-1] = m2[-1] + c
    elif m2 and len(m2[-1]) <= 2 and len(m2[-1]) + len(c) <= 14: m2[-1] = m2[-1] + c
    else: m2.append(c)
CAPS = [{"s": round(c[0]["s"], 2), "e": round(c[-1]["e"], 2), "text": " ".join(x["t"] for x in c)} for c in m2]
low = [re.sub(r"[.,?!:]", "", x["t"].lower()) for x in out]
def cue(phrase, after=0.0):
    p = phrase.lower().split()
    for i in range(len(low)):
        if out[i]["s"] >= after and low[i:i + len(p)] == p: return round(out[i]["s"], 2)
    raise SystemExit("cue? " + phrase)
CUE = {k: cue(*(v if isinstance(v, list) else [v])) for k, v in CFG["cues"].items()}
dur = round(T["duration_s"], 2)
json.dump({"dur": dur, "caps": CAPS, "cue": CUE}, open(sys.argv[3], "w"), ensure_ascii=False, indent=0)
for c in CAPS: print(c["s"], c["text"])
print(CUE, dur)
