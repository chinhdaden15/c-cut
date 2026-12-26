"""Nhà quanh dự án (Overture Maps: gộp OSM + Microsoft + Google Open Buildings) — đọc thẳng 1 góc nhỏ của tệp PMTiles qua HTTP, không cần thư viện.
buildings(lat0, lon0, lat1, lon1) → [{"g": [[lat,lon]…], "h": cao m | None, "f": số tầng | None}]"""
import gzip, math, re, struct, urllib.request
BUCKET = "https://overturemaps-extras-us-west-2.s3.amazonaws.com/"
def get(u, a=None, n=None):
    h = {"User-Agent": "map-kit/1.0"}
    if n: h["Range"] = f"bytes={a}-{a+n-1}"
    return urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=60).read()
def source():
    rel = sorted(re.findall(r"<Prefix>(tiles/[\d.-]+/)</Prefix>", get(BUCKET + "?list-type=2&prefix=tiles/&delimiter=/").decode()))[-1]
    key = [k for k in re.findall(r"<Key>([^<]+)</Key>", get(BUCKET + "?list-type=2&prefix=" + rel).decode()) if "building" in k][0]
    return BUCKET + key
def varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 127) << s; s += 7
        if c < 128: return r, i
def directory(b):
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    n, i = varint(b, 0); ids, run, ln, off = [], [], [], []; last = 0
    for _ in range(n): v, i = varint(b, i); last += v; ids.append(last)
    for _ in range(n): v, i = varint(b, i); run.append(v)
    for _ in range(n): v, i = varint(b, i); ln.append(v)
    for k in range(n): v, i = varint(b, i); off.append(off[k-1] + ln[k-1] if v == 0 and k else v - 1)
    return list(zip(ids, run, ln, off))
def zid(z, x, y):
    acc = sum(4**k for k in range(z)); d = 0; s = 2**(z-1)
    while s > 0:
        rx = 1 if x & s else 0; ry = 1 if y & s else 0; d += s*s*((3*rx) ^ ry)
        if ry == 0:
            if rx: x, y = s-1-x, s-1-y
            x, y = y, x
        s //= 2
    return acc + d
class PM:
    def __init__(self, u):
        self.u = u; h = get(u, 0, 127); assert h[:7] == b"PMTiles"
        q = struct.unpack("<8Q", h[8:72]); self.root, self.leaf, self.data = q[0:2], q[4], q[6]; self.maxz = h[101]
        self.top = directory(get(u, *self.root)); self.cache = {}
    def tile(self, z, x, y):
        t = zid(z, x, y); d = self.top
        for _ in range(4):
            e = None
            for r in d:
                if r[0] <= t: e = r
                else: break
            if e is None: return None
            if e[1]: 
                if t >= e[0] + e[1]: return None
                b = get(self.u, self.data + e[3], e[2]); return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
            if e[3] not in self.cache: self.cache[e[3]] = directory(get(self.u, self.leaf + e[3], e[2]))
            d = self.cache[e[3]]
def fields(b):
    i = 0
    while i < len(b):
        k, i = varint(b, i); w = k & 7
        if w == 0: v, i = varint(b, i)
        elif w == 2: n, i = varint(b, i); v = b[i:i+n]; i += n
        elif w == 5: v = struct.unpack("<f", b[i:i+4])[0]; i += 4
        else: v = struct.unpack("<d", b[i:i+8])[0]; i += 8
        yield k >> 3, v
def packed(b):
    o, i = [], 0
    while i < len(b): v, i = varint(b, i); o.append(v)
    return o
def mvt(b, z, x, y, layer="building"):
    zz = lambda v: (v >> 1) ^ -(v & 1)
    for k, L in fields(b):
        if k != 3: continue
        name, ext, keys, vals, feats = "", 4096, [], [], []
        for f, v in fields(L):
            if f == 1: name = v.decode()
            elif f == 2: feats.append(v)
            elif f == 3: keys.append(v.decode())
            elif f == 4: vals.append(next((q for _, q in fields(v)), None))
            elif f == 5: ext = v
        if name != layer: continue
        for F in feats:
            tags, geo, ty = [], [], 0
            for f, v in fields(F):
                if f == 2: tags = packed(v)
                elif f == 3: ty = v
                elif f == 4: geo = packed(v)
            if ty != 3: continue
            p = {keys[a]: vals[c] for a, c in zip(tags[::2], tags[1::2])}
            i = cx = cy = 0; rings = []
            while i < len(geo):
                c, n = geo[i] & 7, geo[i] >> 3; i += 1
                if c == 7: continue
                if c == 1: rings.append([])
                for _ in range(n):
                    cx += zz(geo[i]); cy += zz(geo[i+1]); i += 2
                    gx, gy = (x + cx/ext)/2**z, (y + cy/ext)/2**z
                    rings[-1].append([math.degrees(math.atan(math.sinh(math.pi*(1-2*gy)))), gx*360-180])
            if rings: yield p, rings[0], (cx, cy)
def buildings(la0, lo0, la1, lo1):
    pm = PM(source()); z = pm.maxz; out = {}
    X = lambda lo: int((lo+180)/360*2**z); Y = lambda la: int((1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*2**z)
    for x in range(X(lo0), X(lo1)+1):
        for y in range(Y(la1), Y(la0)+1):
            b = pm.tile(z, x, y)
            for p, g, _ in (mvt(b, z, x, y) if b else []):
                k = p.get("id") or p.get("@id") or len(out)
                if k in out and len(out[k]["g"]) >= len(g): continue
                out[k] = {"g": g, "h": p.get("height"), "f": p.get("num_floors")}
    return list(out.values())
if __name__ == "__main__":
    import json, sys
    r = buildings(*map(float, sys.argv[1:5])); json.dump(r, open(sys.argv[5], "w",encoding='utf-8')); print(len(r), "nhà · có chiều cao", sum(1 for b in r if b["h"]))
