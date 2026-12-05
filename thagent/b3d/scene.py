"""Chạy TRONG Blender: dựng phim Hoạt hình 3D từ plan.full.json (build.py bổ sung mặc định) — bối cảnh 3D thật (vân / mô hình CC0,
đèn, trời, mờ hậu cảnh) + nhân vật 2D dán tấm (thiết kế C-Cut) luôn quay về camera, cử động bằng khoá hình từng khung.

  blender -b --factory-startup -P thagent/b3d/scene.py -- plan.full.json [--stills t1,t2,…] [--frames a-b] [--blend 1]

Định dạng plan.json: xem .claude/skills/minh-hoa/SKILL.md (sets · actors · props · emotes · fx · shots).
Tiết kiệm (mặc định bật, tự quyết theo từng shot): bối cảnh không shot nào nhìn tới → không dựng; hầm chỉ dựng đoạn được quay;
mỗi shot chỉ bật vật trong khung + đèn chiếu tới chỗ camera nhìn (max_lights, light_min); tắt mặt trời / đèn phụ khi shot không dùng;
res_pct 67 (phóng lanczos khi ghép), samples 8, đèn phụ không đổ bóng (dưới chân nhân vật có bóng mềm).
"""
import bpy, bmesh, json, math, os, random, sys, time
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kinds import SET_KINDS, SKIES, SIZES, ANGLES   # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
PLAN = json.load(open(argv[0], encoding="utf-8"))
FPS = PLAN.get("fps", 24)
NF = int(round(PLAN["dur"] * FPS))
PARTS = PLAN["parts_dir"]
ASSETS = PLAN["assets"]

bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene
SC.render.engine = "BLENDER_EEVEE_NEXT"
SC.render.resolution_x, SC.render.resolution_y = PLAN.get("w", 1080), PLAN.get("h", 1920)
SC.render.fps = FPS
SC.render.resolution_percentage = PLAN.get("res_pct", 67)            # dựng 2/3 cỡ rồi phóng lanczos khi ghép — nhanh ~2 lần, gần như không thấy khác
SC.frame_start, SC.frame_end = 0, NF - 1
SC.eevee.taa_render_samples = PLAN.get("samples", 8)
SC.eevee.use_shadows = True
SC.eevee.shadow_ray_count = 1
SC.eevee.shadow_step_count = 4
SC.eevee.shadow_pool_size = "1024"                    # nhiều đèn đổ bóng: thiếu bộ nhớ bóng thì mỗi khung chậm gấp trăm lần
SC.eevee.shadow_resolution_scale = PLAN.get("shadow_scale", .5)
SC.eevee.use_raytracing = PLAN.get("raytrace", False)
SC.view_settings.view_transform = "Standard"           # màu nhân vật 2D giữ đúng như vẽ
SC.view_settings.look = "None"
SC.render.image_settings.file_format = "JPEG"
SC.render.image_settings.quality = 92
RNG = random.Random(PLAN.get("seed", 7))


def T(t):
    return int(round(t * FPS))


def F0(t):                                            # khung đầu tiên có thời điểm ≥ t (cùng luật chọn shot của camera)
    return max(0, math.ceil(t * FPS - 1e-6))


# ---------------- vật liệu ----------------
_img = {}


def img(path, data=False):
    k = (path, data)
    if k not in _img:
        im = bpy.data.images.load(path, check_existing=True)
        if data:
            im.colorspace_settings.name = "Non-Color"
        _img[k] = im
    return _img[k]


def pbr(tex_id, tile=2.0, box=False, tint=(1, 1, 1), rough_k=1.0):
    tint = tuple(tint)
    name = f"pbr_{tex_id}_{tile}_{box}_{tint}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    d = os.path.join(ASSETS, "tex", tex_id)
    if not os.path.exists(os.path.join(d, "diff.jpg")):        # thiếu vân → màu trơn (không dừng cả phim)
        print(f"WARN thiếu vân {tex_id}", flush=True)
        return plain(name, tint if tint != (1, 1, 1) else (.6, .6, .6), .7)
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1 / tile)
    L.new(tc.outputs["Object" if box else "UV"], mp.inputs["Vector"])

    def tx(fn, data):
        n = N.new("ShaderNodeTexImage"); n.image = img(os.path.join(d, fn), data)
        if box:
            n.projection = "BOX"; n.projection_blend = .25
        L.new(mp.outputs[0], n.inputs[0]); return n
    dif = tx("diff.jpg", False)
    if tint != (1, 1, 1):
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
        mx.inputs[7].default_value = (*tint, 1); L.new(dif.outputs[0], mx.inputs[6]); L.new(mx.outputs[2], b.inputs["Base Color"])
    else:
        L.new(dif.outputs[0], b.inputs["Base Color"])
    if os.path.exists(os.path.join(d, "rough.jpg")):
        r = tx("rough.jpg", True)
        if rough_k != 1:
            mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = rough_k
            L.new(r.outputs[0], mm.inputs[0]); L.new(mm.outputs[0], b.inputs["Roughness"])
        else:
            L.new(r.outputs[0], b.inputs["Roughness"])
    if os.path.exists(os.path.join(d, "nor.jpg")):
        nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.2
        L.new(tx("nor.jpg", True).outputs[0], nm.inputs["Color"]); L.new(nm.outputs[0], b.inputs["Normal"])
    return m


def plain(name, col, rough=.5, metal=0.0, emit=None):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col[:3], 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0][:3], 1); b.inputs["Emission Strength"].default_value = emit[1]
    return m


def mat_of(p, default=(.7, .7, .7)):
    """vật liệu từ khoá plan: {"tex": mã vân, "tile", "col"} hoặc {"col": [r,g,b]}"""
    if p.get("tex"):
        return pbr(p["tex"], p.get("tile", 1.0), box=True, tint=tuple(p.get("col", (1, 1, 1))))
    c = tuple(p.get("col", default))
    return plain(f"col_{c}_{p.get('rough', .6)}_{p.get('glow', 0)}", c, p.get("rough", .6), p.get("metal", 0),
                 (c, p["glow"]) if p.get("glow") else None)


