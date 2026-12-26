"""Phần dùng chung: danh mục kiểu, mốc thời gian từng cảnh (khớp canh.ts), lịch sử video đã làm."""
import json, os, pathlib, re
root=pathlib.Path(__file__).resolve().parent.parent
_k=(root/'src/site3d/kieu.ts').read_text(encoding='utf-8'); _e=(root/'src/site3d/engine.ts').read_text(encoding='utf-8')
def _ds(n,s): return re.findall(r'"(\w+)"',re.search(rf'export const {n} = \[(.*?)\]',s).group(1))
KIEU={'mo':_ds('MO',_k),'thap':_ds('RISE',_e),'tang':_ds('CUTS',_e),'can':_ds('UNITS',_e),'chu':_ds('CHU',_k),'the':_ds('THE',_k),'so':_ds('SO',_k),'may':_ds('MAY',_k)}   # đọc thẳng từ mã, không chép tay
MAU=json.load(open(root/'src/site3d/mau.json',encoding='utf-8'))
def _home():                                                 # thư mục app C-Cut (có tools/motion_maps/ready.json) — None khi chạy ở máy dev ngoài app
    for d in [os.environ.get('CCUT_HOME'),*root.resolve().parents]:
        if d and (pathlib.Path(d)/'tools/motion_maps/ready.json').exists(): return pathlib.Path(d)
HOME=_home()
# lịch sử DÙNG CHUNG mọi dự án trên máy (mỗi dự án một thư mục rmap riêng) → video sau không lặp kiểu video trước
LS=pathlib.Path(os.environ.get('MM3D_LICH_SU') or (HOME/'tools/motion_maps/lich_su_3d.json' if HOME else root/'lich_su_3d.json'))
def NODE():
    """node của bộ dựng (ready.json của app); máy dev: node trên PATH"""
    if HOME:
        n=json.loads((HOME/'tools/motion_maps/ready.json').read_text(encoding='utf-8')).get('node')
        if n and pathlib.Path(n).exists(): return n
    import shutil; return shutil.which('node') or 'node'
def FFMPEG():
    """ffmpeg đi kèm app (thagent.hyper.runtime); máy dev: ffmpeg trên PATH"""
    if HOME:
        import sys; sys.path.insert(0,str(HOME))
        try:
            from thagent.hyper.runtime import ffmpeg_exe
            f=ffmpeg_exe()
            if f: return f
        except Exception: pass
    import shutil; return shutil.which('ffmpeg') or 'ffmpeg'
def REMOTION(): return [NODE(),str(root/'node_modules/@remotion/cli/remotion-cli.js')]
def chay_3d(args,ra):
    """Remotion cho 3D: vẽ bằng GPU (--gl=angle, nhanh ~20 lần); máy không có GPU / trình điều khiển đồ hoạ lỗi → tự vẽ lại bằng CPU (--gl=swangle)."""
    import subprocess, shutil, sys
    for g in dict.fromkeys([os.environ.get('MM3D_GL') or 'angle','swangle']):
        shutil.rmtree(ra,ignore_errors=True)
        r=subprocess.run([*REMOTION(),*args,f'--gl={g}'],cwd=root,capture_output=True,text=True,encoding='utf-8',errors='replace')
        if r.returncode==0 and any(pathlib.Path(ra).glob('*.jpeg')): return r
        if g!='swangle': print(f'Remotion --gl={g} không dựng được → dựng lại bằng CPU (--gl=swangle, chậm hơn)',file=sys.stderr)
    return r
lich_su=lambda: json.loads(LS.read_text(encoding='utf-8')) if LS.exists() else []
def ghi_lich_su(v,ten,tep): tep=str(pathlib.Path(tep).resolve()); L=lich_su(); L=[x for x in L if x['ten']!=ten and x.get('tep')!=tep]+[{'ten':ten,'tep':tep,'du_an':v['du_an'],'mau':v['mau'],'kieu':v['kieu']}]; LS.parent.mkdir(parents=True,exist_ok=True); LS.write_text(json.dumps(L[-60:],ensure_ascii=False,indent=1),encoding='utf-8')
def du_lieu(d): b=root/'public/khu3d'/d; return json.load(open(b/'site.json',encoding='utf-8')),json.load(open(b/'plan.json',encoding='utf-8'))
def khac(tep): tep=str(pathlib.Path(tep).resolve()); return [x for x in lich_su() if x.get('tep')!=tep]      # bỏ chính video này: sửa rồi dựng lại không bị coi là trùng
def trung(v,tep,gan=5):                                   # (video cũ, số kiểu giống, cùng màu chính?)
    o=[]
    for x in khac(tep)[-gan:]: o.append((x['ten'],sum(x['kieu'].get(k)==v['kieu'].get(k) for k in KIEU),x['mau'][:2]==v['mau'][:2]))
    return o
def moc(v):
    C=v['canh']; E=[c['tu'] for c in C[1:]]+[v['dai']]; go=lambda i:0 if i==0 else min(1.6,max(.9,(E[i]-C[i]['tu'])*.32)); f=lambda k:next((i for i,c in enumerate(C) if c['loai']==k),-1)
    iV,iL,iT=f('vi_tri'),f('lo_dat'),f('thap'); n3=next((i for i,c in enumerate(C) if c['loai'] not in('vi_tri','lo_dat')),-1); tk=max(0,C[n3]['tu']-1.3) if n3>0 else -9
    v0=C[iV]['tu'] if iV>=0 else -9; l0=C[iL]['tu'] if iL>=0 else (max(v0+1.5,tk-.8) if iV>=0 else -9); return dict(E=E,go=go,iV=iV,iL=iL,iT=iT,tk=tk,v0=v0,l0=l0)
