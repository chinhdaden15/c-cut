"""Giọng đọc liền mạch cho video dự án BĐS — dùng bộ giọng của app C-Cut (chỉ gọi hàm, không sửa app).
- Tạo theo CẢ ĐOẠN (không cắt từng câu) để hơi đọc liền.
- Cụm tiếng Anh viết trong [ ] → đọc bằng giọng tiếng Anh bản xứ của app, đổi về chất giọng đang dùng, nối liền vào câu.
- Mốc từng chữ: chép lời (Whisper) rồi khớp với kịch bản.
Chạy: .venv/bin/python make_voice.py <thư_mục>/loi.txt <voice_id> <speed> ["Tên riêng 1,Tên riêng 2,…"]
Ra: <thư_mục>/voice.wav + transcript.json (cùng thư mục với loi.txt).
"""
import json, re, subprocess, sys, unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
import soundfile as sf

APP = Path(__file__).resolve().parents[4]          # thư mục app C-Cut (…/.claude/skills/motion-maps/scripts)
sys.path.insert(0, str(APP))
from thagent import voice as V            # noqa: E402
from thagent import voice_en as EN        # noqa: E402
from thagent.vi_norm import tts_text      # noqa: E402

SRC, VID, SPEED = Path(sys.argv[1]), sys.argv[2], float(sys.argv[3])
HERE = SRC.resolve().parent
VOCAB = [x.strip() for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else []
WORK = HERE / "work"
WORK.mkdir(exist_ok=True)
SR = V.SR
GAP_PARA = 0.6


def trim(x, thr=0.01, pre=0.03, post=0.06):
    a = np.abs(x)
    idx = np.nonzero(a > thr)[0]
    if not len(idx):
        return x
    return x[max(0, idx[0] - int(pre * SR)): min(len(x), idx[-1] + int(post * SR))]


def rms(x):
    a = x[np.abs(x) > 0.01]
    return float(np.sqrt((a ** 2).mean())) if len(a) else 1e-3


d = V._voice_data(VID)
ra, rsr = sf.read(str(V._en_ref(VID)), dtype="float32")


def say_vi(text, f):
    V.say(tts_text(text), VID, f, 1.0)
    x, sr = sf.read(str(f), dtype="float32")
    return x


def say_en(text, f):
    if not f.exists():
        w = EN.resample(EN.say_vi_voice(text, d.get("gender", "nữ"), ra, rsr), EN.CSR, SR)
        if d.get("eq"):
            w = V._eq(w, d["eq"])
        sf.write(str(f), w, SR)
    x, _ = sf.read(str(f), dtype="float32")
    return x


import os
if os.environ.get("REUSE") and (WORK / "chunks.json").exists():
    chunks = json.load(open(WORK / "chunks.json"))
else:
    paras = [p.strip() for p in SRC.read_text(encoding="utf-8").split("\n\n") if p.strip()]
    pieces, chunks, t, ref_rms = [], [], 0.0, None
    for pi, para in enumerate(paras):
        para = re.sub(r"\s+", " ", para)
        segs = [s for s in re.split(r"(\[[^\]]+\])", para) if s.strip(" ")]
        for si, seg in enumerate(segs):
            en = seg.startswith("[")
            txt = seg.strip("[] ").strip()
            if not en:
                txt = txt.lstrip(",. ").strip()
                if not txt:
                    continue
            f = WORK / f"p{pi}_{si}_{'en' if en else 'vi'}.wav"
            x = trim(say_en(txt, f) if en else say_vi(txt, f))
            if ref_rms is None and not en:
                ref_rms = rms(x)
            x = (x * (ref_rms / rms(x))).astype(np.float32)          # cân độ to từng cụm cho đều
            x = np.clip(x, -0.97, 0.97)
            # khoảng nghỉ trước cụm này: theo dấu câu kết thúc của cụm trước
            if chunks:
                prev = chunks[-1]["text"].rstrip()
                if chunks[-1]["para"] != pi:
                    g = GAP_PARA
                elif seg.lstrip().startswith(",") or prev.endswith(","):
                    g = 0.14
                elif re.search(r"[.!?:]$", prev):
                    g = 0.3
                else:
                    g = 0.03                                          # giữa câu (Việt ↔ Anh): nối liền
                pieces.append(np.zeros(int(g * SR), np.float32))
                t += g
            fade = int(0.012 * SR)
            x[:fade] *= np.linspace(0, 1, fade)
            x[-fade:] *= np.linspace(1, 0, fade)
            chunks.append({"para": pi, "en": en, "text": txt, "start": t, "end": t + len(x) / SR})
            pieces.append(x)
            t += len(x) / SR
            print(f"{'EN' if en else 'VI'} {t:6.2f}s  {txt[:60]}", flush=True)

    sf.write(str(WORK / "voice_raw.wav"), np.concatenate(pieces), SR)
    json.dump(chunks, open(WORK / "chunks.json", "w"), ensure_ascii=False)
raw = WORK / "voice_raw.wav"
out = HERE / "voice.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", f"atempo={SPEED:.3f}", "-ar", str(SR), str(out)], check=True)
for c in chunks:
    c["start"] /= SPEED
    c["end"] /= SPEED
