"""Soát → dựng → ghép tiếng → đo. python tools/dung_3d.py video.json ra.mp4 [--giong giong.wav]. Ghi vào lịch sử để video sau không trùng."""
import argparse, json, subprocess, sys, pathlib, tempfile, re, shutil
from concurrent.futures import ThreadPoolExecutor
from chung_3d import *
from goi_3d import goi
a=argparse.ArgumentParser(); a.add_argument('video'); a.add_argument('ra'); a.add_argument('--giong'); a.add_argument('--ti',type=float,default=1); a.add_argument('--luong',type=int,default=4); a.add_argument('--khong-ghi',action='store_true'); a=a.parse_args(); T=pathlib.Path(__file__).parent
if subprocess.run([sys.executable,str(T/'kiem_3d.py'),a.video]).returncode: sys.exit('sửa hết LỖI rồi chạy lại')
v=json.load(open(a.video,encoding='utf-8')); t=pathlib.Path(tempfile.mkdtemp()); (t/'p.json').write_text(json.dumps({'video':v},ensure_ascii=False),encoding='utf-8'); b=goi()
def hinh(): return chay_3d(['render',b,'Khu3D',str(t/'o'),'--sequence','--image-format=jpeg','--jpeg-quality=95','--log=error','--timeout=180000',f'--props={t/"p.json"}',f'--scale={a.ti}',f'--concurrency={a.luong}'],t/'o')   # xuất ảnh rồi mã hoá bằng ffmpeg của máy: ffmpeg đi kèm Remotion không chạy trên macOS 13
with ThreadPoolExecutor(2) as x: h=x.submit(hinh); s=x.submit(subprocess.run,[sys.executable,str(T/'am_3d.py'),a.video,str(t/'fx.wav')]); h=h.result(); s=s.result()
A=sorted((t/'o').glob('*.jpeg')) if (t/'o').exists() else []; can=round(v['dai']*30)
if len(A)!=can or s.returncode: sys.exit(f'dựng hỏng: có {len(A)}/{can} khung\n'+(h.stdout+h.stderr)[-1500:])
for i,p in enumerate(A): p.rename(t/'o'/f'{i:05d}.jpg')
if a.giong: fc='[2:a]aresample=48000,pan=stereo|c0=c0|c1=c0,apad,asplit[g][k];[1:a][k]sidechaincompress=threshold=0.03:ratio=5:attack=40:release=350[f];[f]volume=0.55[f2];[g][f2]amix=2:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000[a]'
else: fc='[1:a]volume=2.6dB,alimiter=limit=0.84:level=false[a]'
subprocess.run([FFMPEG(),'-y','-v','error','-framerate','30','-i',str(t/'o'/'%05d.jpg'),'-i',str(t/'fx.wav'),*(['-i',a.giong] if a.giong else []),'-filter_complex',fc,'-map','0:v','-map','[a]','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','18','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv','-c:a','aac','-b:a','192k','-t',str(v['dai']),'-movflags','+faststart',a.ra],check=True)
o=subprocess.run([FFMPEG(),'-hide_banner','-i',a.ra,'-vf','scale=270:-1,blackdetect=d=0.1:pix_th=0.05,freezedetect=n=0.0008:d=1.2','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr
print('độ dài',v['dai'],'· độ to',re.findall(r'I:\s+(-?[\d.]+) LUFS',o)[-1:],'· khung đen',len(re.findall('black_start',o)),'· đứng hình',re.findall(r'freeze_start: ([\d.]+)',o)); shutil.rmtree(t)
if not a.khong_ghi: ghi_lich_su(v,pathlib.Path(a.ra).stem,a.video)
print('xong →',a.ra)
