"""100 bộ màu cho Motion Maps 3D → src/site3d/mau.json. Gốc: tông clip Palm Heights (ban ngày sáng, nước xanh ngọc, cây tươi).
Khoá cứng: cảnh luôn sáng, nước chỉ từ lục ngọc tới lam, lá chỉ lệch nhẹ, tường không đụng tới (theo phối cảnh thật). Đổi: màu chính, màu nhấn, trời, nước, sắc bản đồ."""
import json, math, sys
def lin(L,C,h):
    a,b=C*math.cos(math.radians(h)),C*math.sin(math.radians(h)); l,m,s=(L+.3963377774*a+.2158037573*b)**3,(L-.1055613458*a-.0638541728*b)**3,(L-.0894841775*a-1.291485548*b)**3
    return [4.0767416621*l-3.3077115913*m+.2309699292*s,-1.2684380046*l+2.6097574011*m-.3413193965*s,-.0041960863*l-.7034186147*m+1.707614701*s]
def hx(L,C,h):                                       # giảm sắc độ tới khi nằm trong sRGB
    while C>0 and any(v<-1e-4 or v>1.0001 for v in lin(L,C,h)): C-=.004
    v=[min(1,max(0,x)) for x in lin(L,max(C,0),h)]; return '#'+''.join('%02x'%round(255*(12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055)) for x in v)
def rl(c): v=[int(c[i:i+2],16)/255 for i in (1,3,5)]; v=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v]; return .2126*v[0]+.7152*v[1]+.0722*v[2]
def cr(a,b): x,y=sorted((rl(a),rl(b)),reverse=True); return (x+.05)/(y+.05)
def lab(c):
    v=[int(c[i:i+2],16)/255 for i in (1,3,5)]; r,g,b=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v]
    l,m,s=(.4122214708*r+.5363325363*g+.0514459929*b)**(1/3),(.2119034982*r+.6806995451*g+.1073969566*b)**(1/3),(.0883024619*r+.2817188376*g+.6299787005*b)**(1/3)
    return (.2104542553*l+.793617785*m-.0040720468*s,1.9779984951*l-2.428592205*m+.4505937099*s,.0259040371*l+.7827717662*m-.808675766*s)
dE=lambda a,b: math.dist(lab(a),lab(b))
# 20 màu chính: tên, hue, sắc độ
CH=[('Lam Palm',258,.19),('Chàm',272,.17),('Xanh trời',242,.15),('Lam biển',228,.13),('Lam ngọc',208,.12),('Ngọc',188,.12),('Lục ngọc',170,.13),('Lục bảo',157,.15),('Xanh lá',145,.17),('Cốm',128,.16),
    ('Kim',88,.15),('Hổ phách',72,.16),('Cam đất',52,.16),('San hô',36,.17),('Đỏ son',26,.19),('Đỏ rượu',14,.15),('Hồng sen',0,.18),('Hồng tím',338,.17),('Tím',305,.17),('Thép xanh',250,.05)]
# 5 bầu trời: tên, màu nhấn (hue, sắc độ), nhấn dự phòng khi trùng màu chính, trời ngày/chiều/đêm, nước, sắc bản đồ, lá
SKY=[
 ('Nắng trong',(88,.15),(200,.09),dict(d=[(.57,.13,252),(.91,.035,240),(.96,.035,88)],e=[(.42,.11,290),(.76,.16,52),(.75,.16,56)],n=[(.13,.04,272),(.29,.08,272),(.33,.09,270)]),(196,1.),(.80,1.,1.12),(1.,1.,1.)),
 ('Biển sớm',(66,.11),(210,.09),dict(d=[(.62,.125,236),(.94,.03,215),(.97,.03,95)],e=[(.47,.10,262),(.82,.12,64),(.82,.13,70)],n=[(.14,.045,250),(.31,.075,245),(.36,.08,245)]),(210,1.18),(.76,1.02,1.16),(.96,1.05,.96)),
 ('Chiều mật',(76,.16),(188,.09),dict(d=[(.56,.115,246),(.93,.032,82),(.96,.05,80)],e=[(.44,.10,310),(.78,.165,66),(.79,.17,72)],n=[(.14,.04,285),(.29,.075,285),(.34,.08,280)]),(184,.98),(.86,1.,1.04),(1.10,1.02,.84)),
 ('Sau mưa',(170,.10),(92,.14),dict(d=[(.60,.10,244),(.93,.022,205),(.97,.018,110)],e=[(.43,.09,268),(.80,.125,60),(.79,.14,62)],n=[(.13,.04,225),(.28,.065,220),(.34,.07,220)]),(172,.92),(.78,1.04,1.04),(.90,1.10,.90)),
 ('Hoàng hồng',(30,.13),(95,.13),dict(d=[(.58,.115,262),(.92,.035,330),(.96,.04,60)],e=[(.45,.13,312),(.76,.15,25),(.76,.16,36)],n=[(.14,.05,298),(.30,.09,300),(.35,.10,300)]),(214,1.05),(.84,.98,1.14),(1.,1.02,.94)),
]
hd=lambda a,b: abs((a-b+180)%360-180)
def grad(L,C,h,far):                                 # chữ gradient dọc: gần trắng → đậm
    q=[hx(.985,min(C,.02),h),hx(.90,C*.55,h),hx(L,C,h),hx(L-.11,C*1.06,h+far)]; return f'linear-gradient(180deg, {q[0]} 6%, {q[1]} 38%, {q[2]} 72%, {q[3]} 100%)',q
