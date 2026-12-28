"""Tiếng hiệu ứng tự khớp theo video.json (không nhạc). Mỗi kiểu chuyển động một tiếng riêng, mỗi bộ màu một giọng nốt riêng.  python tools/am_3d.py video.json ra.wav"""
import sys, json, numpy as np
from sfxlib import *
from chung_3d import moc
v=json.load(open(sys.argv[1],encoding='utf-8')); M=moc(v); C,E,K=v['canh'],M['E'],v['kieu']; n=int(v['mau'][:2])*5+'abcde'.index(v['mau'][2]); m=Mix(v['dai'],n); a=m.add; t=np.arange(m.N)/SR; rng=np.random.default_rng(n)
# 2026-12-28 (người dùng: "toàn tiếng chuyển cảnh, nghe điếc tai"): KHÔNG gió lướt / tiếng dâng / chuỗi tíc tắc; chỉ còn nốt gỗ, chuông nhỏ và nhịp trầm ở điểm nhấn, cách nhau thưa
im=lambda d,*_:np.zeros(max(1,int(d*SR))); m.whoosh=lambda d=1.2,*_,**k:im(d); m.riser=lambda d,*_:im(d); m.flap=lambda:im(.2); tick=lambda f=1400:im(.06); shimmer=lambda d=1.4,base=1200:im(d); drop=lambda f=900:im(.16)
KEU=[]
def a(x,t0,g=1.,pan=0.):
    if not np.abs(x).any(): return
    if any(.12<abs(t0-k)<2.2 for k in KEU): return          # một điểm nhấn = một cụm nốt; điểm sau cách ≥ 2,2 s
    KEU.append(t0); m.add(x,t0,g*.75,pan)
