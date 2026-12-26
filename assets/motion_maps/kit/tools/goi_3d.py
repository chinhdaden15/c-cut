"""Đóng gói khuôn một lần rồi dùng lại cho mọi lần chụp / dựng (nhanh hơn, chạy song song không đụng nhau). Mã hoặc dữ liệu đổi thì tự gói lại."""
import os, pathlib, subprocess, sys, time
from chung_3d import REMOTION
root=pathlib.Path(__file__).resolve().parent.parent; OUT=root/'node_modules/.goi3d'
def moi():                                            # dấu thời gian mới nhất của mã + dữ liệu
    return max(f.stat().st_mtime for d in ('src','public') for f in (root/d).rglob('*') if f.is_file())
def _khoa(k):                                         # chạy song song (xem + dựng) không gói đè nhau; Windows không có fcntl
    if os.name=='nt':
        import msvcrt
        while True:
            try: k.seek(0); msvcrt.locking(k.fileno(),msvcrt.LK_LOCK,1); return
            except OSError: time.sleep(.5)
    import fcntl; fcntl.flock(k,fcntl.LOCK_EX)
def goi():
    OUT.mkdir(parents=True,exist_ok=True)
    with open(OUT/'khoa','a+') as k:
        _khoa(k); m=moi(); b=OUT/'b'; d=OUT/'dau'
        if d.exists() and (b/'index.html').exists() and float(d.read_text())>=m: return str(b)
        r=subprocess.run([*REMOTION(),'bundle','--out-dir',str(b),'--log=error'],cwd=root,capture_output=True,text=True)
        if not (b/'index.html').exists() or r.returncode: print((r.stdout+r.stderr)[-1500:]); sys.exit('gói khuôn lỗi')
        d.write_text(str(m)); return str(b)
if __name__=='__main__': t=time.time(); print(goi(),f'{time.time()-t:.1f}s')
