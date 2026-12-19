"""THE JESTER ARCHIVE — 3D chrome Jester (candidate v2: three extensions), built from scratch by script.

    blender -b -P brand/jester3d/build_jester.py -- [preview|final] [out_prefix]

Base: Poly Haven "Marble Bust 01" (CC0, Rico Cilliers) and HDRI "Monochrome Studio 02" (CC0, Grzegorz Wronkowski),
downloaded once to brand/jester3d/base/. Its head is turned
and tilted: it is straightened, made exactly symmetrical, stretched into a mask-like face and given deep eye voids.
Everything else is built here: chrome cowl with a widow's-peak opening, three curved extensions with small bells,
gold piping and collars, engraved rinceau with card suits (make_engraving.py), gunmetal shoulders, black studio.
Saves brand/jester3d/jester3d.blend and renders <out_prefix>_916.png (1080x1920) [+ _sq.png in final].
"""
import math
import sys
import urllib.request
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import interpolate_bezier

HERE = Path(__file__).resolve().parent
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = ARGS[0] if ARGS else "preview"
OUT = Path(ARGS[1]) if len(ARGS) > 1 else HERE / "renders" / MODE

BASE = HERE / "base"
PH = "https://dl.polyhaven.org/file/ph-assets/Models"
FILES = {"marble_bust_01_1k.gltf": f"{PH}/gltf/1k/marble_bust_01/marble_bust_01_1k.gltf",
         "marble_bust_01.bin": f"{PH}/gltf/8k/marble_bust_01/marble_bust_01.bin",
         "monochrome_studio_02_2k.hdr": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/monochrome_studio_02_2k.hdr"}

# head straightening, fitted by mirror symmetry on the face (2.4 mm rms residual)
PIVOT = Vector((-0.015, -0.041, 0.30))
YAW, ROLL, X0 = math.radians(9.56), math.radians(-5.32), -0.0065
STRETCH = (0.93, 1.0, 1.07)  # narrower, longer: a mask, not a portrait


# ---------------------------------------------------------------- helpers
def fetch_base():
    BASE.mkdir(exist_ok=True)
    for name, url in FILES.items():
        if not (BASE / name).exists():
            urllib.request.urlretrieve(url, BASE / name)


def link(ob, coll="COL_Jester"):
    c = bpy.data.collections.get(coll) or bpy.data.collections.new(coll)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    c.objects.link(ob)
    return ob


def mesh_obj(name, bm, mat=None, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    if mat:
        me.materials.append(mat)
    return link(ob)


def bake(ob):
    """Apply all modifiers (no operator context needed)."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)


def verts_np(me):
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def set_verts(me, v):
    me.vertices.foreach_set("co", v.ravel())
    me.update()


def edges_np(me):
    e = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", e)
    return e.reshape(-1, 2)


def relax(v, edges, w, iters, lam=0.5):
    """Uniform Laplacian smoothing, per-vertex strength w (0..1); a negative lam is the Taubin inflate step."""
    deg = np.maximum(np.bincount(edges.ravel(), minlength=len(v)), 1)[:, None]
    k = (lam * np.asarray(w, dtype=float))[:, None]
    for _ in range(iters):
        acc = np.zeros_like(v)
        np.add.at(acc, edges[:, 0], v[edges[:, 1]])
        np.add.at(acc, edges[:, 1], v[edges[:, 0]])
        v = v + k * (acc / deg - v)
    return v


def taubin(v, edges, w, pairs):
    for _ in range(pairs):
        v = relax(relax(v, edges, w, 1, 0.5), edges, w, 1, -0.53)
    return v


def push_clear(v, bvh, clear, reach=0.04):
    """Move every vertex to at least `clear` outside the surface in bvh."""
    for i, p in enumerate(v):
        loc, nrm, _, _ = bvh.find_nearest(Vector(p), reach)
        if loc is not None:
            sd = (Vector(p) - loc).dot(nrm)
            if sd < clear:
                v[i] = p + np.array(nrm) * (clear - sd)
    return v


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def look_at(ob, target, track="-Z", up="Y"):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat(track, up).to_euler()


# ---------------------------------------------------------------- materials
def principled(name, color, metal, rough, **extra):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    for k, v in extra.items():
        b.inputs[k].default_value = v
    return m


def node(nt, kind, loc=(0, 0), **props):
    n = nt.nodes.new(kind)
    n.location = loc
    for k, v in props.items():
        setattr(n, k, v)
    return n


def math_node(nt, op, a, b=None, loc=(0, 0)):
    n = node(nt, "ShaderNodeMath", loc, operation=op)
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            nt.links.new(x, n.inputs[i])
    return n.outputs[0]


def rough_variation(m, lo, hi, scale=6.0):
    """Subtle variation of reflectivity (liquid metal, never a flat mirror)."""
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    noise = node(nt, "ShaderNodeTexNoise", (-600, -200))
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 3
    mr = node(nt, "ShaderNodeMapRange", (-350, -200))
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = lo, hi
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])


def engraved(m, strength=0.35, scale=9.0):
    """Rinceau + card suits as a fine engraved bump, box-projected (no UVs needed)."""
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = node(nt, "ShaderNodeTexCoord", (-1100, 200))
    mp = node(nt, "ShaderNodeMapping", (-900, 200))
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    img = node(nt, "ShaderNodeTexImage", (-700, 200), projection="BOX", projection_blend=0.25)
    img.image = bpy.data.images.load(str(HERE / "engraving.png"), check_existing=True)
    img.image.colorspace_settings.name = "Non-Color"
    bump = node(nt, "ShaderNodeBump", (-350, 200))
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], img.inputs["Vector"])
    nt.links.new(img.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])


def face_material(chrome, gold_col, eyes):
    """Chrome face whose eye recesses fall to pitch black, outlined by a thin aged-gold line (object space)."""
    m = chrome.copy()
    m.name = "MAT_FaceChrome"
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    out = nt.nodes["Material Output"]
    tc = node(nt, "ShaderNodeTexCoord", (-1500, 600))
    sep = node(nt, "ShaderNodeSeparateXYZ", (-1300, 600))
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    (cx, cz), (a, bb), tilt = eyes["center"], eyes["axes"], eyes["tilt"]
    ax = math_node(nt, "ABSOLUTE", sep.outputs["X"])
    dx = math_node(nt, "SUBTRACT", ax, cx)
    dz = math_node(nt, "SUBTRACT", sep.outputs["Z"], cz)
    c, s = math.cos(tilt), math.sin(tilt)
    xr = math_node(nt, "ADD", math_node(nt, "MULTIPLY", dx, c), math_node(nt, "MULTIPLY", dz, s))
    zr = math_node(nt, "SUBTRACT", math_node(nt, "MULTIPLY", dz, c), math_node(nt, "MULTIPLY", dx, s))
    e = math_node(nt, "SQRT", math_node(nt, "ADD", math_node(nt, "POWER", math_node(nt, "DIVIDE", xr, a), 2),
                                        math_node(nt, "POWER", math_node(nt, "DIVIDE", zr, bb), 2)))
    void = node(nt, "ShaderNodeMapRange", (-500, 900), interpolation_type="SMOOTHSTEP")
    void.inputs["From Min"].default_value, void.inputs["From Max"].default_value = 1.02, 1.14
    void.inputs["To Min"].default_value, void.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(e, void.inputs["Value"])
    ring = node(nt, "ShaderNodeMapRange", (-500, 700), interpolation_type="SMOOTHSTEP")
    ring.inputs["From Min"].default_value, ring.inputs["From Max"].default_value = 0.0, 0.035
    ring.inputs["To Min"].default_value, ring.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", e, 1.2)), ring.inputs["Value"])
    gold = node(nt, "ShaderNodeBsdfPrincipled", (-200, 900))
    gold.inputs["Base Color"].default_value = (*gold_col, 1)
    gold.inputs["Metallic"].default_value = 1.0
    gold.inputs["Roughness"].default_value = 0.22
    black = node(nt, "ShaderNodeBsdfPrincipled", (-200, 1200))
    black.inputs["Base Color"].default_value = (0.001, 0.001, 0.001, 1)
    black.inputs["Roughness"].default_value = 0.9
    black.inputs["Specular IOR Level"].default_value = 0.0
    m1 = node(nt, "ShaderNodeMixShader", (150, 500))
    nt.links.new(ring.outputs["Result"], m1.inputs[0])
    nt.links.new(b.outputs[0], m1.inputs[1])
    nt.links.new(gold.outputs[0], m1.inputs[2])
    m2 = node(nt, "ShaderNodeMixShader", (350, 500))
    nt.links.new(void.outputs["Result"], m2.inputs[0])
    nt.links.new(m1.outputs[0], m2.inputs[1])
    nt.links.new(black.outputs[0], m2.inputs[2])
    nt.links.new(m2.outputs[0], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------- geometry
def import_bust():
    bpy.ops.import_scene.gltf(filepath=str(BASE / "marble_bust_01_1k.gltf"))
    ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    me = ob.data
    me.transform(ob.matrix_world)
    me.materials.clear()
    for o in list(bpy.context.scene.objects):
        bpy.data.objects.remove(o)
    return me


def straighten(me):
    """Head in its own frame: origin at the neck, face toward -Y, midplane x = 0, mask proportions."""
    R = Matrix.Rotation(ROLL, 4, "Y") @ Matrix.Rotation(YAW, 4, "Z")
    me.transform(Matrix.Translation((-X0, 0, 0)) @ R @ Matrix.Translation(-PIVOT))
    me.transform(Matrix.Diagonal((*STRETCH, 1)))


def bisect_keep_above(bm, z):
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=True)


def find_eyes(v):
    """Front-most point of each eyeball (they bulge between brow and cheek)."""
    sel = v[(v[:, 2] > 0.075) & (v[:, 2] < 0.115) & (np.abs(v[:, 0]) > 0.018) & (np.abs(v[:, 0]) < 0.05)]
    sel = sel[sel[:, 1] < np.percentile(sel[:, 1], 25)]
    return float(np.abs(sel[:, 0]).mean()), float(sel[:, 2].mean()), float(sel[:, 1].mean())


def build_face(me_src):
    bm = bmesh.new()
    bm.from_mesh(me_src)
    bisect_keep_above(bm, -0.095)
    bmesh.ops.symmetrize(bm, input=bm.verts[:] + bm.edges[:] + bm.faces[:], direction="-X", dist=1e-4)
    ob = mesh_obj("SM_Face", bm)
    sub = ob.modifiers.new("sub", "SUBSURF")
    sub.levels = 1
    bake(ob)
    v = verts_np(ob.data)
    ex, ez, ey = find_eyes(v)
    a, b, tilt = 0.0185, 0.0098, math.radians(9)
    dx, dz = np.abs(v[:, 0]) - ex, v[:, 2] - ez
    xr = dx * math.cos(tilt) + dz * math.sin(tilt)
    zr = dz * math.cos(tilt) - dx * math.sin(tilt)
    e = np.sqrt((xr / (a * 1.25)) ** 2 + (zr / (b * 1.25)) ** 2)
    front = v[:, 1] < ey + 0.03
    v[:, 1] += np.where(front, 0.026 * (1 - smoothstep(0.45, 1.0, e)), 0)  # deep recess behind each eye
    eyes = {"center": (ex, ez), "axes": (a, b), "tilt": tilt, "y": ey}
    inside = sum(face_opening(v[:, 0], v[:, 2], v[:, 1], eyes, margin=m) for m in (0.0, 0.004, 0.008)) / 3
    w = (1.0 - inside) * smoothstep(-0.09, -0.07, v[:, 2])  # neck cut stays pinned
    ed = edges_np(ob.data)
    v = relax(v, ed, w, 40)  # hair and ears soften: they only sit under the cowl
    forelock = (smoothstep(0.06, 0.03, np.abs(v[:, 0])) * smoothstep(ez + 0.025, ez + 0.05, v[:, 2])
                * smoothstep(-0.02, -0.05, v[:, 1]))
    v = relax(v, ed, w * forelock, 200)  # the curly forelock would otherwise push a bump into the cowl
    v = taubin(v, ed, np.ones(len(v)), 4)  # polished cast, not skin
    set_verts(ob.data, v)
    proxy = BVHTree.FromPolygons([tuple(p) for p in v], [tuple(f.vertices) for f in ob.data.polygons])
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    away = [f for f in bm.faces if not face_opening(*xzy(f.calc_center_median()), eyes, margin=0.016)]
    bmesh.ops.delete(bm, geom=away, context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    s = ob.modifiers.new("sub", "SUBSURF")
    s.levels, s.render_levels = 1, 2
    return ob, eyes, proxy


def xzy(c):
    return c.x, c.z, c.y


def face_opening(x, z, y, eyes, margin=0.0):
    """True where the cowl is cut away: forehead line with a widow's peak, temples, around the jaw to the chin."""
    ex, ez = eyes["center"]
    top = ez + 0.040 + 0.75 * np.abs(x) + margin                # V that points down to mid-forehead
    half_w = np.where(z > ez, 0.061 - 0.25 * np.maximum(z - ez, 0),
                      0.059 - 0.28 * np.maximum(ez - z, 0)) + margin
    bottom = -0.045 + 0.4 * x ** 2 / 0.06 - margin
    return (z < top) & (np.abs(x) < half_w) & (z > bottom) & (y < -0.02 + margin)


def opening_contour(eyes, n=360):
    """Outline of the face opening in the XZ plane (polar bisection from a point between the eyes)."""
    cz = eyes["center"][1] - 0.012
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        lo, hi = 0.0, 0.25
        for _ in range(30):
            r = (lo + hi) / 2
            if face_opening(r * math.cos(a), cz + r * math.sin(a), -1.0, eyes):
                lo = r
            else:
                hi = r
        pts.append((lo * math.cos(a), cz + lo * math.sin(a)))
    return pts


def build_cowl(me_src, proxy, eyes, mat, clear=0.004):
    """Seamless chrome cowl: the bust's skull smoothed and rounded, kept clear of the face, opening cut cleanly."""
    bm = bmesh.new()
    bm.from_mesh(me_src)  # the whole closed bust: voxel remesh fails on an open (cut) neck
    bmesh.ops.symmetrize(bm, input=bm.verts[:] + bm.edges[:] + bm.faces[:], direction="-X", dist=1e-4)
    ob = mesh_obj("SM_Cowl", bm, mat)
    r = ob.modifiers.new("remesh", "REMESH")
    r.mode, r.voxel_size = "VOXEL", 0.007
    bake(ob)
    bm = bmesh.new()  # keep the head only, so smoothing and rounding never see the shoulders
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < -0.10], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    sm = ob.modifiers.new("smooth", "SMOOTH")  # shrinks, which is fine: the face clearance is enforced below
    sm.factor, sm.iterations = 1.0, 50
    bake(ob)
    v = verts_np(ob.data)
    vg = ob.vertex_groups.new(name="cranium")
    w = smoothstep(0.03, 0.12, v[:, 2])
    for i, wi in enumerate(w):
        if wi > 0:
            vg.add([i], float(wi), "REPLACE")
    centre = bpy.data.objects.new("EMPTY_SkullCentre", None)
    centre.location = (0.0, 0.025, 0.105)
    link(centre)
    cast = ob.modifiers.new("round", "CAST")
    cast.cast_type, cast.factor, cast.vertex_group, cast.object = "SPHERE", 0.7, "cranium", centre
    lp = ob.modifiers.new("relax", "LAPLACIANSMOOTH")
    lp.iterations, lp.lambda_factor, lp.use_volume_preserve = 15, 1.0, True
    dp = ob.modifiers.new("inflate", "DISPLACE")
    dp.mid_level, dp.strength = 0.0, 0.006
    sub = ob.modifiers.new("sub", "SUBSURF")
    sub.levels = 2
    bake(ob)
    v = verts_np(ob.data)
    ed, ones = edges_np(ob.data), np.ones(len(v))
    for _ in range(4):
        v = relax(push_clear(v, proxy, clear), ed, ones, 10)
    set_verts(ob.data, push_clear(v, proxy, clear))
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < -0.085], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    so = ob.modifiers.new("thick", "SOLIDIFY")
    so.thickness, so.offset = 0.005, -1.0
    bake(ob)
    outer = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    contour = opening_contour(eyes)
    # gold piping: the outline projected onto the outer surface of the cowl
    rim = []
    for x, z in contour:
        hit = outer.ray_cast(Vector((x, -0.5, z)), Vector((0, 1, 0)))[0]
        if hit is not None:
            rim.append(hit)
    # cutter: the outline extruded front to back, stopping before the back of the head
    cb = bmesh.new()
    front = [cb.verts.new((x, -0.5, z)) for x, z in contour]
    back = [cb.verts.new((x, -0.015, z)) for x, z in contour]
    cb.faces.new(front[::-1])
    cb.faces.new(back)
    n = len(contour)
    for k in range(n):
        cb.faces.new((front[k], front[(k + 1) % n], back[(k + 1) % n], back[k]))
    bmesh.ops.recalc_face_normals(cb, faces=cb.faces[:])
    cutter = mesh_obj("SM_OpeningCutter", cb, smooth=False)
    cutter.hide_render = cutter.hide_viewport = True
    bo = ob.modifiers.new("opening", "BOOLEAN")
    bo.object, bo.operation, bo.solver = cutter, "DIFFERENCE", "EXACT"
    bo.use_hole_tolerant = True
    bake(ob)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.use_auto_smooth, ob.data.auto_smooth_angle = True, math.radians(50)
    return ob, rim


