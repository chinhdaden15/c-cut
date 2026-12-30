"""Đóng gói khuôn một lần rồi dùng lại cho mọi lần chụp / dựng (nhanh hơn, chạy song song không đụng nhau). Mã hoặc dữ liệu đổi thì tự gói lại."""
import hashlib, os, pathlib, shutil, subprocess, sys, time
from chung_3d import REMOTION
root=pathlib.Path(__file__).resolve().parent.parent; OUT=root/'.goi3d'      # của RIÊNG dự án (node_modules là thư mục chung mọi dự án: để ở đó sẽ lấy nhầm bản gói của dự án khác)
def moi():                                            # dấu của mã + dữ liệu: đổi, thêm, bớt tệp nào cũng ra dấu khác
    F=sorted((str(f.relative_to(root)),f.stat().st_mtime_ns,f.stat().st_size) for d in ('src','public') for f in (root/d).rglob('*') if f.is_file())
    return hashlib.sha1(repr(F).encode()).hexdigest()[:12]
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
        _khoa(k); m=moi(); b=OUT/f'b_{m}'; xong=b/'xong'         # mỗi lần mã / dữ liệu đổi là một thư mục mới: bản đang dựng dở không bị ghi đè
        if xong.exists() and (b/'index.html').exists(): return str(b)
        shutil.rmtree(b,ignore_errors=True)                                 # lần trước bị ngắt giữa chừng → bỏ bản dở
        r=subprocess.run([*REMOTION(),'bundle','--out-dir',str(b),'--log=error'],cwd=root,capture_output=True,text=True)
        if not (b/'index.html').exists() or r.returncode: print((r.stdout+r.stderr)[-1500:]); sys.exit('gói khuôn lỗi')
        xong.write_text('')
        for c in sorted(OUT.glob('b_*'),key=lambda f:f.stat().st_mtime)[:-2]: shutil.rmtree(c,ignore_errors=True)
        return str(b)
if __name__=='__main__': t=time.time(); print(goi(),f'{time.time()-t:.1f}s')
