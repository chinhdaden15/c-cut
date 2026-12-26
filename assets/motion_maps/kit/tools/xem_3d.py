"""Chụp ảnh tĩnh từ video.json (một lần mở trình duyệt) → một tờ ghép.
  python tools/xem_3d.py video.json ra.jpg                 # tự chọn 2 khung mỗi cảnh
  python tools/xem_3d.py video.json ra.jpg --giay 1,5.5,9  # đúng các giây cần xem"""
import json, sys, subprocess, pathlib, tempfile, argparse
from goi_3d import goi
from chung_3d import chay_3d
from PIL import Image, ImageDraw, ImageFont
a=argparse.ArgumentParser(); a.add_argument('video'); a.add_argument('ra'); a.add_argument('--giay'); a.add_argument('--doi',help='tệp JSON danh sách {mau,kieu,nhan} — mỗi khung một kiểu'); a.add_argument('--cot',type=int,default=6); a.add_argument('--rong',type=int,default=330); a.add_argument('--ti',type=float,default=.4); a.add_argument('--luong',type=int,default=2)
a=a.parse_args(); root=pathlib.Path(__file__).resolve().parent.parent; v=json.load(open(a.video,encoding='utf-8')); C=v['canh']; E=[c['tu'] for c in C[1:]]+[v['dai']]
doi=json.load(open(a.doi,encoding='utf-8')) if a.doi else None
if a.giay: T=[float(x) for x in a.giay.split(',')]
else: T=[x for c,e in zip(C,E) for x in ((c['tu']+(e-c['tu'])*.42),e-.45)]
if doi and len(T)<len(doi): T=(T*len(doi))[:len(doi)]
F=[round(t*30) for t in T]; tmp=pathlib.Path(tempfile.mkdtemp()); (tmp/'p.json').write_text(json.dumps({'video':v,'frames':F,**({'doi':doi} if doi else {})},ensure_ascii=False),encoding='utf-8')
r=chay_3d(['render',goi(),'Khu3DPick',str(tmp/'o'),'--sequence','--image-format=jpeg','--jpeg-quality=92','--log=error','--timeout=180000',f'--props={tmp/"p.json"}',f'--scale={a.ti}',f'--concurrency={a.luong}'],tmp/'o')
L=sorted((tmp/'o').glob('*.jpeg')) if (tmp/'o').exists() else []
if not L: print((r.stdout+r.stderr)[-1500:]); sys.exit(1)
W=a.rong; H=W*16//9; n=len(L); cot=min(a.cot,n); S=Image.new('RGB',(cot*W,((n+cot-1)//cot)*H)); D=ImageDraw.Draw(S); ft=ImageFont.truetype(str(root/'public/fonts/BeVietnamPro-Bold.ttf'),15)
for i,p in enumerate(L):
    x,y=(i%cot)*W,(i//cot)*H; S.paste(Image.open(p).resize((W,H),Image.LANCZOS),(x,y)); s=(doi[i].get('nhan') if doi else None) or f'{T[i]:.1f}s'; D.rectangle((x,y,x+10+D.textlength(s,ft),y+22),fill=(0,0,0)); D.text((x+5,y+2),s,font=ft,fill=(255,255,255))
pathlib.Path(a.ra).parent.mkdir(parents=True,exist_ok=True); S.save(a.ra,quality=90); print(n,'khung →',a.ra)