def rim_piping(rim, mat, radius=0.0013):
    """Thin aged-gold piping along the edge of the face opening."""
    cu = bpy.data.curves.new("CRV_RimPiping", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = "3D", radius, 4, 4
    sp = cu.splines.new("NURBS")
    sp.points.add(len(rim) - 1)
    for pt, c in zip(sp.points, rim):
        pt.co = (c.x, c.y - 0.0004, c.z, 1.0)
    sp.use_cyclic_u, sp.order_u = True, 3
    cu.materials.append(mat)
    return link(bpy.data.objects.new("SM_RimPiping", cu))


def bezier_path(pts, radii, name, mat, bevel_obj):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.resolution_u = "3D", 48
    cu.bevel_mode, cu.bevel_object, cu.use_fill_caps = "OBJECT", bevel_obj, True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    sp.radius_interpolation = "BSPLINE"
    for bp, p, r in zip(sp.bezier_points, pts, radii):
        bp.co, bp.radius = p, r
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    ob = link(bpy.data.objects.new(name, cu))
    cu.materials.append(mat)
    bpy.context.view_layer.update()
    samples, rads = [], []
    bps = sp.bezier_points
    for i in range(len(bps) - 1):
        seg = interpolate_bezier(bps[i].co, bps[i].handle_right, bps[i + 1].handle_left, bps[i + 1].co, 40)
        for k, p in enumerate(seg[:-1]):
            samples.append(p.copy())
            t = k / 39
            rads.append(radii[i] * (1 - t) + radii[i + 1] * t)
    samples.append(bps[-1].co.copy())
    rads.append(radii[-1])
    return ob, samples, rads


def torus(name, R, r, mat, seg=64, ring=16):
    bm = bmesh.new()
    grid = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        row = []
        for j in range(ring):
            b = 2 * math.pi * j / ring
            row.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a),
                                     r * math.sin(b))))
        grid.append(row)
    for i in range(seg):
        for j in range(ring):
            bm.faces.new((grid[i][j], grid[(i + 1) % seg][j], grid[(i + 1) % seg][(j + 1) % ring],
                          grid[i][(j + 1) % ring]))
    return mesh_obj(name, bm, mat)