def card_mat(path):
    """tấm 2D: màu phẳng (phát sáng) × màu đối tượng (ánh cảnh), trong suốt theo kênh alpha"""
    name = "card_" + os.path.basename(path)
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    tx = N.new("ShaderNodeTexImage"); tx.image = img(path); tx.interpolation = "Cubic"; tx.extension = "CLIP"
    oi = N.new("ShaderNodeObjectInfo")
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
    L.new(tx.outputs["Color"], mx.inputs[6]); L.new(oi.outputs["Color"], mx.inputs[7])
    em = N.new("ShaderNodeEmission"); L.new(mx.outputs[2], em.inputs["Color"])
    al = N.new("ShaderNodeMath"); al.operation = "MULTIPLY"; L.new(tx.outputs["Alpha"], al.inputs[0]); L.new(oi.outputs["Alpha"], al.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader")
    L.new(al.outputs[0], ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
    out = N.new("ShaderNodeOutputMaterial"); L.new(ms.outputs[0], out.inputs[0])
    m.surface_render_method = "DITHERED"
    try:
        m.use_transparent_shadow = True
    except AttributeError:
        pass
    return m


# ---------------- hình khối ----------------
def obj(name, me, mat=None, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, me); SC.collection.objects.link(o); o.location = loc
    if mat:
        me.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def box(name, size, loc, mat, rot_z=0):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free()
    o = obj(name, me, mat, loc); o.rotation_euler.z = math.radians(rot_z); return o


def cyl(name, r, h, loc, mat, rot=(0, 0, 0), seg=16):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
    bm.to_mesh(me); bm.free()
    o = obj(name, me, mat, loc); o.rotation_euler = tuple(math.radians(a) for a in rot); return o


def ground(name, x0, x1, y0, y1, z, mat):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new((x, y, z)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    f = bm.faces.new(vs); uv = bm.loops.layers.uv.new()
    for lp in f.loops:
        lp[uv].uv = (lp.vert.co.x, lp.vert.co.y)
    bm.to_mesh(me); bm.free(); return obj(name, me, mat)


_TPL = {}


def model(mid, at, rot=0, scale=1.0, parent=None):
    """mô hình glTF Poly Haven: nhập MỘT lần, các bản sau dùng chung lưới (nhẹ). Trả đối tượng gốc (empty) để đặt / gắn"""
    if mid not in _TPL:
        d = os.path.join(ASSETS, "model", mid); path = None
        for f in (os.listdir(d) if os.path.isdir(d) else []):
            if f.endswith(".gltf"):
                path = os.path.join(d, f)
        if not path:
            print(f"WARN thiếu mô hình {mid}", flush=True); _TPL[mid] = None
        else:
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=path)
            new = [o for o in bpy.data.objects if o not in before]
            root = bpy.data.objects.new(f"M_{mid}", None); SC.collection.objects.link(root)
            for o in new:
                if o.parent is None:
                    o.parent = root
            _TPL[mid] = root
            root.location = at; root.rotation_euler.z = math.radians(rot); root.scale = (scale,) * 3
            if parent:
                root.parent = parent
            return root
    tpl = _TPL[mid]
    if tpl is None:
        return empty(f"M_{mid}_missing", at, parent)
    root = bpy.data.objects.new(f"M_{mid}", None); SC.collection.objects.link(root)

    def dup(src, par):
        for ch in src.children:
            c = ch.copy(); SC.collection.objects.link(c); c.parent = par; c.matrix_parent_inverse = ch.matrix_parent_inverse.copy()
            dup(ch, c)
    dup(tpl, root)
    root.location = at; root.rotation_euler.z = math.radians(rot); root.scale = (scale,) * 3
    if parent:
        root.parent = parent
    return root


def light(kind, at, energy, col=(1, .8, .55), radius=.1, name="L", shadow=None):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = col[:3]
    if kind in ("POINT", "SPOT"):
        ld.shadow_soft_size = radius; ld.shadow_maximum_resolution = .02
    if kind == "AREA":
        ld.size = radius
    if shadow is not None:
        ld.use_shadow = shadow
    o = bpy.data.objects.new(name, ld); SC.collection.objects.link(o); o.location = at; return o


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); SC.collection.objects.link(o); o.location = loc
    if parent:
        o.parent = parent
    return o


def face_cam(o, cam):
    c = o.constraints.new("LOCKED_TRACK"); c.target = cam; c.track_axis = "TRACK_NEGATIVE_Y"; c.lock_axis = "LOCK_Z"


def card(name, path, w, h, px=.5, pz=.5, y=0.0, parent=None, loc=(0, 0, 0)):
    """tấm w×h trong mặt phẳng XZ (mặt quay về -Y), điểm neo (px, pz) theo tỉ lệ tấm (0,0 = góc dưới trái)"""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    co = [(-px * w, -pz * h), ((1 - px) * w, -pz * h), ((1 - px) * w, (1 - pz) * h), (-px * w, (1 - pz) * h)]
    f = bm.faces.new([bm.verts.new((x, y, z)) for x, z in co])
    for lp, u in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[uv].uv = u
    bm.to_mesh(me); bm.free()
    return obj(name, me, card_mat(path), loc, parent)


PJ = lambda n: os.path.join(PARTS, n + ".png")
PARTS_MAN = json.load(open(os.path.join(PARTS, "parts.json"), encoding="utf-8"))
_BLOB = None


def blob_mat():
    """bóng tròn mềm dưới chân — thay bóng đổ của đèn (rẻ, khung dựng nhanh gấp nhiều lần)"""
    global _BLOB
    if _BLOB:
        return _BLOB
    m = bpy.data.materials.new("blob"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    tc_ = N.new("ShaderNodeTexCoord"); ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = .5; mr.inputs["From Max"].default_value = .2
    mt = N.new("ShaderNodeMath"); mt.operation = "MULTIPLY"; mt.inputs[1].default_value = PLAN.get("blob", .8)
    L.new(tc_.outputs["Object"], ln.inputs[0]); L.new(ln.outputs["Value"], mr.inputs["Value"]); L.new(mr.outputs[0], mt.inputs[0])
    tr = N.new("ShaderNodeBsdfTransparent"); bl = N.new("ShaderNodeEmission"); bl.inputs["Color"].default_value = (0, 0, 0, 1)
    ms = N.new("ShaderNodeMixShader"); out = N.new("ShaderNodeOutputMaterial")
    L.new(mt.outputs[0], ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(bl.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs[0])
    m.surface_render_method = "DITHERED"; _BLOB = m
    return m


def pop(o, t0, t1=None, k=1.0):
    """hiện ra bằng cú bật (scale 0 → 1.15 → 1) lúc t0, thu lại lúc t1"""
    f0 = F0(t0)
    for f, s in ((max(0, f0 - 1), 0), (f0, .05), (f0 + 4, 1.15), (f0 + 7, 1)):
        o.scale = (s * k,) * 3; o.keyframe_insert("scale", frame=f)
    if t1 is not None and t1 < PLAN["dur"]:
        f1 = F0(t1)
        for f, s in ((f1 - 4, 1), (f1, 0)):
            o.scale = (s * k,) * 3; o.keyframe_insert("scale", frame=f)


# ---------------- nhân vật: trạng thái theo thời gian (Python thuần, dùng cả khi tính camera) ----------------
KEYS = {a["id"]: sorted(a["keys"], key=lambda k: k["t"]) for a in PLAN.get("actors", [])}
HOLD = ("eyes", "brows", "mouth", "arms", "swing", "talk", "walk", "run", "cheer", "pose")


def actor_state(aid, t):
    keys = KEYS[aid]; k0, k1 = keys[0], None
    for i, k in enumerate(keys):
        if k["t"] <= t:
            k0 = k; k1 = keys[i + 1] if i + 1 < len(keys) else None
    st = {"eyes": "open", "brows": "neutral", "mouth": "closed", "arms": [8, 8], "pose": "none"}
    for k in keys:                                    # thuộc tính giữ tới khi đổi
        if k["t"] <= t:
            st.update({x: k[x] for x in HOLD if x in k})
            if "at" in k:
                st["at"] = k["at"]
    st.setdefault("at", keys[0]["at"])
    p = Vector(st["at"])
    if k1 and "at" in k1 and (k1.get("move") or k1.get("walk") or k1.get("run")) and tuple(k1["at"]) != tuple(st["at"]):
        a = Vector(st["at"]); b = Vector(k1["at"]); u = (t - k0["t"]) / max(1e-3, k1["t"] - k0["t"])
        p = a.lerp(b, max(0, min(1, u))); st["moving"] = True
        if k1.get("run"):
            st["run"] = True
    st["pos"] = p
    return st


# ---------------- camera: shot viết theo cỡ cảnh → toạ độ ----------------
def set_bounds(s):
    k = s["kind"]; ox, oy = s["at"][0], s["at"][1]; d = SET_KINDS.get(k, {})
    if k == "room":
        w, dd, _ = s.get("size", d["size"]); return (ox - w / 2, ox + w / 2, oy - dd / 2 - 6, oy + dd / 2)
    if k in ("street", "mine_tunnel"):
        L_ = s.get("length", d.get("length", 40)); return (ox - 18, ox + 18, oy - 6, oy + L_ + 6)
    if k == "nature":
        sx, sy = s.get("size", d["size"]); return (ox - sx / 2, ox + sx / 2, oy - sy / 2, oy + sy / 2)
    return (ox - 20, ox + 20, oy - 15, oy + 25)


def set_at(p):
    for s in PLAN["sets"]:
        x0, x1, y0, y1 = set_bounds(s)
        if x0 <= p[0] <= x1 and y0 <= p[1] <= y1:
            return s
    return min(PLAN["sets"], key=lambda s: (Vector(s["at"][:2]) - Vector(p[:2])).length) if PLAN["sets"] else None


def resolve_shot(sh):
    """{frame: {actor|actors|at, size, angle, move, yaw, height}} → cam / cam_to / look / look_to / lens / fstop / focus"""
    fr = sh.get("frame")
    if not fr:                                         # shot viết toạ độ tay
        return dict(sh, cam_to=sh.get("cam_to", sh["cam"]), look_to=sh.get("look_to", sh["look"]))
    ids = fr.get("actors") or ([fr["actor"]] if fr.get("actor") else [])
    sz = SIZES[fr.get("size", "medium")]; lens = sh.get("lens", sz["lens"])

    def tgt(t):
        if ids:
            ps = [actor_state(a, t)["pos"] for a in ids]; c = sum(ps, Vector()) / len(ps)
            return c, max((abs(a.x - b.x) for a in ps for b in ps), default=0)
        return Vector(fr["at"]), 0
    ta, tb = sh["t0"], max(sh["t0"], sh["t1"] - .05)
    mv = fr.get("move", "static")
    c0, w0 = tgt(ta if mv == "follow" else (ta + tb) / 2); c1, w1 = tgt(tb) if mv == "follow" else (c0, w0)
    w = max(w0, w1, fr.get("span", 0))                 # span: bề ngang (m) cần lọt khung — nhân vật + bảng / đồ vật bên cạnh
    dist = max(sz["dist"], (w / 2 + .55) * lens / 10.125) * fr.get("dist_k", 1.0)   # khung dọc: nửa bề ngang ≈ d·10,125/lens
    yaw = math.radians(fr.get("yaw", 0)); zl = fr.get("z", sz["z"])
    ang = fr.get("angle", "front"); hk = max(.35, min(2.0, dist / 3))

    def pose(c, dist_, yaw_, lat=0.0, dz=0.0):
        dv = Vector((math.sin(yaw_), math.cos(yaw_), 0)); side = Vector((dv.y, -dv.x, 0))
        look = Vector((c.x, c.y, c.z + zl)) + side * lat
        cz = look.z + (ANGLES.get(ang, .12) * hk if ang != "low" else -(look.z - .45)) + dz
        cam = look - dv * dist_ + Vector((0, 0, cz - look.z))
        return cam, look
    a0, a1 = (dist, dist * .97)
    y0 = y1 = yaw; l0 = l1 = 0.0; z0 = z1 = 0.0
    if mv == "push":
        a0, a1 = dist * 1.32, dist * .92
    elif mv == "pull":
        a0, a1 = dist * .92, dist * 1.32
    elif mv in ("orbit_l", "orbit_r"):
        s_ = 1 if mv == "orbit_l" else -1; y0, y1 = yaw + s_ * math.radians(16), yaw - s_ * math.radians(16)
    elif mv in ("truck_l", "truck_r"):
        s_ = 1 if mv == "truck_l" else -1; l0, l1 = s_ * dist * .18, -s_ * dist * .18
    elif mv in ("crane_up", "crane_down"):
        s_ = 1 if mv == "crane_up" else -1; z0, z1 = -s_ * .5 * hk, s_ * .7 * hk
    elif mv == "follow":
        a0, a1 = dist, dist
    cam0, look0 = pose(c0, a0, y0, l0, z0); cam1, look1 = pose(c1, a1, y1, l1, z1)
    out = dict(sh); out.update(cam=list(cam0), cam_to=list(cam1), look=list(look0), look_to=list(look1), lens=lens,
                               fstop=sh.get("fstop", sz["fstop"]))
    if ids and "focus" not in sh:
        out["focus"] = ids[0]
    return out


def shot_env(sh):
    """điền ánh sáng mặc định theo bối cảnh + giờ: sky, world, sun, sun_col, tint, fill"""
    s = set_at(sh["look"]); kind = s["kind"] if s else "studio"
    tm = sh.get("sky") or (s or {}).get("time") or SET_KINDS.get(kind, {}).get("time", "day")
    indoor = kind in ("room", "studio", "mine_tunnel")
    if indoor and tm in ("day", "overcast"):
        tm = "indoor"                                           # trong nhà: trời chỉ còn hắt qua cửa sổ
    sky = SKIES.get(tm, SKIES["day"]); out = dict(sh); out["_sky"] = tm; out["_set"] = s["id"] if s else None
    if indoor:
        out.setdefault("sun", 0)                                # có trần / vách: mặt trời không chiếu vào
    for k in ("world", "sun", "sun_col", "tint", "fill"):
        out.setdefault(k, sky[k])
    if kind == "mine_tunnel":
        out.setdefault("tint", [1, .92, .8])
    return out


shots = [shot_env(resolve_shot(s)) for s in sorted(PLAN["shots"], key=lambda s: s["t0"])]


# ---------------- bối cảnh ----------------
def used(s):
    x0, x1, y0, y1 = set_bounds(s)
    return any(x0 - 5 <= q[0] <= x1 + 5 and y0 - 5 <= q[1] <= y1 + 5 for sh in shots for q in (sh["look"], sh["look_to"], sh["cam"]))


def used_span(s, pad=12):
    """đoạn trục y mà các shot nhìn tới — phần ngoài không bao giờ lên hình → không dựng"""
    x0, x1, y0, y1 = set_bounds(s); ys = []
    for sh in shots:
        pts = [sh["cam"], sh["cam_to"], sh["look"], sh["look_to"]]
        if any(x0 - 5 <= q[0] <= x1 + 5 and y0 - 5 <= q[1] <= y1 + 5 for q in pts):
            ys += [q[1] for q in pts]
    return (min(ys) - pad, max(ys) + pad) if ys else None


def TX(s, key):
    return s.get(key) or SET_KINDS[s["kind"]]["tex"].get(key)


def set_mine_tunnel(s):
    ox, oy, oz = s["at"]; Lg = s.get("length", 40); W = s.get("width", 4.2); Hh = s.get("height", 3.1)
    span = used_span(s)
    if span:                                            # cắt hầm còn đúng đoạn được quay, vẫn bịt kín hai đầu
        a, b = max(oy - 1, span[0]), min(oy + Lg, span[1])
        frames = [y for y in s.get("frames", [oy + 1.5 + i * 3.5 for i in range(int(Lg / 3.5))]) if a < y < b]
        s = dict(s, frames=frames, lanterns=[y for y in s.get("lanterns", []) if a < y < b])
        oy, Lg = a + 1, b - a
        print(f"BUDGET bối cảnh {s['id']}: dựng y {a:.1f}→{b:.1f} ({Lg:.0f} m), {len(s['lanterns'])} đèn lồng", flush=True)
    rock = pbr(TX(s, "wall"), 2.5, tint=(.92, .86, .78))
    floor = pbr(TX(s, "floor"), 2.0)
    wood = pbr(TX(s, "wood"), 1.2, box=True, tint=(.8, .7, .6))
    ground("mine_floor", ox - W, ox + W, oy - 1, oy + Lg, oz, floor)
    me = bpy.data.meshes.new("mine_wall"); bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    NA, step = 36, .35; NY = int(Lg / step) + 1; grid = []
    for j in range(NY):
        y = oy - 1 + j * step; row = []
        for i in range(NA + 1):
            a = -.12 + (math.pi + .24) * i / NA
            ca, sa = math.cos(a), math.sin(a)
            x = (W / 2) * math.copysign(abs(ca) ** .55, ca); z = Hh * max(-.08, sa) ** .7 if sa > 0 else -0.25
            p = Vector((x, y, z)); c = Vector((0, y, Hh * .35))
            n = noise.noise(Vector((x * .9, y * .9, z * .9))) * .32 + noise.noise(Vector((x * 2.7, y * 2.7, z * 2.7))) * .1
            d = (p - c); d.y = 0; d.normalize()
            q = p + d * n * (1 if z > .05 else .3)
            row.append(bm.verts.new((ox + q.x, q.y, oz + q.z)))
        grid.append(row)
    for j in range(NY - 1):
        for i in range(NA):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            for lp, (u, v) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uv].uv = (u * (math.pi * W * .55) / NA, v * step)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj("mine_wall", me, rock)
    for yc in (oy - 1.0, oy + Lg - .4):
        box(f"cap{yc}", (W + 1.5, .6, Hh + 1), (ox, yc, oz + (Hh + 1) / 2 - .3), pbr(TX(s, "wall"), 2.5, box=True, tint=(.7, .65, .6)))
    for k, y in enumerate(s.get("frames", [oy + 1.5 + i * 3.5 for i in range(int(Lg / 3.5))])):
        for sx in (-1, 1):
            box(f"post{k}{sx}", (.22, .22, Hh * .86), (ox + sx * (W / 2 - .45), y, oz + Hh * .43), wood, rot_z=(k * 7) % 5 - 2)
        box(f"beam{k}", (W - .5, .26, .24), (ox, y, oz + Hh * .86 + .1), wood)
    metal = plain("rail", (.32, .3, .28), .35, .9)
    for sx in (-.42, .42):
        box(f"rail{sx}", (.06, Lg, .07), (ox + sx, oy + Lg / 2 - 1, oz + .1), metal)
    for k in range(int(Lg / .8)):
        box(f"sleeper{k}", (1.25, .16, .07), (ox, oy - .6 + k * .8, oz + .035), wood)
    for k, y in enumerate(s.get("lanterns", [])):
        side = -1 if k % 2 else 1
        model("wooden_lantern_01", (ox + side * (W / 2 - .7), y - .25, oz + Hh * .86 - .38), rot=k * 40)
        light("POINT", (ox + side * (W / 2 - .7), y - .25, oz + Hh * .86 - .12), s.get("lamp_w", 220), name=f"lamp{k}",
              shadow=PLAN.get("lamp_shadow", False))


def set_mine_entrance(s):
    ox, oy, oz = s["at"]
    ground("out_ground", ox - 120, ox + 120, oy - 60, oy + 160, oz, pbr(TX(s, "floor"), 3.0))
    rockm = pbr(TX(s, "rock"), 4.0, box=True, tint=(1.0, .92, .8))
    me = bpy.data.meshes.new("hill"); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    for v in bm.verts:
        p = v.co.copy(); n = noise.noise(p * 1.7) * .18 + noise.noise(p * 4.1) * .06
        v.co = Vector((p.x * 14, p.y * 7, p.z * 6)) * (1 + n)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj("hill", me, rockm, (ox, oy + 11, oz - 1.2))
    wood = pbr(TX(s, "wood"), 1.2, box=True, tint=(.8, .7, .6))
    ex, ey = ox + s.get("door_x", 0), oy + 4.4
    box("door_dark", (2.2, .4, 2.6), (ex, ey + .25, oz + 1.3), plain("dark", (.01, .01, .01), 1))
    for sx in (-1, 1):
        box(f"dpost{sx}", (.26, .3, 2.9), (ex + sx * 1.25, ey, oz + 1.45), wood)
    box("dbeam", (3.0, .34, .3), (ex, ey, oz + 3.0), wood)
    for i, (dx, dy, sc_, r) in enumerate(s.get("boulders", [(-4.2, 3.2, 1.6, 30), (4.6, 2.6, 1.3, 120), (-6.5, 8, 2.6, 80), (3.2, -1.6, .7, 10)])):
        model("boulder_01", (ox + dx, oy + dy, oz), rot=r, scale=sc_)


def set_room(s):
    """phòng: sàn + vách sau + 2 vách bên (mở phía camera, -y) + cửa sổ phát sáng + đèn trần. at = tâm sàn."""
    ox, oy, oz = s["at"]; w, d, h = s.get("size", SET_KINDS["room"]["size"])
    night = s.get("time") == "night"
    ground("room_floor", ox - w / 2, ox + w / 2, oy - d / 2 - 4, oy + d / 2, oz, pbr(TX(s, "floor"), s.get("floor_tile", 1.6)))
    wm = pbr(TX(s, "wall"), 2.5, box=True, tint=tuple(s.get("wall_col", (.96, .9, .8))))
    box("wall_back", (w + .3, .15, h), (ox, oy + d / 2 + .075, oz + h / 2), wm)
    for sx in (-1, 1):
        if s.get("walls", "both") in ("both", "left" if sx < 0 else "right"):
            box(f"wall_side{sx}", (.15, d + 4, h), (ox + sx * (w / 2 + .075), oy - 2, oz + h / 2), wm)
    trim = plain("trim", tuple(s.get("trim_col", (.25, .2, .17))), .6)
    box("baseboard", (w, .04, .12), (ox, oy + d / 2 - .02, oz + .06), trim)
    if s.get("ceiling", True):
        box("ceiling", (w + .3, d + 4, .1), (ox, oy - 2, oz + h + .05), plain("ceil", (.5, .48, .45), .95))   # trần tối hơn vách: đèn trần không loá đỉnh khung
    for wi, wx in enumerate(s.get("windows", [-w * .25, w * .25])):     # cửa sổ trên vách sau: khung gỗ + kính phát sáng theo giờ
        gl = (.08, .1, .2) if night else (.82, .9, 1.0)
        box(f"win{wi}", (1.3, .04, 1.25), (ox + wx, oy + d / 2 - .01, oz + 1.65),
            plain(f"glass_{night}", gl, .2, 0, (gl, 1.2 if not night else .4)))
        for dx, dz, sx_, sz_ in ((0, .66, 1.45, .1), (0, -.66, 1.45, .1), (-.68, 0, .1, 1.42), (.68, 0, .1, 1.42), (0, 0, .06, 1.3)):
            box(f"wf{wi}{dx}{dz}", (sx_, .08, sz_), (ox + wx + dx, oy + d / 2 - .04, oz + 1.65 + dz), trim)
        if not night:
            L_ = light("AREA", (ox + wx, oy + d / 2 - .5, oz + 1.7), s.get("window_w", 120), (.9, .95, 1), 1.3, name=f"winlight{wi}", shadow=False)
            L_.rotation_euler = (math.radians(-90), 0, 0)
    lamp = light("SPOT", (ox, oy - .5, oz + h - .3), s.get("lamp_w", 380 if night else 180), (1, .85, .65), .5, name="room_lamp", shadow=False)
    lamp.data.spot_size = math.radians(130); lamp.data.spot_blend = .6       # đèn trần rọi xuống: sáng phòng, không loá trần
    light("POINT", (ox, oy + d / 2 - 1.2, oz + 1.8), s.get("bounce_w", 140 if night else 60), (1, .88, .72), 1.5, name="room_bounce", shadow=False)   # ánh hắt lên vách sau
    if s.get("rug"):
        box("rug", (s["rug"].get("w", 2.6), s["rug"].get("d", 1.8), .015), (ox + s["rug"].get("x", 0), oy + s["rug"].get("y", 0), oz + .008),
            plain("rug", tuple(s["rug"].get("col", (.6, .25, .2))), .95))
    return lamp


def set_street(s):
    """phố dọc trục y: đường nhựa giữa, vỉa hè, hai dãy nhà ống nhiều màu (cửa sổ, cửa hàng tầng trệt), cột đèn. at = đầu phố, tâm đường."""
    ox, oy, oz = s["at"]; L_ = s.get("length", 40); rw = s.get("road", 7.0); sw = 3.0; night = s.get("time") == "night"
    rnd = random.Random(s.get("seed", 3))
    ground("road", ox - rw / 2, ox + rw / 2, oy - 6, oy + L_ + 6, oz, pbr(TX(s, "road"), 4.0))
    box("lane", (.12, L_ + 12, .005), (ox, oy + L_ / 2, oz + .003), plain("lane", (.92, .9, .8), .7))
    walk = pbr(TX(s, "walk"), 1.5, box=True)
    pal = s.get("colors", [(.95, .82, .45), (.96, .9, .78), (.93, .7, .66), (.66, .8, .9), (.75, .86, .7), (.98, .96, .92), (.9, .62, .4)])
    glass = plain(f"swin_{night}", (.12, .14, .18) if not night else (1, .78, .45), .15, 0, ((1, .78, .45), 2.5) if night else None)
    shop = plain("shop_dark", (.05, .05, .06), .5)
    for side in (-1, 1):
        if s.get("side", "both") not in ("both", "left" if side < 0 else "right"):
            continue
        box(f"walk{side}", (sw, L_ + 12, .15), (ox + side * (rw / 2 + sw / 2), oy + L_ / 2, oz + .075), walk)
        y = oy - 6; bi = 0
        while y < oy + L_ + 6:
            bw = rnd.uniform(4.5, 8); hgt = rnd.choice([6.5, 9.5, 9.5, 12.5, 15.5]); col = tuple(pal[rnd.randrange(len(pal))]); dep = 8
            fx = ox + side * (rw / 2 + sw + dep / 2)
            box(f"bld{side}_{bi}", (dep, bw - .15, hgt), (fx, y + bw / 2, oz + hgt / 2), pbr(TX(s, "wall"), 3.0, box=True, tint=col))
            me = bpy.data.meshes.new("wins"); bm = bmesh.new(); face_x = ox + side * (rw / 2 + sw) - side * .02
            nf = int((hgt - 3.5) / 3); ncol = max(1, int(bw / 2.2))
            for fi in range(nf):
                for ci in range(ncol):
                    cy_ = y + (ci + .5) * bw / ncol; cz = oz + 4.6 + fi * 3
                    r = bmesh.ops.create_cube(bm, size=1)["verts"]
                    for v in r:
                        v.co = Vector((face_x + v.co.x * .06, cy_ + v.co.y * 1.1, cz + v.co.z * 1.4))
            bm.to_mesh(me); bm.free(); obj(f"wins{side}_{bi}", me, glass)
            box(f"shop{side}_{bi}", (.06, bw * .7, 2.4), (face_x, y + bw / 2, oz + 1.35), shop)
            aw = plain(f"awn{col}", tuple(min(1, c * .8) for c in col), .8)
            o = box(f"awn{side}_{bi}", (1.4, bw * .78, .08), (face_x - side * .7, y + bw / 2, oz + 2.8), aw); o.rotation_euler.y = side * math.radians(14)
            y += bw; bi += 1
        for k in range(int(L_ / 12) + 1):
            ly = oy + 2 + k * 12
            model("street_lamp_01", (ox + side * (rw / 2 + .4), ly, oz + .15), rot=90 if side > 0 else -90)
            if night:
                light("POINT", (ox + side * (rw / 2 + .2), ly, oz + 4.6), 300, (1, .8, .5), .3, name=f"slamp{side}{k}", shadow=False)


def set_nature(s):
    """thiên nhiên: nền + cây / bụi / đá / hoa rải ngẫu nhiên (có hạt giống), chừa lối trống "clear" [x0,x1,y0,y1] quanh nhân vật. at = tâm."""
    ox, oy, oz = s["at"]; sx, sy = s.get("size", SET_KINDS["nature"]["size"]); rnd = random.Random(s.get("seed", 5))
    ground("nat_ground", ox - sx / 2, ox + sx / 2, oy - sy / 2, oy + sy / 2, oz, pbr(TX(s, "ground"), s.get("ground_tile", 3.0)))
    cl = s.get("clear", [-3.5, 3.5, -sy / 2, 6])
    trees = s.get("trees", ["island_tree_01", "jacaranda_tree"]); shrubs = s.get("shrubs", ["shrub_01", "shrub_02", "shrub_04"])
    rocks = s.get("rocks", ["boulder_01"]); flowers = s.get("flowers", ["flower_gazania"])
    for group, n, sc_ in ((trees, s.get("n_trees", 12), (.8, 1.2)), (shrubs, s.get("n_shrubs", 18), (.8, 1.5)),
                          (rocks, s.get("n_rocks", 5), (.4, 1.1)), (flowers, s.get("n_flowers", 14), (1, 1.6))):
        for i in range(n if group else 0):
            for _ in range(30):
                x = rnd.uniform(-sx / 2 + 1, sx / 2 - 1); y = rnd.uniform(-sy / 2 + 1, sy / 2 - 1)
                if not (cl[0] <= x <= cl[1] and cl[2] <= y <= cl[3]):
                    break
            model(rnd.choice(group), (ox + x, oy + y, oz), rot=rnd.uniform(0, 360), scale=rnd.uniform(*sc_))


def set_studio(s):
    """phông cong một màu (cyclorama) + đèn chính / đèn viền mềm. at = tâm sàn"""
    ox, oy, oz = s["at"]; col = tuple(s.get("col", SET_KINDS["studio"]["col"]))
    me = bpy.data.meshes.new("cyc"); bm = bmesh.new(); prof = [(-10, 0)]
    R = 3.0
    for i in range(13):
        a = math.radians(-90 + i * 7.5); prof.append((4 + R * math.cos(a), R + R * math.sin(a)))
    prof.append((4 + R, 14))
    rows = [[bm.verts.new((ox + x, oy + y, oz + z)) for y, z in prof] for x in (-16, 16)]
    for j in range(len(prof) - 1):
        bm.faces.new((rows[0][j], rows[1][j], rows[1][j + 1], rows[0][j + 1]))
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj("cyc", me, plain(f"cyc{col}", col, .85))
    k = light("AREA", (ox - 4, oy - 5, oz + 6), s.get("key_w", 600), (1, .96, .9), 5, name="studio_key", shadow=False)
    k.rotation_euler = (math.radians(55), 0, math.radians(-35))
    r = light("AREA", (ox + 3, oy + 3, oz + 3.5), s.get("rim_w", 400), (1, .9, .8), 3, name="studio_rim", shadow=False)
    r.rotation_euler = (math.radians(-60), 0, math.radians(30))


SETS = {"mine_tunnel": set_mine_tunnel, "mine_entrance": set_mine_entrance, "outdoor": set_mine_entrance,
        "room": set_room, "street": set_street, "nature": set_nature, "studio": set_studio}


# ---------------- nhân vật 2D ----------------
class Actor:
    def __init__(self, a, cam):
        self.id = a["id"]; self.outfit = a["outfit"]
        s = a.get("scale", 1.0)
        self.root = empty(f"A_{self.id}"); self.root.scale = (s, s, s); face_cam(self.root, cam)
        R = self.root; self.parts = []
        hd = .62 / .9
        self.hips = empty(f"{self.id}_hips", (0, 0, 0), R)
        self.legs = []
        for sx in (-1, 1):
            pv = empty(f"{self.id}_hip{sx}", (sx * .075, 0, .64), self.hips)
            self.parts.append(card(f"{self.id}_leg{sx}", PJ("leg"), .17, .69, .5, 1.0, .012, pv)); self.legs.append(pv)
        self.body = empty(f"{self.id}_body", (0, 0, 0), self.hips)
        self.arms = []
        for sx in (-1, 1):
            pv = empty(f"{self.id}_sh{sx}", (sx * .19, 0, 1.06), self.body)
            self.parts.append(card(f"{self.id}_arm{sx}", PJ("arm"), .15, .58, .5, 1.0, .008, pv)); self.arms.append(pv)
        self.parts.append(card(f"{self.id}_torso", PJ(f"torso_{self.outfit}"), .56, .7, .5, .5, 0, self.body, (0, 0, .87)))
        self.headp = empty(f"{self.id}_head", (0, 0, 1.42), self.body)
        if os.path.exists(PJ(f"hairb_{self.outfit}")):
            self.parts.append(card(f"{self.id}_hairb", PJ(f"hairb_{self.outfit}"), hd, hd * 1.75, .5, .5714, -.002, self.headp))
        self.parts.append(card(f"{self.id}_headc", PJ("head"), hd, hd, .5, .5, -.006, self.headp))
        self.layers = {}
        for grp, names, y in (("eyes", PARTS_MAN["eyes"], -.009), ("brows", PARTS_MAN["brows"], -.010), ("mouth", PARTS_MAN["mouths"], -.009)):
            for n in names:
                o = card(f"{self.id}_{grp}_{n}", PJ(f"{grp}_{n}"), hd, hd, .5, .5, y, self.headp)
                self.layers[(grp, n)] = o; self.parts.append(o)
        for nm, y in (("facc", -.0085), ("hairf", -.0108)):
            if os.path.exists(PJ(f"{nm}_{self.outfit}")):
                self.parts.append(card(f"{self.id}_{nm}", PJ(f"{nm}_{self.outfit}"), hd, hd, .5, .5, y, self.headp))
        if os.path.exists(PJ(f"hat_{self.outfit}")):
            self.parts.append(card(f"{self.id}_hat", PJ(f"hat_{self.outfit}"), .86, .54, .5, .22, -.012, self.headp, (0, 0, .2)))
        self.hand_r = empty(f"{self.id}_hand_r", (0, -.02, -.52), self.arms[1])
        self.hand_l = empty(f"{self.id}_hand_l", (0, -.02, -.52), self.arms[0])
        bpy.ops.mesh.primitive_plane_add(size=1); sh = bpy.context.object; sh.name = f"{self.id}_blob"
        sh.scale = (.85, .4, 1); sh.location = (0, 0, PLAN.get("blob_z", .045)); sh.parent = R; sh.data.materials.append(blob_mat()); sh.visible_shadow = False

    def state(self, t):
        return actor_state(self.id, t)

    def anim(self, amp):
        last_vis = {}; seed = sum(map(ord, self.id)) % 7
        for f in range(NF):
            t = f / FPS; st = self.state(t); pose = st.get("pose", "none")
            moving = st.get("moving") or st.get("walk") or st.get("run")
            spd = 11 if st.get("run") else 7
            ph = t * spd
            bob = abs(math.sin(ph)) * (.07 if st.get("run") else .035) if moving else math.sin(t * 2.1 + seed) * .006
            if pose == "jump":
                bob = abs(math.sin(t * 6.5 + seed)) * .28
            elif pose == "dance":
                bob = abs(math.sin(t * 8 + seed)) * .08
            sit = pose == "sit"
            self.root.location = st["pos"] + Vector((0, 0, bob)); self.root.keyframe_insert("location", frame=f)
            self.hips.location = (math.sin(t * 55) * .018 if pose == "shake" else 0, 0, -.4 if sit else 0)
            self.hips.keyframe_insert("location", frame=f)
            self.body.rotation_euler.y = (math.sin(t * 8 + seed) * .12 if pose == "dance" else 0); self.body.keyframe_insert("rotation_euler", frame=f)
            for i, pv in enumerate(self.legs):
                pv.rotation_euler.y = (math.sin(ph + i * math.pi) * (.55 if st.get("run") else .38)) if moving else (
                    math.sin(t * 8 + i * math.pi) * .3 if pose == "dance" else 0)
                pv.scale.z = .42 if sit else 1                    # ngồi: nhìn chính diện thấy đùi ngắn lại
                pv.keyframe_insert("rotation_euler", frame=f); pv.keyframe_insert("scale", frame=f)
            al, ar = st["arms"]
            if st.get("swing"):
                ar = 40 + 110 * (.5 + .5 * math.sin(t * 6.5 + seed))
            if st.get("cheer") or pose == "cheer":
                al, ar = 150 + 12 * math.sin(t * 9), 150 + 12 * math.sin(t * 9 + 1.3)
            elif pose == "point":
                ar = 95
            elif pose == "wave":
                ar = 145 + 22 * math.sin(t * 11)
            elif pose == "shrug":
                al, ar = 58, 58
            elif pose == "think":
                ar = 150; al = 25
            elif pose == "hands_up":
                al, ar = 165, 165
            elif pose == "facepalm":
                ar = 168
            elif pose == "hold":
                ar = 55
            elif pose == "dance":
                al, ar = 120 + 40 * math.sin(t * 8), 120 + 40 * math.sin(t * 8 + math.pi)
            if moving and not (st.get("cheer") or pose in ("cheer", "point", "wave", "hold", "hands_up")):
                al += math.sin(ph) * (35 if st.get("run") else 18); ar += math.sin(ph + math.pi) * (35 if st.get("run") else 18)
            self.arms[0].rotation_euler.y = math.radians(al); self.arms[1].rotation_euler.y = -math.radians(ar)
            for pv in self.arms:
                pv.keyframe_insert("rotation_euler", frame=f)
            self.headp.rotation_euler.y = (math.radians(10) if pose == "think" else math.sin(t * 8) * .12 if pose == "dance" else 0)
            self.headp.keyframe_insert("rotation_euler", frame=f)
            eyes = st["eyes"]
            if eyes in ("open", "half", "wide") and ((f + seed * 11) % int(FPS * 3.3)) in (0, 1, 2) and f > 3:
                eyes = "closed"
            mouth = st["mouth"]
            if st.get("talk"):
                a = amp[f] if f < len(amp) else 0
                mouth = "open_l" if a > .55 else "open_s" if a > .2 else "closed"
            vis = {("eyes", eyes), ("brows", st["brows"]), ("mouth", mouth)}
            for key, o in self.layers.items():
                v = key in vis
                if last_vis.get(key) != v:
                    o.hide_render = not v; o.keyframe_insert("hide_render", frame=f)
                    o.hide_viewport = not v; o.keyframe_insert("hide_viewport", frame=f)
                    last_vis[key] = v


# ---------------- dựng ----------------
cam_d = bpy.data.cameras.new("cam"); CAM = bpy.data.objects.new("CAM", cam_d); SC.collection.objects.link(CAM); SC.camera = CAM
cam_d.dof.use_dof = True; cam_d.sensor_width = 36
TGT = empty("cam_target"); tc = CAM.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"

for s in PLAN["sets"]:
    if not used(s):
        print(f"BUDGET bối cảnh {s['id']}: không shot nào nhìn tới → bỏ", flush=True); continue
    SETS[s["kind"]](s)
STATIC = set(bpy.data.objects)                         # vật tĩnh của bối cảnh (để lọc theo từng shot)

actors = {a["id"]: Actor(a, CAM) for a in PLAN.get("actors", [])}
amp = PLAN.get("amp", [])
for A in actors.values():
    A.anim(amp)
DYN = set()                                            # vật có hoạt cảnh riêng → không lọc theo khung
SIGNS = []                                             # bảng chữ cần đọc đủ: (holder, tấm, prop)


def _place(p, o):
    """đặt đạo cụ: gắn tay / trên đầu nhân vật hoặc toạ độ cảnh"""
    at = p.get("attach")
    if at:
        A = actors[at["actor"]]; where = at.get("to", "hand")
        o.parent = A.hand_r if where == "hand" else A.hand_l if where == "hand_l" else A.headp if where == "head" else A.root
        o.location = at.get("off", (0, -.03, 0) if where in ("hand", "hand_l") else (0, -.02, .5) if where == "head" else (0, 0, 0))
        return True
    return False


for i, p in enumerate(PLAN.get("props", [])):
    before = set(bpy.data.objects); o = None
    if "model" in p:
        o = model(p["model"], p.get("at", (0, 0, 0)), p.get("rot", 0), p.get("scale", 1.0))
        if _place(p, o):
            o.rotation_euler = tuple(math.radians(a) for a in p["attach"].get("rot", (180, 0, 0)))
    elif "box" in p or "cyl" in p:
        o = (box(f"pbox{i}", p["box"], p.get("at", (0, 0, 0)), mat_of(p), p.get("rot", 0)) if "box" in p else
             cyl(f"pcyl{i}", p["cyl"][0], p["cyl"][1], p.get("at", (0, 0, 0)), mat_of(p)))
        _place(p, o)
    elif "icon" in p or "sign" in p:
        nm = f"icon_{p['icon']}" if "icon" in p else f"sign_{p['sign']}"
        hgt = p.get("size", .45 if "icon" in p else .55)
        if "sign" in p:
            sw_, sh_ = PARTS_MAN.get("signs", {}).get(p["sign"], (400, 160)); wid = hgt * sw_ / sh_
        else:
            wid = hgt
        holder = empty(f"pc{i}", p.get("at", (0, 0, 0)))
        c = card(f"pcard{i}", PJ(nm), wid, hgt, .5, 0 if p.get("ground", "attach" not in p) else .5, 0, holder); c.visible_shadow = p.get("shadow", False)
        if p.get("face_cam", True):
            face_cam(holder, CAM)
        else:
            holder.rotation_euler.z = math.radians(p.get("rot", 0))
        _place(p, holder); o = holder
        if "sign" in p and p.get("keep", True):
            SIGNS.append((holder, c, p)); DYN |= {holder, c}
    if p.get("light"):
        L_ = p["light"]; base = p.get("at", (0, 0, 0))
        light(L_.get("kind", "POINT"), [a + b for a, b in zip(base, L_.get("off", [0, 0, .3]))], L_.get("w", 40), tuple(L_.get("col", (1, .8, .55))),
              shadow=False)
    if o is not None and (p.get("show") or p.get("attach") or p.get("bob") or p.get("spin")):
        DYN |= set(bpy.data.objects) - before
        if p.get("show"):
            t0, t1 = p["show"][0], (p["show"][1] if len(p["show"]) > 1 else None); pop(o, t0, t1, o.scale[0])
        if p.get("bob") or p.get("spin"):
            base = o.location.copy()
            for f in range(0, NF, 2):
                t = f / FPS
                o.location = base + Vector((0, 0, math.sin(t * 3 + i) * p.get("bob", 0))); o.keyframe_insert("location", frame=f)
                if p.get("spin"):
                    o.rotation_euler.z = math.radians(p["spin"] * t); o.keyframe_insert("rotation_euler", index=2, frame=f)

for i, e in enumerate(PLAN.get("emotes", [])):         # biểu tượng cảm xúc nảy trên đầu nhân vật
    A = actors[e["actor"]]; hol = empty(f"emote{i}", (e.get("x", .34), -.03, e.get("z", 2.02)), A.root)
    c = card(f"emotec{i}", PJ(f"icon_{e['icon']}"), e.get("size", .34), e.get("size", .34), .5, .5, 0, hol); c.visible_shadow = False
    pop(hol, e["t0"], e.get("t1", e["t0"] + 1.6))
    DYN |= {hol, c}


def _rides_actor(o):
    while o:
        if o.name.startswith("A_") or any(o.name.startswith(a + "_") for a in actors):
            return True
        o = o.parent
    return False


STATIC |= {o for o in bpy.data.objects if o not in STATIC and o not in DYN and not _rides_actor(o)}

# lồng chim + chim hoàng yến (đạo cụ riêng của phim mẫu — vẫn dùng được: "cage")
cg = PLAN.get("cage")
if cg:
    CG = empty("cage")
    brass = plain("brass", (.78, .58, .26), .3, 1.0)
    cyl("cage_base", .2, .05, (0, 0, .025), brass).parent = CG
    for i in range(14):
        a = i / 14 * math.tau
        b = cyl(f"bar{i}", .007, .42, (math.cos(a) * .19, math.sin(a) * .19, .26), brass); b.parent = CG
    for z in (.2, .47):
        tor = bpy.data.meshes.new("ring"); bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=False, segments=24, radius=.19); bm.to_mesh(tor); bm.free()
        ro = obj("ring", tor, brass, (0, 0, z), CG)
        ro.modifiers.new("sk", "SKIN")
        for v in ro.data.skin_vertices[0].data:
            v.radius = (.008, .008)
    dome = cyl("cage_top", .05, .06, (0, 0, .5), brass); dome.parent = CG
    perch = cyl("perch", .008, .34, (0, 0, .16), plain("perchw", (.45, .3, .15), .7), rot=(0, 90, 0)); perch.parent = CG
    BIRD = empty("bird", (0, 0, .17), CG); face_cam(BIRD, CAM)
    birds = {s_: card(f"canary_{s_}", PJ(f"canary_{s_}"), .26, .26, .48, .18, 0, BIRD) for s_ in ("sit", "sing", "faint")}
    keys = sorted(cg["keys"], key=lambda k: k["t"]); last = {}
    for f in range(NF):
        t = f / FPS; k = keys[0]
        for kk in keys:
            if kk["t"] <= t:
                k = kk
        if "attach" in k:
            A = actors[k["attach"]["actor"]]; st = A.state(t)
            pos = st["pos"] + Vector(k["attach"].get("off", (.42, -.05, .55)))
            if st.get("moving") or st.get("run") or st.get("walk"):
                pos.z += abs(math.sin(t * (11 if st.get("run") else 7))) * .05
        else:
            pos = Vector(k["at"])
        CG.location = pos; CG.keyframe_insert("location", frame=f)
        state = k.get("state", "sit")
        if state == "sit" and k.get("sing_t"):
            state = "sing" if int(t * 6) % 2 else "sit"
        fall = k.get("fall"); ang = 0.0
        if fall:
            u = max(0.0, min(1.0, (t - fall) / .5)); ang = -78 * (u * u)
            if t >= fall:
                state = "faint"
        BIRD.location.z = .17 - .12 * (min(1.0, max(0.0, (t - fall) / .4)) if fall else 0); BIRD.keyframe_insert("location", frame=f)
        for s_, o in birds.items():
            o.rotation_euler.y = math.radians(-ang); o.keyframe_insert("rotation_euler", frame=f)
            v = s_ == state
            if last.get(s_) != v:
                o.hide_render = not v; o.keyframe_insert("hide_render", frame=f); last[s_] = v

# hiệu ứng
for fi, fx in enumerate(PLAN.get("fx", [])):
    if fx["kind"] in ("gas", "cloud", "smoke"):
        col = tuple(fx.get("col", (.45, .85, .3) if fx["kind"] == "gas" else (.85, .85, .88)))
        m = bpy.data.materials.new(f"cloud{fi}"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
        tc_ = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 1.4; nz.inputs["Detail"].default_value = 3
        L.new(tc_.outputs["Object"], nz.inputs["Vector"])
        dr = nz.inputs["W"].driver_add("default_value").driver; dr.type = "SCRIPTED"; dr.expression = "frame/60"
        cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = .45; cr.color_ramp.elements[1].position = .8
        L.new(nz.outputs["Fac"], cr.inputs[0])
        sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc_.outputs["Generated"], sep.inputs[0])
        grd = N.new("ShaderNodeMapRange"); grd.inputs["From Min"].default_value = 1; grd.inputs["From Max"].default_value = .2; L.new(sep.outputs["Z"], grd.inputs["Value"])
        mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; L.new(cr.outputs["Color"], mul.inputs[0]); L.new(grd.outputs[0], mul.inputs[1])
        k_ = N.new("ShaderNodeMath"); k_.operation = "MULTIPLY"; k_.inputs[1].default_value = fx.get("density", .55); L.new(mul.outputs[0], k_.inputs[0])
        em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*col, 1); em.inputs["Strength"].default_value = .9
        tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader"); L.new(k_.outputs[0], ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
        out = N.new("ShaderNodeOutputMaterial"); L.new(ms.outputs[0], out.inputs[0]); m.surface_render_method = "BLENDED"
        x, y, z = fx["at"]; sx, sy = fx.get("size", (4, 8)); nl = fx.get("layers", 6)
        for i in range(nl):
            yy = y + i * sy / nl
            me = bpy.data.meshes.new("gasq"); bm = bmesh.new()
            gh = fx.get("height", 1.6); vs = [bm.verts.new(v) for v in ((-sx / 2, 0, 0), (sx / 2, 0, 0), (sx / 2, 0, gh), (-sx / 2, 0, gh))]; bm.faces.new(vs); bm.to_mesh(me); bm.free()
            g = obj(f"gas{fi}_{i}", me, m, (x + math.sin(i) * .3, yy, z)); g.visible_shadow = False
            if fx.get("show"):
                pop(g, fx["show"][0], fx["show"][1] if len(fx["show"]) > 1 else None); DYN.add(g)
    elif fx["kind"] == "notes":
        x, y, z = fx["at"]
        for i in range(fx.get("n", 4)):
            o = card(f"note{fi}_{i}", PJ("note"), .16, .16, .5, .5, 0, None, (x, y, z)); face_cam(o, CAM); o.visible_shadow = False
            for f in range(NF):
                t = f / FPS; t0 = fx["t0"] + i * .45; u = ((t - t0) % 1.8) / 1.8 if fx["t0"] <= t <= fx["t1"] and t >= t0 else -1
                o.location = (x + math.sin(u * 6 + i) * .08 + i * .05, y, z + (u if u >= 0 else 0) * .55)
                o.color = (1, 1, 1, (math.sin(u * math.pi) if u >= 0 else 0))
                o.keyframe_insert("location", frame=f); o.keyframe_insert("color", frame=f)