g0=[261.63,277.18,293.66,311.13,329.63,349.23,369.99][n%7]; B=[(0,4,7,12),(0,5,7,12),(0,3,7,10),(0,2,7,9)][n%4]; N=lambda i:g0*2**((B[i%4]+12*(i//4))/12); V=[mallet,glass,lambda f,d=1.5:mallet(f,d)*.7+glass(f*2,d)*.35][n%3]
tod=next((c['tu'] for c in C if c['loai']=='ngay_dem'),None); D=v['dai']
w=m.band(m.N,110,480)*(.6+.4*np.sin(t*.6)*np.sin(t*.21+1)); m.bed(w,[(0,.8),(max(.1,M['l0']),.8),(max(.2,M['tk']+1.5),1.1),(D,.5)],.016,7000)      # gió trên cao
if tod is not None: c=np.sin(2*np.pi*3350*t)*(np.maximum(0,np.sin(2*np.pi*15*t))**2)*(np.maximum(0,np.sin(2*np.pi*.8*t))**.6); m.bed(c,[(0,0),(tod+1.6,0),(tod+3.4,1),(D,.5)],.004,9000)
P=lambda i:(-.4,.35,-.15,.5,0)[i%5]
def mo():
    v0,l0=M['v0'],M['l0']; k=K['mo']; a(m.whoosh(2.2,130,560,.4),v0,.32,-.2); a(V(N(0)),v0+.6,.28); a(V(N(2)),v0+.8,.18,.2)
    if k=='tia_sang': a(m.riser(2.2,180,760),l0-2.3,.28); a(shimmer(1.4,N(8)),l0-1.6,.2)
    elif k=='dong_song':
        q=m.band(m.N,350,1500)*.7; m.bed(q,[(0,0),(v0+.3,1),(l0,1),(l0+2,0),(D,0)],.04); [a(drop(520+rng.random()*900),v0+.2+rng.random()*(l0-v0),.06,rng.random()*1.4-.7) for _ in range(18)]
    elif k=='vong_loang': a(V(N(4),2),v0+1.3,.2); a(m.whoosh(1.4,200,900,.2),v0+1.3,.2)
    elif k=='rem_sang': a(m.riser(1.0,260,1040),l0-.5,.2); a(shimmer(1.8,N(7)),l0,.26)
    elif k=='duong_vang': [a(tick(560+i*18),v0+.5+i*(l0-v0-.4)/26,.05,i/13-1) for i in range(26)]
    else: a(m.whoosh(2.6,90,420,.5),l0-2.4,.4)
    a(boom(49,1.8),l0-.02,.55); a(V(N(3),2),l0+.05,.26); [a(tick(700+i*40),l0+.1+i*.085,.045,i/6-1) for i in range(12)]; a(m.whoosh(1.7,120,640,.5),M['tk']-.1,.40)
def thap(c,e):
    k=K['thap']; s=c['tu']+.35; T=min(4.4,max(2.2,e-c['tu']-1.3)); W=T*.68; q=lambda i:s+W*(i*.16+.30)      # q(i): lúc khối thứ i khớp vào (tháp đầu)
    a(m.whoosh(T,120,520,.75),s,.18)
    if k=='troi_len': m.bed(m.band(m.N,45,170),[(0,0),(s,0),(s+.4,1),(s+T*.8,.8),(s+T,0),(D,0)],.13)
    elif k=='vach_sang': a(m.riser(T,220,900),s,.18); a(shimmer(1.4,N(8)),s+T-.7,.2)
    elif k=='lap_khoi': [(a(boom(56+5*i,.7),q(i),.15,P(i)*.5),a(tick(340+30*i),q(i)-.02,.07,P(i))) for i in range(5)]
    elif k=='khoi_long': [(a(m.whoosh(.75,180+50*i,620+90*i,.6),s+W*i*.185,.20,P(i)*.5),a(V(N(i),1.2),s+W*(i*.185+.22),.13,P(i)*.6)) for i in range(5)]
    elif k=='ghep_hai_ben': [(a(m.whoosh(.62,260,980,.5),q(i)-.42,.22,(-1)**i*.7),a(boom(60+4*i,.55),q(i),.15,(-1)**i*.3)) for i in range(5)]
    elif k=='gom_khoi': a(m.whoosh(1.5,140,700,.35),s+W*.1,.26); [a(boom(64-4*i,.6),s+W*(.12+i*.1+.38),.12+.015*i,P(i)*.4) for i in range(1,5)]
    elif k=='khoi_trang': m.bed(m.band(m.N,50,190),[(0,0),(s,0),(s+.3,1),(s+T*.45,.7),(s+T*.6,0),(D,0)],.12); a(m.riser(T*.55,260,980),s+T*.42,.14); a(shimmer(1.5,N(8)),s+T*.5,.16)
    else: a(m.whoosh(T*.9,160,760,.5),s,.20); a(shimmer(1.8,N(7)),s+T*.35,.18); a(V(N(2),2),s+T*.5,.16)
    a(boom(54,1.1),s+T-.1,.42); a(V(N(4),2),s+T-.08,.30)
def tang(c,i):
    k=K['tang']; g=M['go'](i); s=c['tu']+g*.5; a(m.whoosh(1.4,140,720,.5),c['tu']-.1,.34)
    if k=='boc_tung_khoi': [a(m.whoosh(.6,220+60*j,820+80*j,.4),s+j*.2,.22,P(j)) for j in range(4)]
    elif k=='mo_nap': a(m.riser(1.1,120,330),s,.2); a(m.whoosh(1.4,80,360,.6),s+.1,.46)
    elif k=='truot_ngang': a(m.whoosh(1.3,160,900,.4),s,.44,.4)
    else: a(m.whoosh(1.6,80,340,.5),s,.5)
    a(boom(43,1.1),s+.1,.3)
for i,(c,e) in enumerate(zip(C,E)):
    L=c['loai']; tu=c['tu']
    if L=='thap': thap(c,e)
    elif L=='mat_bang': tang(c,i)
    elif L not in('vi_tri','lo_dat'): a(m.whoosh(1.5,150,780,.5),max(0,tu-.3),.36); L=='can_ho' and (a(m.riser(1.1,260,780),tu+.4,.12),a(V(N(5),1.8),tu+1.6,.28))
    if L=='ngay_dem': a(boom(45,2),tu+1.4,.34); [a(tick(760+((j*37)%13)*85),tu+1.6+(e-tu-2)*(j/30)**.8,.04,((j*5)%9-4)/5) for j in range(30)]; a(shimmer(2,N(8)),max(tu,e-1.6),.2)
    X=c.get('the') or [{}]*len(c.get('can') or []) if L in('mat_bang','tien_ich','thap','ngay_dem') else []
    if X:
        T=e-tu; st=min(M['go'](i)+.7 if L=='mat_bang' else 1.4,T*.48); gp=min(.75,(T-st-1.4)/len(X))
        for j in range(len(X)):
            q=tu+st+j*gp+.3; {'gap_xuong':lambda:a(m.flap(),q,.2,P(j)),'ve_vien':lambda:[a(tick(1100+r*60),q-.05+r*.05,.04,P(j)) for r in range(9)],'bat_nay':lambda:a(drop(520+60*j),q,.18,P(j)),'dai_mau':lambda:a(m.whoosh(.42,420,1700,.4),q-.1,.2,P(j)),'mo_ngang':lambda:a(m.whoosh(.5,420,1300),q-.12,.12,P(j))}[K['the']](); a(V(N(2+j),1.3),q+.06,.27,P(j))
    for j,q in enumerate(c.get('so') or []):
        T=e-tu; z=tu+.9+j*min(1,(T-1)/(len(c['so'])+1)); a({'luoi_lat':lambda:m.flap(),'thanh_do':lambda:m.whoosh(.8,300,1200,.7)}.get(K['so'],lambda:m.whoosh(.5,380,1300))(),z,.26,P(j)); a(V(N(1+j),1.8),z+.1,.32,P(j)); [a(tick(820+r*22),z+.1+r*.05,.04,P(j)) for r in range(11)]
if M['iV']>=0 or M['iL']>=0: mo()
if C[-1]['loai']=='tong_quan': [a(glass(N(r),3),min(D-1.6,C[-1]['tu']+1.4+len(C[-1].get('so') or [])*1.0),g) for r,g in((0,.2),(2,.16),(5,.13))]
m.save(sys.argv[2],peak=.42)
