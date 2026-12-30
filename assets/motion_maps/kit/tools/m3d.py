"""Một cửa cho khuôn Motion Maps 3D (chạy trong <pdir>/rmap, xem skill motion-maps · references/3d/):
  m3d.py du_lieu [<du_an>]              in toà / tầng / căn / tiện ích có sẵn (không ghi gì)
  m3d.py chon video.json --mau-du-an "#rrggbb"   tự điền màu + kiểu chuyển động, không trùng các video gần đây
  m3d.py kiem video.json                soát lỗi (ĐẠT mới được chụp / dựng)
  m3d.py xem video.json xem.jpg [--giay 1,5.5]   chụp ảnh tĩnh ghép một tờ → MỞ RA XEM
  m3d.py chot video.json [--giong voice.wav]     TRONG APP: soát + chép vào src/video3d.json + tiếng hiệu ứng trộn giọng → <pdir>/voice_sfx.wav + ghi lịch sử
  m3d.py chot video.json --clip         đoạn 3D ngắn chèn vào Talking Head (không giọng, không tiếng riêng)
  m3d.py dung video.json ra.mp4 [--giong giong.wav]   NGOÀI APP: dựng cả video (trong app thì app tự xuất)"""
import sys, subprocess, pathlib, os, json, math, shutil, tempfile
T=pathlib.Path(__file__).resolve().parent; L={'chon':'chon_kieu.py','kiem':'kiem_3d.py','xem':'xem_3d.py','dung':'dung_3d.py','tieng':'am_3d.py'}
c=sys.argv[1] if len(sys.argv)>1 else ''
run=lambda *a: subprocess.run([sys.executable,*map(str,a)]).returncode
if c in L: sys.exit(run(T/L[c],*sys.argv[2:]))
from chung_3d import du_lieu, root, ghi_lich_su, FFMPEG
K3=root/'public/khu3d'
co_mb=lambda p: bool(p.get('units') and p.get('walls'))     # có mặt bằng tầng thật (plan3d.py) — không có thì KHÔNG dựng 3D

if c=='du_lieu':
    if len(sys.argv)<3: print('dự án có sẵn:',', '.join(sorted(p.name for p in K3.iterdir())) if K3.exists() else '(chưa có — làm dữ liệu trước)'); sys.exit()
    s,p=du_lieu(sys.argv[2]); print('mở bản đồ dùng được: vong_loang, rem_sang, may_re'+(', tia_sang' if s['zone'] else '')+(', dong_song' if s.get('flow') else '')+(', duong_vang' if s.get('lead') else ''))
    if not co_mb(p): print('CHƯA CÓ MẶT BẰNG TẦNG THẬT — không dựng 3D: tìm mặt bằng (references/3d/du-lieu.md §2) hoặc dựng 2D (DuAn)'); sys.exit(1)
    for i,t in enumerate(s['towers']):
        if not t.get('near'): print(f"toà {i}: {t['id']} · {t['floors']} tầng · chân tại {[round(x) for x in t['c']]}")
    for u in p['units']: print(f"căn {u['id']}: {u['name']} · {u['area']} m²")
    N={'pool':'hồ bơi','play':'sân chơi trẻ em','court':'sân thể thao','prom':'quảng trường ven sông','plaza':'quảng trường','deck':'sàn gỗ','lawn':'bãi cỏ'}; X=[t for t in s['towers'] if not t.get('near')]
    for a in s['areas']:
        c0=[round(sum(q[i] for q in a['pts'])/len(a['pts'])) for i in(0,1)]
        if min(math.dist(c0,t['c']) for t in X)<130 and min(math.dist(c0,t['c']) for t in X)<=min([math.dist(c0,t['c']) for t in s['towers'] if t.get('near')] or [1e9]): print(f"tiện ích trong khu: {N.get(a['k'],a['k'])} tại [{c0[0]},{c0[1]},1]")
    if s.get('marina'): print('tiện ích trong khu: bến thuyền tại',[round(s['marina']['c'][0]),round(s['marina']['c'][1]),5])
    f=K3/sys.argv[2]/'diem.json'
    if f.exists(): [print(f"quanh dự án: {d['ten']} tại {d['o']} · {d.get('xa','')}") for d in json.load(open(f,encoding='utf-8'))]
    sys.exit()

if c=='chot':          # trong app: chuẩn bị đủ để app tự xuất composition Khu3D
    import argparse
    a=argparse.ArgumentParser(); a.add_argument('cmd'); a.add_argument('video'); a.add_argument('--giong'); a.add_argument('--clip',action='store_true'); a=a.parse_args()
    pdir=root.parent; vp=pathlib.Path(a.video).resolve(); g=pathlib.Path(a.giong).resolve() if a.giong else pdir/'voice.wav'
    if run(T/'kiem_3d.py',vp): sys.exit('sửa hết LỖI rồi chạy lại')
    v=json.load(open(vp,encoding='utf-8'))
    if a.clip:             # đoạn 3D chèn vào Talking Head: không giọng, không tiếng riêng (tiếng do video chủ lo)
        shutil.copy2(vp,root/'src/video3d.json'); print('xong: src/video3d.json. Dựng clip: .venv/bin/python -m thagent.motion_maps clip3d',pdir,pdir/'assets_web/khu3d.mp4'); sys.exit()
    if g.exists():
        import soundfile as sf
        dg=sf.info(str(g)).duration
        if v['dai']<dg-.05 or v['dai']>dg+1.5: sys.exit(f"LỖI  dai = {v['dai']}s nhưng giọng dài {dg:.2f}s — đặt dai trong khoảng {dg:.1f}–{dg+1:.1f}")
    shutil.copy2(vp,root/'src/video3d.json')
    t=pathlib.Path(tempfile.mkdtemp())
    if run(T/'am_3d.py',vp,t/'fx.wav'): sys.exit('tiếng hiệu ứng lỗi')
    out=pdir/'voice_sfx.wav'
    if g.exists():
        fc='[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0,apad,asplit[g][k];[0:a][k]sidechaincompress=threshold=0.03:ratio=5:attack=40:release=350[f];[f]volume=0.55[f2];[g][f2]amix=2:normalize=0,aresample=48000[a]'
        subprocess.run([FFMPEG(),'-y','-v','error','-i',str(t/'fx.wav'),'-i',str(g),'-filter_complex',fc,'-map','[a]','-t',str(v['dai']),'-c:a','pcm_s16le',str(out)],check=True)
    else:
        shutil.copy2(t/'fx.wav',out)
    shutil.rmtree(t,ignore_errors=True)
    ghi_lich_su(v,pdir.name,vp)
    print('xong: src/video3d.json + voice_sfx.wav. Ghi plan_ready.json =',json.dumps({"ready":True,"comp":"Khu3D","audio":"voice_sfx.wav","formats":["9x16"],"summary":"<1 câu>"},ensure_ascii=False)); sys.exit()
print(__doc__)