def bell(name, at, direction, r, chrome, gold):
    """Small refined bell: polished sphere, gold equator groove, thin slot, short stem to the extension tip."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=r)
    sph = mesh_obj(name, bm, chrome)
    slot = sph.modifiers.new("slot", "BOOLEAN")
    cut_bm = bmesh.new()
    bmesh.ops.create_cube(cut_bm, size=1.0)
    cutter = mesh_obj(name + "_slotcut", cut_bm, smooth=False)
    cutter.scale = (r * 2.4, r * 0.16, r * 1.0)
    cutter.location = (0, 0, -r * 0.75)
    cutter.hide_render = cutter.hide_viewport = True
    slot.object, slot.operation = cutter, "DIFFERENCE"
    bake(sph)
    sph.modifiers.new("sub", "SUBSURF").levels = 1
    ring = torus(name + "_groove", r * 1.003, r * 0.07, gold)
    stem = torus(name + "_cap", r * 0.28, r * 0.12, gold)
    stem.location = (0, 0, r * 0.98)
    rot = Vector((0, 0, -1)).rotation_difference(direction.normalized()).to_matrix().to_4x4()
    for o in (sph, ring, stem, cutter):
        o.matrix_world = Matrix.Translation(at) @ rot @ o.matrix_basis
    return sph


def curve_to_mesh(ob, mats):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    name, cu = ob.name, ob.data
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    me.materials.clear()
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return link(bpy.data.objects.new(name, me))


def outside_by(p, bvh, centre=Vector((0.0, 0.025, 0.105))):
    """How far p lies beyond the cowl's OUTER surface, along the ray from the skull centre (the cowl is hollow)."""
    d = (p - centre).normalized()
    hit = bvh.ray_cast(centre + d, -d)[0]
    return 1.0 if hit is None else (p - centre).length - (hit - centre).length