rgba=lambda c,a:'rgba(%d,%d,%d,%s)'%(*[int(c[i:i+2],16) for i in (1,3,5)],a)
out=[]; err=[]
for i,(cn,ch,cc) in enumerate(CH):
    for j,(sn,ac,ac2,sk,(wh,wk),mp,lf) in enumerate(SKY):
        ah,acc=ac if hd(ac[0],ch)>=42 or cc<.08 else ac2
        warm=60<ch<115; j2=j-2                          # lệch nhẹ theo trời, giữ khoảng cách giữa hai màu chính kề nhau
        h=(ch+j2*2)%360; Lm=(.60 if not warm else .72)+(.035 if i%2 else -.035)
        main=hx(Lm,cc,h); hi=hx(.89,min(acc,.115),ah); d0=hx(.30 if not warm else .36,min(cc*.72,.11),h-(6 if warm else 0)); d1=hx(.55,cc,h)
        g1,q1=grad(.72,cc*.95,h,4); g2,q2=grad(.82 if 60<ah<115 else .78,acc*1.05,ah,-14 if ah<115 else 6)
        b0=hx(.36,.075,ah); b1=hx(.66,min(acc,.14),ah-4)
        while cr('#ffffff',d1)<3.4: d1=hx(max(.3,lab(d1)[0]-.012),cc,h)
        while cr('#ffffff',b1)<3.0: b1=hx(max(.3,lab(b1)[0]-.012),min(acc,.14),ah-4)
        w=lambda L,C,dh=0:[round(max(.002,x)*wk,4) for x in lin(L,C,wh+dh)]
        k=dict(id=f'{i+1:02d}{"abcde"[j]}',ten=f'{cn} · {sn}',chinh=cn,troi=sn,main=main,hi=hi,box=[d0,d1],box2=[b0,b1],g1=g1,gl1=rgba(q1[2],.55),g2=g2,gl2=rgba(q2[2],.5),
            scrim=[int(hx(.17,.035,h)[x:x+2],16) for x in (1,3,5)],panel=[rgba(hx(.25,min(cc*.5,.07),h),.92),rgba(hx(.36,min(cc*.6,.09),h),.80)],
            look=dict(sky={m:[hx(*c) for c in v] for m,v in sk.items()},sun=[hx(.96,.035,75+j*3),hx(.82,.13,[62,68,72,64,48][j]),hx(.70,.10,[268,250,280,235,290][j])],hemi=[hx(.91,.045,[255,235,250,230,275][j]),hx(.80,.06,[35,55,60,50,15][j]),hx(.38,.10,[270,250,282,230,298][j])],
                waterMap=[w(.46,.08),w(.53,.09,-4)],waterDeep=[w(.50,.08,8),w(.56,.085,4)],map=list(mp),leaf=list(lf)))
        # tự chấm
        E=[]
        if cr('#ffffff',d0)<7: E.append('nền thẻ chưa đủ tối')
        sc='#%02x%02x%02x'%tuple(k['scrim']); 
        for n,q in (('chữ chính',q1),('chữ nhấn',q2)):
            if cr(q[2],sc)<4.5: E.append(f'{n} chìm nền {cr(q[2],sc):.1f}')
        if cr(hi,sc)<9: E.append('viền nhấn yếu')
        if dE(q1[2],q2[2])<.09: E.append(f'chính ~ nhấn {dE(q1[2],q2[2]):.3f}')
        if E: err.append((k['id'],k['ten'],E))
        out.append(k)
sig=lambda k:(k['main'],k['hi'],k['look']['sky']['d'][0],k['look']['sky']['e'][1])
m=min(((sum(dE(a,b) for a,b in zip(sig(x),sig(y))),x['id'],y['id']) for n,x in enumerate(out) for y in out[:n]))
json.dump(out,open('src/site3d/mau.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
if m[0]<.03: err.append(('giống nhau',m))
print(len(out),'bộ màu · hai bộ giống nhau nhất',m,'· lỗi',len(err)); [print(e) for e in err[:20]]
sys.exit(1 if err else 0)