dur = len(sf.read(str(out))[0]) / SR
print("giọng", round(dur, 2), "s", flush=True)

# ---- mốc từng chữ: chép lời + khớp kịch bản ----
from thagent.transcribe import transcribe   # noqa: E402
wav16 = WORK / "asr16.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-ac", "1", "-ar", "16000", str(wav16)], check=True)
asr, _ = transcribe(str(wav16), vocab=VOCAB, language="vi")


def norm(s):
    return re.sub(r"[^\w]", "", unicodedata.normalize("NFC", s.lower()))


script_words = []        # (chữ, cụm)
for ci, c in enumerate(chunks):
    for w in c["text"].split():
        script_words.append((w, ci))
A = [norm(w) for w, _ in script_words]
B = [norm(w.text) for w in asr]
tm = [None] * len(A)
for blk in SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks():
    for k in range(blk.size):
        w = asr[blk.b + k]
        tm[blk.a + k] = (w.source_start, w.source_end)
# chữ chưa khớp: chia đều trong cụm, giữa hai mốc đã biết
for ci, c in enumerate(chunks):
    ids = [i for i, (_, cc) in enumerate(script_words) if cc == ci]
    known = [i for i in ids if tm[i] and c["start"] - 0.4 <= tm[i][0] <= c["end"] + 0.4]
    for i in ids:
        if i in known:
            continue
        tm[i] = None
    k = 0
    while k < len(ids):
        if tm[ids[k]]:
            k += 1
            continue
        j = k
        while j < len(ids) and not tm[ids[j]]:
            j += 1
        a = tm[ids[k - 1]][1] if k > 0 else c["start"]
        b = tm[ids[j]][0] if j < len(ids) else c["end"]
        n = j - k
        for m in range(n):
            tm[ids[k + m]] = (a + (b - a) * m / n, a + (b - a) * (m + 1) / n)
        k = j
matched = sum(1 for blk in SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks() for _ in range(blk.size))
words = [{"text": w, "start": round(tm[i][0], 3), "end": round(tm[i][1], 3)} for i, (w, _) in enumerate(script_words)]

# câu: tách theo dấu kết câu trên chuỗi chữ kịch bản
sents, cur = [], []
for i, (w, _) in enumerate(script_words):
    cur.append(i)
    if re.search(r"[.!?]$", w):
        sents.append(cur)
        cur = []
if cur:
    sents.append(cur)
sl = [{"text": " ".join(script_words[i][0] for i in s), "start": words[s[0]]["start"], "end": words[s[-1]]["end"]} for s in sents]
json.dump({"duration_s": round(dur, 3), "words": words, "sentences": sl, "chunks": chunks}, open(HERE / "transcript.json", "w"), ensure_ascii=False, indent=1)
print("khớp", matched, "/", len(A), "chữ ·", len(sl), "câu", flush=True)
for i, s in enumerate(sl):
    print(i, s["start"], s["text"][:50])