# ---------------- trời, đèn, camera theo shot ----------------
world = bpy.data.worlds.new("world"); SC.world = world; world.use_nodes = True
WT = world.node_tree; WN = WT.nodes; WN.remove(WN["Background"])
sky_ids = list(dict.fromkeys(s["_sky"] for s in shots)); bgs = {}
for k in sky_ids:
    bg = WN.new("ShaderNodeBackground"); sk = SKIES[k]
    if sk.get("hdri") and os.path.exists(os.path.join(ASSETS, "hdri", sk["hdri"] + ".hdr")):
        env = WN.new("ShaderNodeTexEnvironment"); env.image = img(os.path.join(ASSETS, "hdri", sk["hdri"] + ".hdr")); WT.links.new(env.outputs[0], bg.inputs[0])
    else:
        bg.inputs[0].default_value = (*sk.get("bg", (.4, .5, .7)), 1)
    bgs[k] = bg
acc = bgs[sky_ids[0]]; mixes = {}
for k in sky_ids[1:]:
    mx = WN.new("ShaderNodeMixShader"); WT.links.new(acc.outputs[0], mx.inputs[1]); WT.links.new(bgs[k].outputs[0], mx.inputs[2]); mixes[k] = mx; acc = mx
WT.links.new(acc.outputs[0], WN["World Output"].inputs[0])