def collar(ob, samples, cowl_bvh, h=0.0011, length=0.009, gap=0.004):
    """Raised aged-gold band just where the extension is fully clear of the cowl (material slot 1)."""
    me = ob.data
    v = verts_np(me)
    S = np.array([tuple(p) for p in samples])
    arc = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]
    s_v = arc[np.argmin(((v[:, None, :] - S[None, :, :]) ** 2).sum(-1), axis=1)]
    sd = np.array([outside_by(Vector(p), cowl_bvh) for p in v])
    bins = np.unique(s_v)
    clear = [b for b in bins if sd[s_v == b].min() > 0.001]
    s0 = clear[0] + gap
    t = (s_v - s0) / length
    prof = smoothstep(0.0, 0.18, t) * (1 - smoothstep(0.82, 1.0, t))
    nrm = np.empty(len(v) * 3)
    me.vertices.foreach_get("normal", nrm)
    set_verts(me, v + nrm.reshape(-1, 3) * (h * prof)[:, None])
    on = prof > 0.5
    idx = [1 if all(on[i] for i in f.vertices) else 0 for f in me.polygons]
    me.polygons.foreach_set("material_index", idx)


def build_extensions(chrome, gold, cowl):
    """Three large chrome extensions growing out of the skull: two sweep out and fall, the centre one rises and
    curls back. Each tapers to a small bell."""
    ell = bpy.data.curves.new("CRV_Profile", "CURVE")
    sp = ell.splines.new("BEZIER")
    sp.bezier_points.add(3)
    for bp, (x, y) in zip(sp.bezier_points, ((1, 0), (0, 0.72), (-1, 0), (0, -0.72))):
        bp.co = (x * 0.012, y * 0.012, 0)
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    sp.use_cyclic_u = True
    prof = link(bpy.data.objects.new("CRV_Profile", ell))
    prof.hide_render = prof.hide_viewport = True

    # first two points: a flare that seats each extension in the skull like a machined socket
    side = [(0.040, 0.020, 0.150), (0.066, 0.020, 0.205), (0.080, 0.021, 0.240), (0.105, 0.028, 0.320),
            (0.150, 0.045, 0.400), (0.195, 0.060, 0.385), (0.210, 0.055, 0.305)]
    side_r = [3.9, 3.3, 2.5, 2.0, 1.4, 0.95, 0.55]
    centre = [(0.0, 0.030, 0.165), (0.0, 0.033, 0.228), (0.0, 0.035, 0.265), (-0.008, 0.055, 0.355),
              (-0.022, 0.110, 0.440), (-0.042, 0.200, 0.455), (-0.058, 0.265, 0.385)]
    centre_r = [3.8, 3.2, 2.4, 1.9, 1.4, 0.95, 0.55]
    specs = [("SM_Ext_L", [(-x, y, z) for x, y, z in side], side_r),
             ("SM_Ext_R", side, side_r),
             ("SM_Ext_C", centre, centre_r)]
    cowl_bvh = BVHTree.FromObject(cowl, bpy.context.evaluated_depsgraph_get())
    for name, pts, radii in specs:
        ob, samples, rads = bezier_path(pts, radii, name, chrome, prof)
        ob.data.resolution_u = 96
        ob = curve_to_mesh(ob, (chrome, gold))
        collar(ob, samples, cowl_bvh)
        tip_dir = (samples[-1] - samples[-4]).normalized()
        bell(name + "_bell", samples[-1] + tip_dir * 0.012, -tip_dir, 0.013, chrome, gold)


