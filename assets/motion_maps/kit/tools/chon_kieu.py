"""Chọn bộ màu + 8 kiểu chuyển động KHÔNG trùng các video gần đây rồi ghi vào video.json.
  python tools/chon_kieu.py video.json --mau-du-an "#0a7d55"   # màu thương hiệu dự án (bỏ trống = máy chọn)"""
import argparse, json, colorsys, hashlib
from chung_3d import *
a=argparse.ArgumentParser(); a.add_argument('video'); a.add_argument('--mau-du-an'); a.add_argument('--in-thoi',action='store_true'); a=a.parse_args()
v=json.load(open(a.video,encoding='utf-8')); site,plan=du_lieu(v['du_an']); L=khac(a.video); sd=int(hashlib.md5((v['du_an']+str(len(L))+json.dumps(v['canh'],ensure_ascii=False)).encode()).hexdigest(),16)
rgb=lambda c:[int(c[i:i+2],16)/255 for i in(1,3,5)]
def hue(c): h,l,s=colorsys.rgb_to_hls(*rgb(c)); return h*360,s
ganm=[x['mau'] for x in L[-8:]]
def diem_mau(m):
    s=0
    if a.mau_du_an: h,sa=hue(a.mau_du_an); d=abs((hue(m['main'])[0]-h+180)%360-180); s+=d*1.0 if sa>.15 else (0 if m['chinh']=='Thép xanh' else 60)
    for i,g in enumerate(reversed(ganm)):
        if g==m['id']: s+=200
        elif g[:2]==m['id'][:2]: s+=(45 if not a.mau_du_an else 8)/(1+i*.3)
        if g[2]==m['id'][2]: s+=26/(1+i*.6)
    return s+(int(hashlib.md5(f"{sd}{m['id']}".encode()).hexdigest(),16)%100)*(.12 if a.mau_du_an else .4)
v['mau']=min(MAU,key=diem_mau)['id']
can={'tia_sang':bool(site['zone']),'dong_song':bool(site.get('flow')),'duong_vang':bool(site.get('lead'))}
import random; rd=random.Random(sd); G={g:[o for o in O if can.get(o,True)] for g,O in KIEU.items()}; gan=L[-5:]
dung={g:{o:sum((3 if i==0 else 1.4 if i==1 else .7) for i,x in enumerate(reversed(L[-7:])) if x['kieu'].get(g)==o) for o in O} for g,O in G.items()}
def diem(k): t=[sum(x['kieu'].get(g)==o for g,o in k.items()) for x in gan]; return (max(t,default=0)*2.5,)[0]+sum(q*q for q in t)*.35+sum(dung[g][o] for g,o in k.items())*.5     # ít trùng với TỪNG video gần đây, và mọi kiểu được dùng đều
k=min(({g:rd.choice(O) for g,O in G.items()} for _ in range(4000)),key=diem)
v['kieu']=k; m=next(x for x in MAU if x['id']==v['mau'])
if not a.in_thoi: json.dump(v,open(a.video,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('màu',m['id'],m['ten'],'· kiểu',k)
