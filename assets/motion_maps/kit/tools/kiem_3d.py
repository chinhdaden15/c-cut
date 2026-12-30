"""Soát video.json trước khi chụp / dựng. LỖI = phải sửa; NHẮC = nên xem lại.  python tools/kiem_3d.py video.json"""
import json, sys, re, math
from PIL import ImageFont
from chung_3d import *
v=json.load(open(sys.argv[1],encoding='utf-8')); loi=[]; nhac=[]; F=lambda f,s:ImageFont.truetype(str(root/'public/fonts'/f),s)
for k in('du_an','mau','kieu','dai','canh'):
    if k not in v: loi.append(f'thiếu "{k}"')
if loi: print('\n'.join('LỖI  '+x for x in loi)); sys.exit(1)
try: site,plan=du_lieu(v['du_an'])
except FileNotFoundError: print(f"LỖI  chưa có public/khu3d/{v['du_an']}/site.json + plan.json — làm dữ liệu trước (skill motion-maps, references/3d/du-lieu.md); chưa có mặt bằng tầng thật thì KHÔNG dựng 3D, dựng 2D (DuAn)"); sys.exit(1)
if not plan.get('units') or not plan.get('walls'): print('LỖI  plan.json không có mặt bằng tầng thật (tường + căn từ plan3d.py) — chỉ dựng 3D khi có mặt bằng thật; không có thì dựng 2D (DuAn)'); sys.exit(1)
if v['mau'] not in {m['id'] for m in MAU}: loi.append(f"màu {v['mau']} không có — chạy tools/chon_kieu.py")
for g,O in KIEU.items():
    if v['kieu'].get(g) not in O: loi.append(f"kieu.{g} = {v['kieu'].get(g)} không có; chọn: {', '.join(O)}")
for a,b,c in(('tia_sang','zone','vùng lớn quanh dự án'),('dong_song','flow','đường giữa sông'),('duong_vang','lead','đường dẫn, chạy tools/duong_dan.py')):
    if v['kieu'].get('mo')==a and not site.get(b): loi.append(f"kieu.mo = {a} cần {c} trong site.json — chọn kiểu khác")
for ten,n,cm in trung(v,sys.argv[1]):
    if n>=6: loi.append(f'giống video "{ten}" {n}/8 kiểu — chạy tools/chon_kieu.py')
    elif cm and n>=4: nhac.append(f'cùng màu chính và {n}/8 kiểu với "{ten}"')