SUN = light("SUN", (0, 0, 50), 0, col=(1, .95, .86), name="sun"); SUN.data.angle = math.radians(2)
FILL = light("POINT", (0, 0, 0), 0, col=(1, .86, .7), radius=1.5, name="fill", shadow=False)
FILL.parent = CAM; FILL.location = (0, .9, .3)                 # trên camera (trục y của camera = hướng lên khung hình) → không loá sàn khi máy thấp
ELEV = {"day": 48, "overcast": 60, "dusk": 11, "night": 35, "indoor": 45}
ease = lambda u: u * u * (3 - 2 * u)
tinted = [o for A in actors.values() for o in A.parts] + [o for o in bpy.data.objects if o.name.startswith("canary_")]
cur = None
for f in range(NF):
    t = f / FPS; s = shots[0]
    for ss in shots:
        if ss["t0"] <= t:
            s = ss
    u = ease(max(0, min(1, (t - s["t0"]) / max(1e-3, s["t1"] - s["t0"]))))
    cp = Vector(s["cam"]).lerp(Vector(s.get("cam_to", s["cam"])), u)
    lk = Vector(s["look"]).lerp(Vector(s.get("look_to", s["look"])), u)
    CAM.location = cp; CAM.keyframe_insert("location", frame=f)
    TGT.location = lk; TGT.keyframe_insert("location", frame=f)
    cam_d.lens = s.get("lens", 30); cam_d.keyframe_insert("lens", frame=f)
    fo = s.get("focus")
    fp = actors[fo].state(t)["pos"] + Vector((0, 0, 1.3)) if isinstance(fo, str) and fo in actors else Vector(fo) if isinstance(fo, list) else lk
    cam_d.dof.focus_distance = max(.3, (fp - cp).length); cam_d.dof.keyframe_insert("focus_distance", frame=f)
    cam_d.dof.aperture_fstop = s.get("fstop", 2.8); cam_d.dof.keyframe_insert("aperture_fstop", frame=f)
    if s is not cur:                                   # ánh sáng / trời đổi theo shot (khoá hằng)
        cur = s
        for k, bg in bgs.items():
            bg.inputs[1].default_value = s["world"]; bg.inputs[1].keyframe_insert("default_value", frame=f)
        for k, mx in mixes.items():
            mx.inputs[0].default_value = 1.0 if k == s["_sky"] else 0.0; mx.inputs[0].keyframe_insert("default_value", frame=f)
        SUN.data.energy = s["sun"]; SUN.data.keyframe_insert("energy", frame=f)
        SUN.data.color = s["sun_col"][:3]; SUN.data.keyframe_insert("color", frame=f)
        SUN.rotation_euler = (math.radians(90 - ELEV.get(s["_sky"], 45)), 0, math.radians(s.get("sun_az", PLAN.get("sun_az", 150))))
        SUN.keyframe_insert("rotation_euler", frame=f)
        FILL.data.energy = s["fill"]; FILL.data.keyframe_insert("energy", frame=f)
        for o in tinted:
            o.color = (*s["tint"][:3], o.color[3])
            for ix in range(3):
                o.keyframe_insert("color", index=ix, frame=f)