def build_torso(me_src, cowl, gunmetal, gold):
    """Bust shoulders: symmetrical, remeshed and polished in gunmetal; a gold band hides the neck join."""
    bm = bmesh.new()
    bm.from_mesh(me_src)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.005, 0, 0))
    bmesh.ops.symmetrize(bm, input=bm.verts[:] + bm.edges[:] + bm.faces[:], direction="X", dist=1e-4)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, -PIVOT.y, -PIVOT.z))
    ob = mesh_obj("SM_Shoulders", bm, gunmetal)
    r = ob.modifiers.new("remesh", "REMESH")
    r.mode, r.voxel_size = "VOXEL", 0.006
    bake(ob)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not -0.185 < f.calc_center_median().z < 0.01], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    v = verts_np(ob.data)
    set_verts(ob.data, taubin(v, edges_np(ob.data), smoothstep(-0.185, -0.165, v[:, 2]), 60))
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.modifiers.new("sub", "SUBSURF").levels = 1

    cv = verts_np(cowl.data)
    ring = cv[np.abs(cv[:, 2] + 0.080) < 0.004]
    rx, ry = np.abs(ring[:, 0]).max(), (ring[:, 1].max() - ring[:, 1].min()) / 2
    yc = (ring[:, 1].max() + ring[:, 1].min()) / 2
    band = torus("SM_CollarBand", rx + 0.003, 0.004, gold)
    band.location, band.scale = (0, yc, -0.080), (1.0, (ry + 0.003) / (rx + 0.003), 1.0)
    return ob


