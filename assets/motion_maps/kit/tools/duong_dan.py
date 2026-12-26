"""Tìm đường lớn dẫn về dự án (Dijkstra trên đường OSM, ưu tiên đường to) → ghi `lead` vào site.json. Dùng: python tools/duong_dan.py src/pr/site.json [bán_kính_m]"""
import json, sys, heapq, math
p=sys.argv[1]; R=float(sys.argv[2]) if len(sys.argv)>2 else 1500
d=json.load(open(p,encoding='utf-8')); c=d['center']; W={'motorway':3,'trunk':1,'primary':1,'secondary':1,'tertiary':1.4,'motorway_link':2.5,'residential':2.6,'living_street':3,'service':4}
G={}; big={}
key=lambda q:(round(q[0]/3),round(q[1]/3)); pos={}
for r in d['roads']:
    w=W.get(r['c'])
    if not w: continue
    for a,b in zip(r['p'],r['p'][1:]):
        ka,kb=key(a),key(b); pos[ka]=a; pos[kb]=b; l=math.dist(a,b)*w
        G.setdefault(ka,[]).append((kb,l)); G.setdefault(kb,[]).append((ka,l))
        if w<=1.4: big[ka]=big[kb]=1
lot=d['lots'][0]['pts']; near=lambda k:min(math.dist(pos[k],q) for q in lot)
best=None
seen=set()
for s in sorted(G,key=near):                      # nút sát lô nhất mà nối được ra đường lớn (bỏ đường cụt nội khu không nối)
    if s in seen: continue
    if near(s)>260: break
    D={s:0}; P={}; Q=[(0,s)]
    while Q:
        x,k=heapq.heappop(Q)
        if x>D[k]: continue
        for n,l in G[k]:
            if x+l<D.get(n,1e18): D[n]=x+l; P[n]=k; heapq.heappush(Q,(x+l,n))
    seen|=set(D)
    for k in D:                                   # xuất phát: nút đường lớn xa trong bán kính, đường đi càng thẳng càng tốt
        if k not in big: continue
        e=math.dist(pos[k],c)
        if not R*.5<e<R: continue
        sc=e-0.45*D[k]
        if best is None or sc>best[0]: best=(sc,k)
    if best: break
if not best: print('không có đường lớn nối tới lô — bỏ kiểu "duong_vang"'); sys.exit(0)
k=best[1]; L=[pos[k]]
while k!=s: k=P[k]; L.append(pos[k])
# tới sát ranh lô là dừng, không vòng quanh lô
for i,q in enumerate(L):
    if min(math.dist(q,z) for z in lot)<45: L=L[:i+1]; break
# bỏ điểm sát nhau, bo mềm
o=[L[0]]
for q in L[1:]:
    if math.dist(q,o[-1])>6: o.append(q)
for _ in range(2):
    n=[o[0]]
    for a,b in zip(o,o[1:]): n+= [[a[0]*.75+b[0]*.25,a[1]*.75+b[1]*.25],[a[0]*.25+b[0]*.75,a[1]*.25+b[1]*.75]]
    o=n+[o[-1]]
d['lead']=[[round(q[0],1),round(q[1],1)] for q in o]; json.dump(d,open(p,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print('đường dẫn',len(o),'điểm, dài',round(sum(math.dist(a,b) for a,b in zip(o,o[1:]))),'m, cách ranh lô',round(near(s)),'m')