for o in list(bpy.data.objects):
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            if fc.data_path.startswith("hide") or (fc.data_path == "color" and not o.name.startswith("note")) or (o is SUN and fc.data_path == "rotation_euler"):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
for d in (cam_d, SUN.data, FILL.data, WT):
    if d.animation_data and d.animation_data.action:
        for fc in d.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT" if ("energy" in fc.data_path or "default_value" in fc.data_path or "color" in fc.data_path) else "LINEAR"

# ---------------- bảng chữ luôn đọc đủ ----------------
# Camera 3D di chuyển nên bảng đặt cố định dễ tràn mép, lọt xuống vùng phụ đề hay bị vật che. Mỗi khung: chiếu bảng lên màn hình;
# nếu tràn → thu nhỏ cho vừa vùng an toàn rồi dời vào trong; nếu tia từ camera tới bảng vướng vật → kéo bảng lại gần camera
# (giữ nguyên cỡ trên màn hình). Chỉ áp khi bảng thuộc bối cảnh shot đang quay. Plan tắt riêng từng bảng bằng "keep": false.
def _shot_at(t):
    s = shots[0]
    for ss in shots:
        if ss["t0"] <= t:
            s = ss
    return s


def _fit_signs():
    if not SIGNS:
        return
    RW, RH = SC.render.resolution_x, SC.render.resolution_y
    SAFE = dict({"x": .05, "top": .06, "bottom": .64, "min_h": .05}, **PLAN.get("sign_safe", {}))   # phụ đề nằm ~.68–.76 chiều cao
    own = {o.name for h, c, p in SIGNS for o in (h, c)}
    home = {}                                                  # bối cảnh của bảng (tính sau frame_set — trước đó matrix_world chưa cập nhật)
    track = {id(h): [] for h, c, p in SIGNS}
    stats = {id(h): [0, 0, 0] for h, c, p in SIGNS}           # số khung: dời/thu, kéo gần, tổng hiện
    dg = bpy.context.evaluated_depsgraph_get()

    def blocked(o_, P):
        d_ = P - o_; L_ = d_.length; d_.normalize(); org = o_.copy(); far = L_
        for _ in range(6):
            hit, loc, nor, idx, ob, mx = SC.ray_cast(dg, org, d_, distance=far)
            if not hit:
                return None
            if ob.name not in own and not ob.hide_render:
                return (loc - o_).length
            far -= (loc - org).length + 1e-3; org = loc + d_ * 1e-3
            if far <= 0:
                return None
        return None

    for f in range(NF):
        SC.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); t = f / FPS; sh = _shot_at(t)
        M = CAM.matrix_world.inverted(); C0 = CAM.matrix_world.translation.copy()
        sw = cam_d.sensor_width / 2 / cam_d.lens
        tx, ty = (sw, sw * RH / RW) if RW >= RH else (sw * RW / RH, sw)
        for h, c, p in SIGNS:
            Hw = h.matrix_world.translation.copy(); ws = h.matrix_world.to_scale()[0]
            rec = (Hw, ws)
            hs = home.setdefault(id(h), set_at(list(Hw)))
            if ws < 1e-3 or not hs or hs["id"] != sh["_set"]:
                track[id(h)].append(rec); continue
            cs = [M @ (c.matrix_world @ v.co) for v in c.data.vertices]
            if min(-q.z for q in cs) < .15:
                track[id(h)].append(rec); continue
            us = [.5 + q.x / (-q.z * 2 * tx) for q in cs]; vs = [.5 - q.y / (-q.z * 2 * ty) for q in cs]
            u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
            stats[id(h)][2] += 1
            Cw = sum((c.matrix_world @ v.co for v in c.data.vertices), Vector()) / len(c.data.vertices)
            qc = M @ Cw; d = -qc.z
            W_, H_ = u1 - u0, v1 - v0
            k = max(1.0, SAFE["min_h"] / max(H_, 1e-6))           # nhỏ quá (cảnh rộng) → phóng tới cỡ đọc được
            k = min(k, (1 - 2 * SAFE["x"]) / max(W_, 1e-6), (SAFE["bottom"] - SAFE["top"]) / max(H_, 1e-6))
            uc, vc = (u0 + u1) / 2, (v0 + v1) / 2; w2, h2 = W_ * k / 2, H_ * k / 2
            uc2 = min(max(uc, SAFE["x"] + w2), 1 - SAFE["x"] - w2); vc2 = min(max(vc, SAFE["top"] + h2), SAFE["bottom"] - h2)
            moved = abs(k - 1) > 1e-3 or abs(uc2 - uc) > 1e-4 or abs(vc2 - vc) > 1e-4
            d2 = d
            for _ in range(3):                         # vật che → kéo bảng về phía camera (cỡ trên màn hình giữ nguyên)
                r = k * d2 / d
                Cn = CAM.matrix_world @ Vector(((uc2 - .5) * 2 * tx * d2, (.5 - vc2) * 2 * ty * d2, -d2))
                pts = [Cn + (CAM.matrix_world.to_3x3() @ Vector(((u - uc) * 2 * tx * d2 * k, (vc - v) * 2 * ty * d2 * k, 0)))
                       for u in (u0 + (u1 - u0) * a for a in (.03, .25, .5, .75, .97)) for v in (v0 + (v1 - v0) * b for b in (.1, .5, .9))]
                hits = [(blocked(C0, P_), (P_ - C0).length) for P_ in pts]
                hits = [hd / pl for hd, pl in hits if hd is not None and hd < pl - .03]
                if not hits:
                    break
                d2 = max(.8, d * .35, d2 * min(hits) * .9)
                if d2 <= max(.8, d * .35) + 1e-6:
                    break
            if d2 < d - 1e-3:
                stats[id(h)][1] += 1
            if moved:
                stats[id(h)][0] += 1
            if not moved and d2 >= d - 1e-3:
                track[id(h)].append(rec); continue
            r = k * d2 / d
            Cn = CAM.matrix_world @ Vector(((uc2 - .5) * 2 * tx * d2, (.5 - vc2) * 2 * ty * d2, -d2))
            track[id(h)].append((Cn + (Hw - Cw) * r, ws * r))
    for h, c, p in SIGNS:
        st = stats[id(h)]
        if not st[0] and not st[1]:
            continue
        mw = h.matrix_world.copy(); h.parent = None; h.matrix_world = mw
        if h.animation_data and h.animation_data.action:
            for fc in list(h.animation_data.action.fcurves):
                if fc.data_path in ("location", "scale"):
                    h.animation_data.action.fcurves.remove(fc)
        for f, (P_, s_) in enumerate(track[id(h)]):
            h.location = P_; h.keyframe_insert("location", frame=f)
            h.scale = (s_,) * 3; h.keyframe_insert("scale", frame=f)
        print(f"SIGNFIT {p['sign']}: {st[2]} khung hiện, {st[0]} khung dời/thu vào vùng an toàn, {st[1]} khung kéo ra trước vật che", flush=True)