# ---------------------------------------------------------------- studio
def emitter(name, size, loc, target, strength, cam_visible=False):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    ob = mesh_obj(name, bm, smooth=False)
    ob.scale = (size[0], size[1], 1)
    ob.location = loc
    look_at(ob, target, track="Z", up="Y")
    m = bpy.data.materials.new("MAT_" + name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    em = node(nt, "ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    if True:  # soft edges: the reflection fades out instead of ending on a hard white border
        tc = node(nt, "ShaderNodeTexCoord", (-900, 0))
        mp = node(nt, "ShaderNodeMapping", (-700, 0))
        mp.inputs["Location"].default_value, mp.inputs["Scale"].default_value = (-1, -1, 0), (2, 2, 0)
        gr = node(nt, "ShaderNodeTexGradient", (-500, 0), gradient_type="SPHERICAL")
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], gr.inputs["Vector"])
        nt.links.new(math_node(nt, "POWER", gr.outputs["Fac"], 0.6), em.inputs["Strength"])
        nt.links.new(math_node(nt, "MULTIPLY", em.inputs["Strength"].links[0].from_socket, 2.2 * strength),
                     em.inputs["Strength"])
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    ob.data.materials.append(m)
    ob.visible_camera, ob.visible_shadow = cam_visible, False
    bpy.data.collections["COL_Jester"].objects.unlink(ob)
    return link(ob, "COL_Lights")


