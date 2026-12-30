"""Quét khối đè / dính nhau trên cảnh motion graphic × bộ kiểu × hai khổ (assets/kiem/do_khoi.js).  python packaging/quet_khoi.py <thư mục tạm> <hạt giống> <số bộ> [--moi-dan]"""
import json, random, sys
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))            # chạy trong bài kiểm bản đóng gói thì dùng thagent của bản đó
CANH = [dict(kind="m_title", lead="khách trả tiền cho", word="Niềm tin", sub="không phải số lượng"),
        dict(kind="m_words", lines=[dict(text="Bán giá trị", at=.2, hl="giá trị"), dict(text="không bán giá", at=.8)]),
        dict(kind="m_compare", title="Trước và sau", a=dict(label="Cũ", value="300", sub="mỗi dự án"), b=dict(label="Mới", value="5.500", sub="mỗi dự án"), at=[.3, .9]),
        dict(kind="m_number", title="giá mỗi dự án", value_to=5500, unit="triệu", sub="cho một bộ nhận diện", hit_at=1.6),
        dict(kind="m_steps", title="Nội dung video", items=["Gọi tư vấn", "Báo giá, hoá đơn", "Lấy đủ thông tin", "Bàn giao"], at=[.6, 1.0, 1.4, 1.8]),
        dict(kind="m_steps", items=["Gọi tư vấn", "Báo giá, hoá đơn", "Lấy đủ thông tin"], at=[.6, 1.0, 1.4]),
        *[dict(kind="m_nodes", mode=m, n=3, top="Bạn dẫn dắt", items=["Trôi chảy hơn", "Tin quyết định", "Dễ hướng dẫn"], at=[.2, .4, .6]) for m in ("fan", "chain", "hub")],
        dict(kind="m_portrait", people=[dict(name="Đỗ Mỹ Ẩn", role="kỹ sư", year="1990", at=.3), dict(name="Lê An", role="kiến trúc sư", at=.6)], word="Đội ngũ", lead="gặp"),
        dict(kind="m_portrait", people=[dict(name="Đỗ Mỹ", role="kỹ sư", at=.3), dict(name="Lê An", role="nhà thơ", at=.6), dict(name="Vũ Hà", role="bác sĩ", at=.9)], word="Đội ngũ"),
        dict(kind="pip_cards", pip="portrait", corner="tr", side=dict(kick="Quy trình", lead="tự tin để", name="Lên hạng"), cards=[dict(title="Tăng giá", icon="chart", at=.8), dict(title="Bán hàng thuyết phục", icon="star", at=1.5, hot=True), dict(title="Giữ khách lâu", icon="people", at=2)]),
        dict(kind="pip_cards", pip="wide", heading="Ba việc cần làm", cards=[dict(title="Tăng giá", icon="chart", at=.8), dict(title="Bán hàng thuyết phục", icon="star", at=1.5)]),
        dict(kind="m_chart", title="Doanh thu", label="mỗi quý", sub="cả năm", value_from=10, value_to=70, hit_at=1.6),
        dict(kind="checklist", title="Cần chuẩn bị", items=["Giấy tờ nhà", "Bản vẽ", "Dự toán"], style="classic", at=[.4, 1, 1.4]),
        dict(kind="chips", items=[dict(text="Trường học"), dict(text="Bệnh viện"), dict(text="Công viên")], at=[.4, 1, 1.4]), dict(kind="iconrow", icons=["3d:money", "3d:chart", "3d:star"], lead="ba điều", text="Nên nhớ", at=[.4, 1, 1.4]),
        dict(kind="compare", title="Hai lựa chọn", left=dict(title="Thuê", items=["Linh hoạt", "Mất tiền"]), right=dict(title="Mua", items=["Tích sản", "Trả góp"]), at=[.4, 1]),
        dict(kind="compare", a=dict(label="Trước", value="3 tỷ"), b=dict(label="Sau"), at=[.4, 1]),
        dict(kind="m_title", _onmedia=True, over=True, lead="không gian", word="PHÒNG KHÁCH", sub="nơi tôi thư giãn", style="glow", at=[.2, .5, 1]),      # tiêu đề trên ảnh nền
        dict(kind="m_words", _onmedia=True, over=True, size="big", lines=[dict(text="mỗi ngày ngắm nhìn", at=.2), dict(text="thiên nhiên", at=.6, hl="thiên nhiên"), dict(text="cảm nhận cuộc sống", at=1)]),
        dict(kind="m_words", _onmedia=True, over=True, size="big", lines=[dict(text="hái · phơi", at=.1), dict(text="RANG", at=.5, hl="RANG"), dict(text="XAY", at=1, hl="XAY")]),      # hai từ nhấn liền nhau
        dict(kind="m_words", size="big", lines=[dict(text="nuôi dưỡng cảm xúc", at=.2, hl="cảm xúc"), dict(text="chất lượng cuộc sống", at=.6, hl="cuộc sống"), dict(text="cho gia đình", at=1, hl="gia đình")])]


def quet(d: Path, seed: int, so: int, moi_dan=False, canh=None, kho=((1920, 1080), (1080, 1920))):
    from thagent import kho_kieu as K, mg2 as M, soat_khoi as SK
    rnd = random.Random(seed); cu = []; hong = Counter(); ds = []
    for i in range(so):
        b = K._tao(rnd, cu); cu.append(b)
        if moi_dan: b = dict(b, dan=list(K.DAN)[(i + seed) % len(K.DAN)])
        for W, H in kho:
            for ci, sc in enumerate(canh or CANH):
                sc = K.gan(dict(json.loads(json.dumps(sc)), id=f"d{len(ds)}"), b, ci)
                try:
                    lay = M.layer(sc, W, H, 6.0)
                except Exception as e:
                    hong[f"{sc['kind']}: {type(e).__name__} {e}"[:120]] += 1; continue
                ds.append((f'{sc["kind"]}{sc.get("mode", "")}#{ci} {W}x{H} bộ{i} dan={b["dan"]} the={b["the"]} sd={b["so_do"]} ds={b["ds"]}',
                           {"width": W, "height": H, "fps": 30, "duration": 6.0, "background": "#223", "scenes": [{"start": 0, "duration": 6.0, "layers": [lay]}]}, [5.2]))
    return len(ds), {k: [t, r[0][1]] for k, (t, r) in enumerate(SK.do(ds, d)) if r}, hong


if __name__ == "__main__":
    n, o, hong = quet(Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), "--moi-dan" in sys.argv)
    print(f"đo {len(o)}/{n} cảnh"); [print("KHÔNG DỰNG", v, e) for e, v in hong.items()]
    for k, (ten, l) in o.items():
        for x in l: print(k, ten, "|", *x)