_fit_signs()

# ---------------- tiết kiệm theo từng shot ----------------
# Mỗi shot chỉ bật cái cần: vật nằm trong khung (thêm lề), đèn thật sự chiếu tới chỗ camera đang nhìn (tối đa max_lights),
# mặt trời / đèn phụ tắt hẳn khi shot không dùng. Không cần thì không tính → khung dựng nhanh hơn, hình không đổi.
def _in_view(o, M, tx, ty, far=90):
    cs = [M @ (o.matrix_world @ Vector(c)) for c in o.bound_box]
    d = [-c.z for c in cs]
    if max(d) < .05 or min(d) > far:
        return False
    dm = max(d); xs = [c.x for c in cs]; ys = [c.y for c in cs]
    return min(xs) <= dm * tx and max(xs) >= -dm * tx and min(ys) <= dm * ty and max(ys) >= -dm * ty


def _light_score(L_, pts):
    d = min((L_.matrix_world.translation - q).length for q in pts)
    return L_.data.energy / max(.5, d) ** 2


if PLAN.get("budget", True):
    RW, RH = SC.render.resolution_x, SC.render.resolution_y
    statics = [o for o in STATIC if o.type in ("MESH", "LIGHT") and o.name in bpy.data.objects]
    for si, sh in enumerate(shots):
        f0 = F0(sh["t0"]); f1 = min(NF - 1, max(f0, F0(sh["t1"]) - 1))
        fr = sorted({f0, (f0 + f1) // 2, f1}); seen, pts = set(), []
        for f in fr:
            SC.frame_set(f); M = CAM.matrix_world.inverted()
            sw = cam_d.sensor_width / 2 / cam_d.lens * 1.25       # lề 25% cho vật vừa ló vào khung
            tx, ty = (sw, sw * RH / RW) if RW >= RH else (sw * RW / RH, sw)
            pts += [CAM.matrix_world.translation.copy(), TGT.matrix_world.translation.copy()]
            seen |= {o for o in statics if o.type == "MESH" and _in_view(o, M, tx, ty)}
        lamps = [o for o in statics if o.type == "LIGHT"]
        sc_ = sorted(((_light_score(L_, pts), L_) for L_ in lamps), key=lambda x: -x[0])
        top = sc_[0][0] if sc_ else 0
        keep = {L_ for v, L_ in sc_[:PLAN.get("max_lights", 4)] if v >= max(top * PLAN.get("light_cut", .08), PLAN.get("light_min", 1.0))}
        on = seen | keep
        for o in statics:
            o.hide_render = o not in on; o.keyframe_insert("hide_render", frame=f0)
        SUN.hide_render = not sh["sun"]; SUN.keyframe_insert("hide_render", frame=f0)
        FILL.hide_render = not sh["fill"]; FILL.keyframe_insert("hide_render", frame=f0)
        print(f"BUDGET shot {si + 1} {sh['t0']:.2f}–{sh['t1']:.2f}s [{sh['_set']}, {sh['_sky']}]: {len(seen)}/{sum(o.type == 'MESH' for o in statics)} vật, "
              f"{len(keep)}/{len(lamps)} đèn, mặt trời {'bật' if sh['sun'] else 'tắt'}", flush=True)
    for o in statics + [SUN, FILL]:
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                if fc.data_path.startswith("hide"):
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"

# ---------------- xuất ----------------
OUT = PLAN["out_dir"]; os.makedirs(OUT, exist_ok=True)
opts = dict(zip(argv[1::2], argv[2::2]))
if "--blend" in argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "scene.blend"))
if "--stills" in opts:
    for ts in opts["--stills"].split(","):
        f = min(NF - 1, T(float(ts))); SC.frame_set(f); t0 = time.time()
        SC.render.filepath = os.path.join(OUT, f"still_{float(ts):06.2f}.jpg"); bpy.ops.render.render(write_still=True)
        print("STILL", SC.render.filepath, f"{time.time() - t0:.1f}s", flush=True)
else:
    a, b = (opts.get("--frames") or f"0-{NF - 1}").split("-")
    SC.frame_start, SC.frame_end = int(a), int(b)
    SC.render.filepath = os.path.join(OUT, "f_")
    bpy.ops.render.render(animation=True)
    print("DONE", flush=True)