C=v['canh']; E=[c['tu'] for c in C[1:]]+[v['dai']]; TOI={'vi_tri':3.4,'lo_dat':2.2,'thap':4,'tien_ich':3.4,'ngay_dem':3.4,'mat_bang':4,'can_ho':2.4,'tong_quan':3.4}; W=900
do=lambda t,f,s:F(f,s).getlength(t); ours=[i for i,t in enumerate(site['towers']) if not t.get('near')]; U={u['id']:u for u in plan['units']}; thay=[]
for i,(c,e) in enumerate(zip(C,E)):
    n=f"cảnh {i+1} ({c.get('loai')})"; T=e-c['tu']
    if c.get('loai') not in TOI: loi.append(f'{n}: loại không có; dùng {", ".join(TOI)}'); continue
    if c['loai'] in thay and c['loai'] not in('can_ho','mat_bang','tien_ich'): loi.append(f'{n}: loại này đã dùng rồi')
    need=TOI[c['loai']]+(0.75*max(0,len(c.get('the',[]))-2) if c['loai']=='tien_ich' else 0)+(1.0*max(0,len(c.get('so',[]))-2) if c.get('so') else 0)
    if T<need: loi.append(f'{n}: dài {T:.1f}s, cần ít nhất {need:.1f}s')
    if T>9: nhac.append(f'{n}: dài {T:.1f}s, dễ đứng hình — tách thành hai cảnh')
    m=re.sub(r'[{}]','',c.get('chinh') or '').upper()
    if not m and c['loai']!='can_ho': loi.append(f'{n}: thiếu chữ chính')
    if m:
        s=min(190,190*(W-10)/max(1,do(m,'Anton-Regular.ttf',190)))
        if s<104: loi.append(f'{n}: chữ chính "{m}" dài quá (còn {s:.0f}px) — rút còn tối đa ~20 ký tự')
    d=' '.join(c.get('dan') or []); 
    if len(c.get('dan') or [])>2: loi.append(f'{n}: "dan" tối đa 2 mảnh')
    if d and do(d,'PlayfairDisplay-Italic-VF.ttf',50)+14>W: loi.append(f'{n}: chữ dẫn "{d}" tràn khung')
    if c.get('duoi') and do(c['duoi'],'PlayfairDisplay-Italic-VF.ttf',62)>W: loi.append(f'{n}: chữ dưới "{c["duoi"]}" dài quá')
    if c['loai'] in('mat_bang','can_ho'):
        if c['loai']=='mat_bang':
            t=c.get('toa',ours[0])
            if t not in ours: loi.append(f'{n}: toa {t} không phải toà của dự án {ours}')
            elif not 3<=c.get('tang',site['towers'][t]['floors']//2)<=site['towers'][t]['floors']-3: loi.append(f'{n}: tang phải từ 3 tới {site["towers"][t]["floors"]-3}')
        elif 'mat_bang' not in thay: loi.append(f'{n}: can_ho phải đứng sau mat_bang')
        for q in c.get('can',[]):
            if q not in U: loi.append(f'{n}: căn "{q}" không có trong mặt bằng {list(U)}')
        if c['loai']=='can_ho' and not c.get('can'): loi.append(f'{n}: thiếu "can"')
        if c['loai']=='can_ho' and len(c.get('can',[]))==1 and c['can'][0] in U:
            q=re.search(r'([\d.,]+)\}?\s*(M²|M2|m²)',c.get('chinh') or '')
            if q and abs(float(q.group(1).replace('.','').replace(',','.'))-U[c['can'][0]]['area'])>.06: loi.append(f"{n}: diện tích {q.group(1)} khác mặt bằng {U[c['can'][0]]['area']}")
        if 'ngay_dem' in thay: loi.append(f'{n}: mặt bằng phải trước ngay_dem (giờ trong ngày chỉ đi một chiều)')
    if c['loai']=='vi_tri' and c.get('the') and site.get('chu_dat'): nhac.append(f'{n}: thẻ ở cảnh vị trí dễ đè tên vùng trên bản đồ — chuyển thẻ sang một cảnh tien_ich')
    if c['loai']=='tien_ich':
        if not 1<=len(c.get('the',[]))<=4: loi.append(f'{n}: cần 1–4 thẻ')
    for q in c.get('the',[]):
        if isinstance(q['o'],list):
            if math.dist(q['o'][:2],site['center'])>900: loi.append(f'{n}: thẻ "{q["chinh"]}" cách dự án hơn 900 m, ngoài vùng dựng 3D')
        elif not re.match(r'^(can:.+|toa:\d+)$',q['o']): loi.append(f'{n}: vị trí thẻ "{q["o"]}" sai')
        if q.get('anh') and not (root/'public'/q['anh']).exists(): loi.append(f'{n}: thẻ "{q["chinh"]}" trỏ ảnh không có: public/{q["anh"]}')
        if do(q['chinh'],'BeVietnamPro-ExtraBold.ttf',40)>520: loi.append(f'{n}: thẻ "{q["chinh"]}" dài quá')
    if sum(bool(q.get('anh')) for q in c.get('the',[]))>2: loi.append(f'{n}: tối đa 2 thẻ có ảnh một cảnh (nhiều hơn sẽ chen nhau) — chia sang cảnh tien_ich nữa')
    for q in c.get('so',[]):
        if q['nhan'].strip().lower() in('khoảng','hơn','gần','tới','từ','đến'): loi.append(f'{n}: nhãn thông số "{q["nhan"]}" không đủ nghĩa — ghi rõ, ví dụ "Số căn (khoảng)"')
    if len(c.get('so',[]))>5: loi.append(f'{n}: tối đa 5 thông số')
    thay.append(c['loai'])
if C[0]['tu']!=0: loi.append('cảnh đầu phải bắt đầu ở giây 0')
if any(b['tu']<=a['tu'] for a,b in zip(C,C[1:])): loi.append('"tu" phải tăng dần')
if 'thap' in thay and 'lo_dat' in thay and thay.index('lo_dat')>thay.index('thap'): loi.append('lo_dat phải trước thap')
if 'thap' not in thay and v['dai']>=20: loi.append('thiếu cảnh thap: toà nhà hiện lên lúc máy còn ở xa, người xem không thấy nhà mọc — thêm một cảnh thap (từ 4 giây, tốt nhất 4,5–5) ngay trước cảnh tien_ich / mat_bang đầu tiên; chữ lấy số tháp hoặc số tầng trong kịch bản; thiếu giờ thì bớt cảnh khác hoặc kéo dài video vài giây')
if 'lo_dat' not in thay and 'vi_tri' in thay: nhac.append('thiếu lo_dat: người xem không thấy rõ khu đất')
if thay and thay[-1]!='tong_quan': nhac.append('nên kết bằng tong_quan')
L=v.get('loi') or []
for a,b in zip(L,L[1:]):
    if b['tu']<a['den']-.01: loi.append(f'phụ đề chồng nhau ở {b["tu"]}s')
for q in L:
    w=do(q['chu'].replace('*',''),'BeVietnamPro-Bold.ttf',46)
    if w>860*1.9: loi.append(f'phụ đề quá 2 dòng: "{q["chu"][:40]}…"')
    if q['den']>v['dai']+.05: loi.append(f'phụ đề vượt độ dài video: {q["den"]}s')
if re.search(r'\d',json.dumps(C,ensure_ascii=False)) and not v.get('nguon'): loi.append('thiếu "nguon": ghi nguồn cho các con số trên hình')
for x in loi: print('LỖI ',x)
for x in nhac: print('NHẮC',x)
print('ĐẠT' if not loi else f'{len(loi)} lỗi phải sửa'); sys.exit(1 if loi else 0)