def studio_world(hdri, rot_deg, threshold=1.5, gain=1.0, ambient=0.02):
    w = bpy.data.worlds.new("WRLD_BlackStudio")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = node(nt, "ShaderNodeTexCoord", (-1400, 0))
    mp = node(nt, "ShaderNodeMapping", (-1200, 0))
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot_deg))
    env = node(nt, "ShaderNodeTexEnvironment", (-1000, 0))
    env.image = bpy.data.images.load(str(hdri), check_existing=True)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    sub = node(nt, "ShaderNodeVectorMath", (-800, 100), operation="SUBTRACT")
    sub.inputs[1].default_value = (threshold,) * 3
    mx = node(nt, "ShaderNodeVectorMath", (-650, 100), operation="MAXIMUM")
    mx.inputs[1].default_value = (0, 0, 0)
    amb = node(nt, "ShaderNodeVectorMath", (-650, -100), operation="SCALE")
    amb.inputs["Scale"].default_value = ambient / gain
    add = node(nt, "ShaderNodeVectorMath", (-500, 0), operation="ADD")
    hsv = node(nt, "ShaderNodeHueSaturation", (-350, 0))
    hsv.inputs["Saturation"].default_value = 0.0
    nt.links.new(env.outputs["Color"], sub.inputs[0])
    nt.links.new(sub.outputs[0], mx.inputs[0])
    nt.links.new(env.outputs["Color"], amb.inputs[0])
    nt.links.new(mx.outputs[0], add.inputs[0])
    nt.links.new(amb.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = gain
    black = node(nt, "ShaderNodeBackground", (-100, -200))
    black.inputs["Strength"].default_value = 0.0
    lp = node(nt, "ShaderNodeLightPath", (-350, 300))
    mix = node(nt, "ShaderNodeMixShader", (100, 0))
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(bg.outputs[0], mix.inputs[1])
    nt.links.new(black.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["World Output"].inputs["Surface"])


def studio(head_c):
    # HDRI "Monochrome Studio 02" (Poly Haven, CC0): its two strip boxes become the rims, its octabox a back light
    studio_world(BASE / "monochrome_studio_02_2k.hdr", rot_deg=-125)
    c = Vector(head_c)
    # Chrome only shows what it reflects: one broad key, two rim strips behind the head (as seen from the camera,
    # at azimuth -62 deg), a kicker, a line over the dome, a dim floor bounce. Peaks stay low enough to read as
    # gradients, never as white blots.
    def at(az, el, dist):
        az, el = math.radians(az), math.radians(el)
        return c + dist * Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))

    emitter("LGT_Softbox_Key", (2.0, 1.4), at(-107, 35, 1.0), c, 1.3)
    emitter("LGT_Softbox_Front", (1.4, 1.0), at(-70, 20, 1.6), c, 0.9)  # behind the camera: the face reads
    emitter("LGT_Strip_RimL", (0.06, 1.6), at(153, 8, 0.9), c, 16.0)
    emitter("LGT_Strip_RimR", (0.06, 1.6), at(85, 8, 0.9), c, 16.0)
    emitter("LGT_Strip_Kicker", (0.05, 1.3), at(10, 5, 1.0), c, 6.0)
    emitter("LGT_Strip_Over", (1.4, 0.1), c + Vector((0.1, 0.1, 1.0)), c, 6.0)
    emitter("LGT_Softbox_Under", (1.0, 0.5), at(-62, -35, 1.2), c, 0.5)
    # atmospheric depth: a dim, defocused glow far behind the head
    emitter("BG_Glow", (1.6, 2.2), c + Vector((0.0, 2.2, 0.05)), c, 0.03, cam_visible=True)


def camera(centre, focus, cam_z, frame_bottom, frame_h, yaw_deg=28, lens=85, fstop=9.0, offset_x=0.0):
    """Portrait camera at cam_z looking level at the head axis; shift frames [frame_bottom, +frame_h]."""
    cd = bpy.data.cameras.new("CAM_Portrait")
    cd.lens, cd.sensor_fit = lens, "AUTO"
    cd.dof.use_dof, cd.dof.aperture_fstop = True, fstop
    cam = link(bpy.data.objects.new("CAM_Portrait", cd), "COL_Camera")
    dist = frame_h / 2 / (18 / lens)
    a = math.radians(yaw_deg)
    t = Vector((centre[0], centre[1], cam_z))
    cam.location = t + Vector((math.sin(a) * dist, -math.cos(a) * dist, 0))
    look_at(cam, t)
    cd.shift_x, cd.shift_y = offset_x / frame_h, (frame_bottom + frame_h / 2 - cam_z) / frame_h
    cd.dof.focus_distance = (Vector(focus) - cam.location).length
    bpy.context.scene.camera = cam
    return cam


def render_settings(final):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 768 if final else 64
    sc.cycles.use_denoising = False  # this Blender build has no OpenImageDenoise
    sc.cycles.adaptive_threshold = 0.006 if final else 0.03
    sc.cycles.max_bounces, sc.cycles.glossy_bounces, sc.cycles.diffuse_bounces = 12, 10, 3
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 0.3
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = 100 if final else 50
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Punchy"
    except TypeError:
        pass
    sc.view_settings.exposure = 0.0


# ---------------------------------------------------------------- main
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fetch_base()
    src = import_bust()
    head_src = src.copy()
    straighten(head_src)

    chrome = principled("MAT_Chrome", (0.96, 0.96, 0.975), 1.0, 0.03)
    rough_variation(chrome, 0.018, 0.075)
    cowl_mat = chrome.copy()
    cowl_mat.name = "MAT_ChromeEngraved"
    engraved(cowl_mat, strength=0.06, scale=7.0)
    gunmetal = principled("MAT_Gunmetal", (0.26, 0.27, 0.29), 1.0, 0.28)
    rough_variation(gunmetal, 0.22, 0.34, 4.0)
    engraved(gunmetal, strength=0.1, scale=7.0)
    gold = principled("MAT_AgedGold", (0.62, 0.46, 0.25), 1.0, 0.24)

    face, eyes, proxy = build_face(head_src)
    face.data.materials.append(face_material(chrome, (0.62, 0.46, 0.25), eyes))
    cowl, rim = build_cowl(head_src, proxy, eyes, cowl_mat)
    rim_piping(rim, gold)
    build_extensions(chrome, gold, cowl)
    build_torso(src, cowl, gunmetal, gold)
    print("EYES", eyes)

    head_c = (0.0, 0.0, 0.12)
    studio(head_c)
    camera(centre=(0.0, 0.02), focus=(0.0, eyes["y"], eyes["center"][1]), cam_z=0.06, frame_bottom=-0.17,
           frame_h=0.84, offset_x=0.012)
    final = MODE == "final"
    render_settings(final)
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "jester3d.blend"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    sc.render.filepath = str(OUT) + "_916.png"
    bpy.ops.render.render(write_still=True)
    if final:
        sc.render.resolution_x = sc.render.resolution_y = 1440
        sc.render.filepath = str(OUT) + "_sq.png"
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
