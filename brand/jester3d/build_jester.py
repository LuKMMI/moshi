"""THE JESTER ARCHIVE — 3D chrome Jester, v3: rebuilt from the owner's reference sheet
(brand/jester3d/reference/jester_reference_sheet.png).

    blender -b -P brand/jester3d/build_jester.py -- [build|preview] [out_prefix]

build: saves brand/jester3d/jester3d.blend only. preview: also renders quick QA views (<out_prefix>_<view>.png).
Final deliverable renders: render_views.py. Animation version: make_anim_version.py.

Organic base: Poly Haven "Marble Bust 01" (CC0, Rico Cilliers): a real sculpted head, straightened and made symmetrical,
polished into a Venetian mask with real almond eye holes over a black void. Everything else is modelled here by script:
domed bonnet with beaded trim and ribs, three flat ridged lobes with jingle bells, pleated ruff of folded plates,
fluted gunmetal neck, projected filigree. Reflections: HDRI "Monochrome Studio 02" (CC0, Grzegorz Wronkowski).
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
MODE = ARGS[0] if ARGS else "build"
OUT = Path(ARGS[1]) if len(ARGS) > 1 else HERE / "renders" / "qa"

BASE = HERE / "base"
PH = "https://dl.polyhaven.org/file/ph-assets"
FILES = {"marble_bust_01_1k.gltf": f"{PH}/Models/gltf/1k/marble_bust_01/marble_bust_01_1k.gltf",
         "marble_bust_01.bin": f"{PH}/Models/gltf/8k/marble_bust_01/marble_bust_01.bin",
         "monochrome_studio_02_2k.hdr": f"{PH}/HDRIs/hdr/2k/monochrome_studio_02_2k.hdr"}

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


def link(ob, coll="COL-jester"):
    c = bpy.data.collections.get(coll) or bpy.data.collections.new(coll)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    c.objects.link(ob)
    return ob


def mesh_obj(name, bm, mat=None, smooth=True, coll="COL-jester"):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    if mat:
        me.materials.append(mat)
    return link(ob, coll)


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



def import_bust():
    bpy.ops.import_scene.gltf(filepath=str(BASE / "marble_bust_01_1k.gltf"), merge_vertices=True)  # glTF splits UV seams: unmerged, smoothing opens them into slits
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



def emitter(name, size, loc, target, strength, cam_visible=False):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    ob = mesh_obj(name, bm, smooth=False, coll="COL-lights")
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
    return ob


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




# ---------------------------------------------------------------- v3: materials
def materials():
    chrome = principled("MAT-chrome", (0.62, 0.62, 0.635), 1.0, 0.025)  # darker chrome, as on the sheet
    rough_variation(chrome, 0.012, 0.045, 7.0)
    engr = chrome.copy()
    engr.name = "MAT-chrome_engraved"
    engraved(engr, strength=0.12, scale=9.0)
    gun = principled("MAT-gunmetal", (0.13, 0.135, 0.15), 1.0, 0.25)
    rough_variation(gun, 0.16, 0.34, 14.0)  # dark metal, its sheen breaking up into silver glints
    gold = principled("MAT-gold_aged", (0.62, 0.46, 0.25), 1.0, 0.22)
    rough_variation(gold, 0.16, 0.3, 12.0)
    void = principled("MAT-void", (0.0, 0.0, 0.0), 0.0, 1.0, **{"Specular IOR Level": 0.0})
    return {"chrome": chrome, "engraved": engr, "gunmetal": gun, "gold": gold, "void": void}


# ---------------------------------------------------------------- v3: shared geometry tools
def xzy(c):
    return c.x, c.z, c.y


def vertex_normals(me):
    n = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("normal", n)
    return n.reshape(-1, 3)


def prism(name, polys_xz, y0, y1):
    """Closed prisms (one per XZ polygon) running from y0 to y1: boolean cutters."""
    bm = bmesh.new()
    for poly in polys_xz:
        f = [bm.verts.new((x, y0, z)) for x, z in poly]
        b = [bm.verts.new((x, y1, z)) for x, z in poly]
        bm.faces.new(f[::-1])
        bm.faces.new(b)
        n = len(poly)
        for k in range(n):
            bm.faces.new((f[k], f[(k + 1) % n], b[(k + 1) % n], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = mesh_obj(name, bm, smooth=False, coll="COL-helpers")
    ob.hide_render = ob.hide_viewport = True
    return ob


def boolean(ob, cutter, op, solver="EXACT"):
    """EXACT needs manifold input; FAST copes with the few non-manifold edges a cut-out face region keeps."""
    m = ob.modifiers.new(op.lower(), "BOOLEAN")
    m.object, m.operation, m.solver = cutter, op, solver
    if solver == "EXACT":
        m.use_hole_tolerant = True
    n0 = len(ob.data.vertices)
    bake(ob)
    assert len(ob.data.vertices) > 0.2 * n0, f"boolean {op} on {ob.name} emptied the mesh"


def polar_contour(inside, centre, n=360, rmax=0.3):
    """Outline of a star-shaped XZ region given by inside(x, z), by bisection along rays from centre."""
    cx, cz = centre
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        lo, hi = 0.0, rmax
        for _ in range(30):
            r = (lo + hi) / 2
            if inside(cx + r * math.cos(a), cz + r * math.sin(a)):
                lo = r
            else:
                hi = r
        pts.append((cx + lo * math.cos(a), cz + lo * math.sin(a)))
    return pts


def project_front(points_xz, bvh, lift=0.0004):
    """Drop XZ points onto a surface along +Y (seen from the front), lifted off it along its normal."""
    out = []
    for x, z in points_xz:
        hit, nrm, _, _ = bvh.ray_cast(Vector((x, -0.5, z)), Vector((0, 1, 0)))
        if hit is not None:
            out.append(hit + (nrm if nrm.y < 0 else -nrm) * lift)
    return out


def tube(name, pts, radius, mat, cyclic=False, coll="COL-jester"):
    """Round wire along points (NURBS, order 3): rims, piping, filigree."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = "3D", radius, 3, 3
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (c.x, c.y, c.z, 1.0)
    sp.use_cyclic_u, sp.order_u, sp.use_endpoint_u = cyclic, 3, not cyclic
    cu.use_fill_caps = True
    cu.materials.append(mat)
    return link(bpy.data.objects.new(name, cu), coll)


# ---------------------------------------------------------------- v3: head core and Venetian mask
def mask_top(x):
    return 0.162 - 2.0 * x ** 2 + 0.016 * np.exp(-(x / 0.010) ** 2)  # ends under the brim band, central peak


def mask_half_width(z):
    d = np.maximum(0.085 - z, 0)
    return 0.066 - 0.20 * d - 1.5 * d ** 2  # full width down to the cheeks, then a narrow pointed chin


def mask_bottom(x):
    return -0.052 + 0.9 * x ** 2


def in_mask(x, z, y, margin=0.0):
    return ((z < mask_top(x) + margin) & (np.abs(x) < mask_half_width(z) + margin)
            & (z > mask_bottom(x) - margin) & (y < -0.015 + margin))


def almond(eyes, side=1, n=40, grow=0.0):
    """Cat-eye almond: arched upper lid, flatter lower lid, outer corner raised (XZ, one eye)."""
    ez = eyes["center"][1]
    xi, xo = 0.0095 - grow, 0.0525 + grow
    up, lo = [], []
    for k in range(n + 1):
        t = k / n
        zl = ez - 0.003 + 0.008 * t
        x = side * (xi + (xo - xi) * t)
        up.append((x, zl + (0.0115 + grow) * math.sin(math.pi * t) ** 0.85))
        lo.append((x, zl - (0.0075 + grow) * math.sin(math.pi * t) ** 1.2))
    pts = up + lo[-2:0:-1]
    return pts if side > 0 else pts[::-1]


def socket_measure(v, eyes):
    """Elliptic distance to the eye almond (1 = its outline, roughly)."""
    ez = eyes["center"][1]
    dx, dz = np.abs(v[:, 0]) - 0.031, v[:, 2] - (ez + 0.003)
    t = math.radians(10.5)
    xr, zr = dx * math.cos(t) + dz * math.sin(t), dz * math.cos(t) - dx * math.sin(t)
    return np.sqrt((xr / 0.0215) ** 2 + (zr / 0.0100) ** 2)


def stylize(v):
    """Mask proportions on the sculpted face: tapered jaw and pointed chin, mouth corners lifted (faint smile)."""
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    front = smoothstep(-0.03, -0.07, y)
    v[:, 0] = x * (1 - 0.09 * smoothstep(0.06, -0.045, z) - 0.07 * smoothstep(0.0, -0.05, z) * front)
    v[:, 2] = z + 0.0034 * np.exp(-((np.abs(x) - 0.024) / 0.011) ** 2) * np.exp(-((z - 0.006) / 0.012) ** 2) * front  # broad: a tight lift creases the corners
    return v


def build_head(me_src, M):
    """Polished head: the face keeps its sculpted forms, hair and ears melt into smooth volume."""
    bm = bmesh.new()
    bm.from_mesh(me_src)
    bisect_keep_above(bm, -0.10)
    bmesh.ops.symmetrize(bm, input=bm.verts[:] + bm.edges[:] + bm.faces[:], direction="-X", dist=1e-4)
    ob = mesh_obj("GEO-head_core", bm, M["gunmetal"])
    ob.modifiers.new("sub", "SUBSURF").levels = 1
    bake(ob)
    v = verts_np(ob.data)
    ex, ez, ey = find_eyes(v)
    eyes = {"center": (ex, ez), "y": ey}
    inside = sum(in_mask(v[:, 0], v[:, 2], v[:, 1], m) for m in (0.0, 0.004, 0.008)) / 3
    w = (1.0 - inside) * smoothstep(-0.095, -0.075, v[:, 2])
    ed = edges_np(ob.data)
    v = relax(v, ed, w, 40)
    forelock = (smoothstep(0.06, 0.03, np.abs(v[:, 0])) * smoothstep(ez + 0.025, ez + 0.05, v[:, 2])
                * smoothstep(-0.02, -0.05, v[:, 1]))
    v = relax(v, ed, w * forelock, 200)
    v = relax(v, ed, np.exp(-(v[:, 0] / 0.004) ** 2), 20)  # symmetrize leaves a kink on the midline: the shell folds there
    v = taubin(v, ed, np.ones(len(v)), 6)  # a polished cast, not skin
    v = stylize(v)
    set_verts(ob.data, v)
    proxy = BVHTree.FromPolygons([tuple(p) for p in v], [tuple(f.vertices) for f in ob.data.polygons])
    return ob, eyes, proxy


def sink_sockets(head, eyes, M):
    """Behind the mask's eye holes the head falls back into a matte black void."""
    me = head.data
    v = verts_np(me)
    e = socket_measure(v, eyes)
    front = v[:, 1] < eyes["y"] + 0.03
    v[:, 1] += np.where(front, 0.022 * (1 - smoothstep(0.9, 1.8, e)), 0)
    set_verts(me, v)
    me.materials.append(M["void"])
    cen = np.array([tuple(p.center) for p in me.polygons])
    me.polygons.foreach_set("material_index", (socket_measure(cen, eyes) < 1.9).astype(int).tolist())


def almond_g(x, z, eyes):
    """Negative inside either eye almond, zero on its outline (same curves as almond())."""
    ez = eyes["center"][1]
    xi, xo = 0.0095, 0.0525
    ax = np.abs(x)
    t = np.clip((ax - xi) / (xo - xi), 0, 1)
    zl = ez - 0.003 + 0.008 * t
    up = zl + 0.0115 * np.sin(np.pi * t) ** 0.85
    lo = zl - 0.0075 * np.sin(np.pi * t) ** 1.2
    return np.maximum.reduce([z - up, lo - z, xi - ax, ax - xo])


def level_cut(bm, f):
    """Cut a mesh exactly along the zero level of a per-vertex field and keep the part where f <= 0
    (marching triangles: crossing edges are split where the field is zero, then joined across each face)."""
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    f = np.where(np.abs(f) < 1e-7, -1e-7, f)
    lay = bm.verts.layers.float.new("f")
    for vt, val in zip(bm.verts, f):
        vt[lay] = float(val)
    zero = set()
    for e in [e for e in bm.edges if (e.verts[0][lay] > 0) != (e.verts[1][lay] > 0)]:
        a, b = e.verts
        t = a[lay] / (a[lay] - b[lay])
        _, nv = bmesh.utils.edge_split(e, a, t)
        nv[lay] = 0.0
        zero.add(nv)
    for face in list(bm.faces):
        z = [vt for vt in face.verts if vt in zero]
        if len(z) == 2 and not bm.edges.get(z):
            bmesh.utils.face_split(face, z[0], z[1])
    bmesh.ops.delete(bm, geom=[fc for fc in bm.faces if max(vt[lay] for vt in fc.verts) > 0], context="FACES")
    bmesh.ops.delete(bm, geom=[vt for vt in bm.verts if not vt.link_faces], context="VERTS")
    bm.verts.layers.float.remove(lay)
    rim = {w for vt in bm.verts if vt.is_boundary for e in vt.link_edges for w in e.verts}
    bmesh.ops.remove_doubles(bm, verts=list(rim), dist=2.5e-4)  # cut points that landed on a vertex: no slivers;
    # only along the cut: elsewhere it would weld the closed lips into non-manifold edges
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])


def build_mask(head, eyes, M):
    """Mask shell cut from the sculpted face itself (its own topology, so nose and lips stay clean): exact outline
    and almond eye holes by level cut, polished, 2 mm off the face, 3.5 mm thick, chrome eye rims."""
    from scipy.ndimage import gaussian_filter1d, minimum_filter1d
    sub = head.modifiers.new("dense", "SUBSURF")
    sub.levels = 1
    dg = bpy.context.evaluated_depsgraph_get()
    face_bvh = BVHTree.FromObject(head, dg)
    me = bpy.data.meshes.new_from_object(head.evaluated_get(dg))
    head.modifiers.remove(sub)

    def front_y(x, z):  # depth of the face seen from the front; +1 where the ray slips under the chin
        hit = face_bvh.ray_cast(Vector((x, -0.5, z)), Vector((0, 1, 0)))[0]
        return hit.y if hit is not None else 1.0

    c = (0.0, 0.06)
    raw = np.array(polar_contour(lambda x, z: bool(in_mask(x, z, -1.0)) and front_y(x, z) < -0.02, c))
    r = np.hypot(raw[:, 0] - c[0], raw[:, 1] - c[1])
    R = gaussian_filter1d(minimum_filter1d(r, 9, mode="wrap"), 3, mode="wrap")  # a clean edge, never outside
    ang = np.arange(len(R)) * 2 * np.pi / len(R)
    v = verts_np(me)
    a = np.mod(np.arctan2(v[:, 2] - c[1], v[:, 0] - c[0]), 2 * np.pi)
    f = np.maximum.reduce([np.hypot(v[:, 0] - c[0], v[:, 2] - c[1]) - np.interp(a, np.r_[ang, 2 * np.pi], np.r_[R, R[0]]),
                           v[:, 1], -almond_g(v[:, 0], v[:, 2], eyes)])
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    level_cut(bm, f)
    border = np.array([vt.is_boundary for vt in bm.verts], dtype=float)
    ob = mesh_obj("GEO-mask", bm, M["chrome"])
    me = ob.data
    ed = edges_np(me)
    v = taubin(verts_np(me), ed, 1.0 - 0.7 * border, 10)  # polished: no scan ripples
    lips = (smoothstep(-0.02, -0.002, v[:, 2]) * smoothstep(0.046, 0.03, v[:, 2])
            * smoothstep(0.046, 0.026, np.abs(v[:, 0])) * smoothstep(-0.07, -0.085, v[:, 1]))
    v = relax(v, ed, lips * (1 - border), 6)  # soften the scan, keep the lips' shape
    set_verts(me, v)
    set_verts(me, v + vertex_normals(me) * 0.002)
    hv = verts_np(head.data)  # under the mask the head recedes 7 mm, so it can never show through the polished shell
    ha = np.mod(np.arctan2(hv[:, 2] - c[1], hv[:, 0] - c[0]), 2 * np.pi)
    rr = np.hypot(hv[:, 0] - c[0], hv[:, 2] - c[1]) - np.interp(ha, np.r_[ang, 2 * np.pi], np.r_[R, R[0]])
    hv[:, 1] += 0.007 * smoothstep(0.004, -0.004, rr) * (hv[:, 1] < 0)  # straight back: along normals it would fold
    set_verts(head.data, hv)
    so = ob.modifiers.new("shell", "SOLIDIFY")
    so.thickness, so.offset = 0.0035, 1.0  # no even offset: it spikes at the sharp eye corners
    vg = ob.vertex_groups.new(name="shell_thickness")  # a 3.5 mm offset folds into beads in creases tighter than that
    alae = (np.exp(-((np.abs(v[:, 0]) - 0.019) / 0.008) ** 2 - ((v[:, 2] - 0.046) / 0.011) ** 2)
            * smoothstep(-0.07, -0.085, v[:, 1]))  # the creases round the nostril wings fold the same way
    for i, w in enumerate(1.0 - 0.88 * np.maximum(lips, alae)):
        vg.add([i], float(w), "REPLACE")
    so.vertex_group, so.thickness_vertex_group = vg.name, 0.0  # so the lips get a 0.4 mm shell
    bake(ob)
    me = ob.data
    set_verts(me, taubin(verts_np(me), edges_np(me), np.ones(len(me.vertices)), 5))  # creases and cut edges: no zigzag
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.use_auto_smooth, me.auto_smooth_angle = True, math.radians(35)
    me.materials.append(M["void"])  # the eye holes' walls and the shell's back go black: deep, empty eyes
    cen = np.array([tuple(q.center) for q in me.polygons])
    nrm = np.array([tuple(q.normal) for q in me.polygons])
    walls = (almond_g(cen[:, 0], cen[:, 2], eyes) < 0.004) & (nrm[:, 1] > -0.35)
    me.polygons.foreach_set("material_index", walls.astype(int).tolist())
    hm = head.data  # the eyeballs behind the holes go black too: no gunmetal glint in the void
    hm.materials.append(M["void"])
    hc = np.array([tuple(q.center) for q in hm.polygons])
    hm.polygons.foreach_set("material_index", ((almond_g(hc[:, 0], hc[:, 2], eyes) < 0.006)
                                               & (hc[:, 1] < 0)).astype(int).tolist())
    bvh = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    for side, tag in ((1, "L"), (-1, "R")):
        rim = project_front(almond(eyes, side, n=90, grow=0.002), bvh, lift=0.0004)  # clear of the hole's wall
        tube(f"GEO-eye_rim.{tag}", rim, 0.0016, M["chrome"], cyclic=True)
    return ob, list(zip(c[0] + R * np.cos(ang), c[1] + R * np.sin(ang)))


# ---------------------------------------------------------------- v3: bonnet, three lobes, bells
CAP_C = Vector((0.0, 0.03, 0.09))  # a point inside the skull: projections onto the head start here


def azimuth(p):
    """0 toward the face (-Y), +-pi at the back of the head."""
    p = np.atleast_2d(p)
    return np.arctan2(p[:, 0] - CAP_C.x, -(p[:, 1] - CAP_C.y))


def brim_z(phi):
    """Lower edge of the bonnet: across the brow, over the temples and ears, down to the nape."""
    a = np.abs(np.mod(phi + np.pi, 2 * np.pi) - np.pi)  # any angle convention: the ring builder runs 0..2pi
    return 0.152 - 0.03 * smoothstep(0.35, 1.25, a) - 0.115 * smoothstep(1.75, 2.8, a)  # a hood at the back


def build_cap(head_bvh, offset=0.009):
    """Smooth dome over the skull: an icosphere shrunk onto the head, polished, cut along the brim line.
    Returns the single-sided outer surface (the lobes are laid onto it before it gets its thickness)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1.0)
    for vt in bm.verts:
        d = vt.co.normalized()
        hit = head_bvh.ray_cast(CAP_C, d)[0]
        vt.co = (hit + d * offset) if hit is not None else CAP_C + d * 0.09
    ob = mesh_obj("GEO-bonnet_dome", bm, None, coll="COL-helpers")
    me = ob.data
    v, ed = verts_np(me), edges_np(me)
    for clear in (offset, offset, offset, offset):  # polish the hair away, keep clear of the head
        v = relax(v, ed, np.ones(len(v)), 15)
        v = push_clear(v, head_bvh, clear, reach=0.05)
    v = relax(v, ed, np.ones(len(v)), 4)
    set_verts(me, v)
    bm = bmesh.new()
    bm.from_mesh(me)
    cen = np.array([tuple(f.calc_center_median()) for f in bm.faces])
    drop = [f for f, c in zip(bm.faces, cen) if c[2] < brim_z(azimuth(c))[0]]
    bmesh.ops.delete(bm, geom=drop, context="FACES")
    bmesh.ops.delete(bm, geom=[vt for vt in bm.verts if not vt.link_faces], context="VERTS")
    for vt in bm.verts:  # put the cut exactly on the brim line
        if vt.is_boundary:
            vt.co.z = float(brim_z(azimuth(np.array(vt.co))[0]))
    bm.to_mesh(me)
    bm.free()
    return ob


def dome_point(bvh, p, lift=0.0):
    loc, nrm, _, _ = bvh.find_nearest(Vector(p))
    return loc + nrm * lift, nrm


def sweep_path(ctrl, n):
    """Interpolating cubic spline through ctrl, resampled evenly by arc length: points, unit tangents, s in 0..1."""
    from scipy.interpolate import splev, splprep
    tck, _ = splprep(np.array(ctrl, dtype=float).T, s=0, k=3)
    dense = np.array(splev(np.linspace(0, 1, 4000), tck)).T
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))]
    s = np.linspace(0, 1, n)
    P = np.c_[[np.interp(s * arc[-1], arc, dense[:, k]) for k in range(3)]].T
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    return P, T, s, arc[-1]


def keyed(s, keys):
    """Piecewise-linear interpolation of scalars or vectors keyed on s, smoothed."""
    ks = np.array([k for k, _ in keys])
    vals = np.array([np.atleast_1d(v) for _, v in keys], dtype=float)
    out = np.c_[[np.interp(s, ks, vals[:, j]) for j in range(vals.shape[1])]].T
    from scipy.ndimage import gaussian_filter1d
    out = gaussian_filter1d(out, max(1, len(s) // 40), axis=0, mode="nearest")
    return out[:, 0] if out.shape[1] == 1 else out


def build_lobe(name, ctrl, widths, facings, s_lift, dome_bvh, n=170, m=56):
    """A flat chrome lobe swept along a spline: lens section with a central spine and raised edge lips. Below s_lift it
    is a low panel lying on the dome (the cap's own seam), above it the full horn rises free."""
    P, T, s, length = sweep_path(ctrl, n)
    w = keyed(s, widths)
    F = keyed(s, facings)
    k = smoothstep(s_lift - 0.07, s_lift + 0.07, s)
    near = 1 - k
    for i in np.nonzero(near > 0)[0]:  # the panel lies exactly on the dome: an even relief, no ripples
        P[i] = near[i] * np.array(dome_point(dome_bvh, P[i])[0]) + (1 - near[i]) * P[i]
    N = np.zeros_like(P)
    prev = None
    for i in range(n):
        f = F[i]
        if near[i] > 0:  # the panel follows the dome
            _, dn = dome_point(dome_bvh, P[i])
            f = near[i] * np.array(dn) + (1 - near[i]) * f
        nv = f - T[i] * f.dot(T[i])
        nv /= np.linalg.norm(nv)
        if prev is not None and nv.dot(prev) < 0:
            nv = -nv
        N[i] = prev = nv
    from scipy.ndimage import gaussian_filter1d
    N = gaussian_filter1d(N, 3, axis=0, mode="nearest")  # dome normals are per face: no ripples from them
    N -= T * np.sum(N * T, axis=1)[:, None]
    N /= np.linalg.norm(N, axis=1)[:, None]
    B = np.cross(T, N)
    hf = (1 - k) * 0.0035 + k * 0.26 * w
    hb = (1 - k) * 0.0018 + k * 0.17 * w
    ridge, lip = 0.06 * w * (0.2 + 0.8 * k), 0.045 * w * k  # spine and lips belong to the free horn
    th = np.linspace(0, 2 * np.pi, m, endpoint=False)
    c, sn = np.cos(th), np.sin(th)
    bm = bmesh.new()
    rings = []
    for i in range(n):
        front = sn > 0
        h = np.where(front, hf[i], hb[i]) * sn
        h = h + front * (ridge[i] * np.exp(-(c / 0.14) ** 2) + lip[i] * np.exp(-((np.abs(c) - 0.86) / 0.07) ** 2)) * sn
        h = h - near[i] * (c * w[i] / 2) ** 2 / (2 * 0.1)  # the panel bends with the dome (radius ~10 cm)
        pts = P[i] + np.outer(c * w[i] / 2, B[i]) + np.outer(h, N[i])
        rings.append([bm.verts.new(p) for p in pts])
    for a, b in zip(rings[:-1], rings[1:]):
        for j in range(m):
            bm.faces.new((a[j], a[(j + 1) % m], b[(j + 1) % m], b[j]))
    tip = bm.verts.new(P[-1] + T[-1] * 0.002)
    base = bm.verts.new(P[0] - T[0] * 0.001)
    for j in range(m):
        bm.faces.new((rings[-1][j], rings[-1][(j + 1) % m], tip))
        bm.faces.new((rings[0][(j + 1) % m], rings[0][j], base))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = mesh_obj(name, bm, None, coll="COL-helpers")
    free = s >= s_lift - 0.04  # the free part's spine and widths, kept for the animation rig
    cu = bpy.data.curves.new("CRV-" + name[4:], "CURVE")
    sp = cu.splines.new("POLY")
    sp.points.add(int(free.sum()) - 1)
    for q, c_ in zip(sp.points, P[free]):
        q.co = (*c_, 1.0)
    crv = link(bpy.data.objects.new("CRV-" + name[4:], cu), "COL-helpers")
    crv["widths"] = w[free].tolist()
    return ob, P[-1], T[-1]


def join_meshes(name, obs, mat, coll="COL-jester"):
    bm = bmesh.new()
    for o in obs:
        me = o.data.copy()
        me.transform(o.matrix_world)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    return mesh_obj(name, bm, mat, coll=coll)


def fuse(name, shell, lobes, mat, voxel=0.0008):
    """One cast piece: voxel union of the cap shell and the lobes, then fillets where they meet (nothing glued on)."""
    ob = join_meshes(name, [shell] + lobes, mat)
    rm = ob.modifiers.new("cast", "REMESH")
    rm.mode, rm.voxel_size, rm.adaptivity, rm.use_smooth_shade = "VOXEL", voxel, 0.0, True
    bake(ob)
    me = ob.data
    v, ed = verts_np(me), edges_np(me)
    dg = bpy.context.evaluated_depsgraph_get()
    cap_bvh = BVHTree.FromObject(shell, dg)
    lobe_bvhs = [BVHTree.FromObject(o, dg) for o in lobes]
    dc = np.array([cap_bvh.find_nearest(Vector(p), 0.05)[3] or 0.05 for p in v])
    dl = np.min([[b.find_nearest(Vector(p), 0.05)[3] or 0.05 for p in v] for b in lobe_bvhs], axis=0)
    fillet = smoothstep(0.006, 0.0015, np.maximum(dc, dl))
    v = relax(v, ed, fillet, 6)
    v = taubin(v, ed, np.ones(len(v)), 3)  # no voxel steps
    set_verts(me, v)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    for o in [shell] + lobes:
        bpy.data.objects.remove(o)
    return ob


def bead_row(name, pts, r, mat):
    bm = bmesh.new()
    for p in pts:
        bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=r, matrix=Matrix.Translation(p))
    return mesh_obj(name, bm, mat)


def build_brim(dome, M):
    """Rolled band along the brim with a row of aged-gold beads above it."""
    bvh = BVHTree.FromObject(dome, bpy.context.evaluated_depsgraph_get())

    def ring(dz, out, step):
        pts = []
        for phi in np.arange(0, 2 * np.pi, step):
            d = Vector((math.sin(phi), -math.cos(phi), 0.0))
            z = float(brim_z(np.array([phi]))[0]) + dz
            start = Vector((CAP_C.x, CAP_C.y, z)) + d * 0.3
            hit, nrm, _, _ = bvh.ray_cast(start, -d)
            if hit is not None:
                pts.append(hit + nrm * out)
        return pts

    band = ring(0.0015, 0.001, 2 * math.pi / 220)
    tube("GEO-brim_band", band, 0.0055, M["chrome"], cyclic=True)  # thick enough to cover the cast edge
    beads = ring(0.0118, 0.0006, 2 * math.pi / 130)
    bead_row("GEO-brim_beads", beads, 0.0019, M["gold"])


def build_bell(name, centre, r, M):
    """Jingle bell: thin sphere shell with the slot underneath, gold equator band, hanging loop."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=r)
    ob = mesh_obj(name, bm, M["chrome"])
    so = ob.modifiers.new("shell", "SOLIDIFY")
    so.thickness, so.offset = 0.09 * r, -1.0
    bake(ob)
    slot = prism(name + "_slot", [[(-1.2 * r, -0.08 * r), (1.2 * r, -0.08 * r), (1.2 * r, 0.08 * r),
                                   (-1.2 * r, 0.08 * r)]], -1.2 * r, -0.28 * r)
    slot.rotation_euler = (math.pi / 2, 0, 0)  # prism runs along y: turn it so the slot cuts the lower half
    bpy.context.view_layer.update()
    sm = slot.data
    sm.transform(slot.matrix_world)
    slot.matrix_world = Matrix.Identity(4)
    boolean(ob, slot, "DIFFERENCE")
    bpy.data.objects.remove(slot)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.use_auto_smooth, ob.data.auto_smooth_angle = True, math.radians(40)
    band = [Vector((math.cos(a) * r * 1.005, math.sin(a) * r * 1.005, 0.0))
            for a in np.linspace(0, 2 * math.pi, 72, endpoint=False)]
    tube(name + "_band", band, 0.075 * r, M["gold"], cyclic=True)
    loop = [Vector((math.cos(a) * 0.22 * r, 0.0, r + 0.2 * r + math.sin(a) * 0.22 * r))
            for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
    tube(name + "_loop", loop, 0.05 * r, M["chrome"], cyclic=True)
    for o in (ob, bpy.data.objects[name + "_band"], bpy.data.objects[name + "_loop"]):
        o.location = Vector(centre)
    return ob


def build_bonnet(head, mask, M):
    me = head.data
    head_bvh = BVHTree.FromPolygons([tuple(x.co) for x in me.vertices], [tuple(f.vertices) for f in me.polygons])
    dome = build_cap(head_bvh)
    dome_bvh = BVHTree.FromObject(dome, bpy.context.evaluated_depsgraph_get())

    def on(x, y, z, lift=0.0):
        return tuple(dome_point(dome_bvh, (x, y, z), lift)[0])

    up, front = (0, 0, 1), (0, -1, 0)
    centre_ctrl = [on(0, -0.09, 0.168), on(0, -0.075, 0.203), (0, -0.05, 0.245), (0, -0.022, 0.29),
                   (0.004, -0.004, 0.335), (0.014, -0.022, 0.366), (0.03, -0.055, 0.372), (0.044, -0.083, 0.356),
                   (0.054, -0.1, 0.332)]
    lobes = [build_lobe("GEO-lobe_centre", centre_ctrl,
                        [(0, 0.05), (0.3, 0.068), (0.55, 0.062), (0.8, 0.04), (1.0, 0.009)],
                        [(0, front), (0.62, front), (0.8, (0, -0.6, -0.8)), (1.0, (0, 0, -1))], 0.24, dome_bvh)]
    tips = [(lobes[0][1], lobes[0][2], 0.013)]
    for sx, tag in ((1, "L"), (-1, "R")):
        ctrl = [on(sx * 0.076, -0.045, 0.153), on(sx * 0.082, -0.012, 0.183), (sx * 0.1, 0.018, 0.222),
                (sx * 0.135, 0.038, 0.262), (sx * 0.175, 0.048, 0.278), (sx * 0.207, 0.05, 0.255),
                (sx * 0.222, 0.048, 0.21), (sx * 0.225, 0.045, 0.16), (sx * 0.221, 0.042, 0.125)]
        lb = build_lobe(f"GEO-lobe.{tag}", ctrl, [(0, 0.058), (0.28, 0.082), (0.55, 0.078), (0.8, 0.048), (1.0, 0.011)],
                        [(0, front), (1.0, front)], 0.2, dome_bvh)
        lobes.append(lb)
        tips.append((lb[1], lb[2], 0.022))
    shell = dome.copy()
    shell.data = dome.data.copy()
    bpy.data.collections["COL-helpers"].objects.link(shell)
    so = shell.modifiers.new("shell", "SOLIDIFY")
    so.thickness, so.offset, so.use_even_offset = 0.0035, -1.0, True
    bake(shell)
    build_brim(dome, M)
    bonnet = fuse("GEO-bonnet", shell, [lb[0] for lb in lobes], M["engraved"])
    bpy.data.objects.remove(dome)
    for i, (tip, tan, r) in enumerate(tips):
        tag = ("centre", "L", "R")[i]
        centre = Vector(tip) + Vector((0, 0, -(r * 1.45 + 0.002)))
        build_bell(f"GEO-bell_{tag}", centre, r, M)
    return bonnet


# ---------------------------------------------------------------- v3: filigree
def curve_xz(ctrl, n=60):
    P, T, _, _ = sweep_path([(x, 0.0, z) for x, z in ctrl], n)
    return [(q[0], q[2]) for q in P], np.array((T[-1][0], T[-1][2]))


def scroll(ctrl, r0, r1, turns, ccw):
    """A line ending in a spiral curl that continues it smoothly (XZ)."""
    pts, d = curve_xz(ctrl)
    d /= np.linalg.norm(d)
    a0 = math.atan2(-d[0], d[1]) if ccw else math.atan2(d[0], -d[1])
    c = np.array(pts[-1]) - r0 * np.array([math.cos(a0), math.sin(a0)])
    a = a0 + (1 if ccw else -1) * np.linspace(0, 2 * np.pi * turns, int(48 * turns))
    r = np.linspace(r0, r1, len(a))
    return pts + list(zip(c[0] + r * np.cos(a), c[1] + r * np.sin(a)))[1:]


def build_filigree(mask, outline, eyes, M):
    """Raised aged-gold scrollwork on the mask (brows, forehead fleur, cheeks, under the eyes) and a piped edge."""
    bvh = BVHTree.FromObject(mask, bpy.context.evaluated_depsgraph_get())
    ez = eyes["center"][1]
    half = {"brow": scroll([(0.011, ez + 0.013), (0.025, ez + 0.019), (0.042, ez + 0.019), (0.055, ez + 0.014)],
                           0.006, 0.0015, 1.3, True),
            "cheek": scroll([(0.056, ez + 0.004), (0.058, ez - 0.012), (0.05, ez - 0.026), (0.038, ez - 0.032)],
                            0.006, 0.0015, 1.2, False),
            "fleur": scroll([(0.0, ez + 0.016), (0.008, ez + 0.025), (0.019, ez + 0.033), (0.025, ez + 0.041)],
                            0.005, 0.0013, 1.25, True),
            "lid": curve_xz([(0.016, ez - 0.012), (0.03, ez - 0.0125), (0.045, ez - 0.009), (0.054, ez - 0.003)])[0]}
    for name, pts in half.items():
        for sx, tag in ((1, "L"), (-1, "R")):
            tube(f"GEO-filigree_{name}.{tag}", project_front([(sx * x, z) for x, z in pts], bvh, 0.0005),
                 0.00075, M["gold"])
    c = np.array([0.0, 0.06])
    edge = [tuple(c + (np.array(q) - c) * (1 - 0.0028 / np.linalg.norm(np.array(q) - c))) for q in outline]
    tube("GEO-mask_piping", project_front(edge, bvh, 0.0006), 0.0011, M["gold"], cyclic=True)


# ---------------------------------------------------------------- v3: neck, torso, pleated ruff
def loft(name, sections, mat, coll="COL-jester"):
    """Surface through closed rings of equal size (top to bottom); the bottom ring is capped."""
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in sec] for sec in sections]
    n = len(sections[0])
    for a, b in zip(rings[:-1], rings[1:]):
        for j in range(n):
            bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return mesh_obj(name, bm, mat, coll=coll)


def superellipse(rx, ry, z, n, e=2.0, cy=0.0, mod=None):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    k = mod(t) if mod is not None else 1.0
    return np.c_[k * rx * np.sign(c) * np.abs(c) ** (2 / e), cy + k * ry * np.sign(s) * np.abs(s) ** (2 / e),
                 np.full(n, z)]


def neck_frame(head):
    """Neck radius and centre: taken from its width and its front (the hair at the back hangs this low too)."""
    v = verts_np(head.data)
    sl = v[np.abs(v[:, 2] + 0.094) < 0.004]
    rx = float(np.abs(sl[:, 0]).max())
    return rx, float(sl[:, 1].min()) + rx, rx


def build_body(head, M):
    """Fluted gunmetal neck (a gorget), sloping shoulders and chest, chrome V plate on the sternum."""
    rx, cy, ry = neck_frame(head)
    flutes = lambda t: 1 + 0.03 * np.cos(28 * t)
    neck = loft("GEO-neck", [superellipse(rx * 0.96 * f, ry * 0.96 * f, z, 224, 2.0, cy, flutes)
                             for z, f in ((-0.085, 1.0), (-0.11, 1.0), (-0.135, 1.03), (-0.16, 1.12))], M["gunmetal"])
    neck.modifiers.new("sub", "SUBSURF").levels = 1
    bake(neck)
    secs = [(-0.105, 0.056, 0.055, 2.0), (-0.13, 0.11, 0.075, 2.2), (-0.155, 0.17, 0.09, 2.5),
            (-0.18, 0.2, 0.1, 2.6), (-0.215, 0.208, 0.104, 2.7), (-0.28, 0.2, 0.104, 2.6),
            (-0.38, 0.188, 0.1, 2.5), (-0.6, 0.18, 0.098, 2.4), (-0.95, 0.18, 0.098, 2.4)]  # a bust, on into the mist
    torso = loft("GEO-torso", [superellipse(a, b, z, 160, e, cy) for z, a, b, e in secs], M["gunmetal"])
    torso.modifiers.new("sub", "SUBSURF").levels = 2
    bake(torso)
    torso.data.polygons.foreach_set("use_smooth", [True] * len(torso.data.polygons))
    bvh = BVHTree.FromObject(torso, bpy.context.evaluated_depsgraph_get())
    for k, (top, tip) in enumerate((((0.105, -0.17), (0.0, -0.34)), ((0.085, -0.175), (0.0, -0.31)))):
        for sx, tag in ((1, "L"), (-1, "R")):
            line = [(sx * (top[0] + (tip[0] - top[0]) * t), top[1] + (tip[1] - top[1]) * t) for t in np.linspace(0, 1, 40)]
            tube(f"GEO-chest_piping{k}.{tag}", project_front(line, bvh, 0.001), 0.0016 - 0.0004 * k, M["gold"])
    return cy


def ruff_layer(bm, n, r_in, z0, length, amp, e0, e1, phase, cy, squash=0.84, sub=8, nr=26):
    """One layer of the ruff: a flaring band folded into n deep pleats, each crest running out to a point."""
    m = n * sub
    q = (np.arange(m) / sub) % 1.0
    crest = np.abs(2 * q - 1)  # 1 on a crest, 0 in a valley
    fold = 2 * crest - 1
    th = 2 * np.pi * (np.arange(m) + phase * sub) / m
    u = np.linspace(0, 1, nr)
    e = np.radians(e0 + (e1 - e0) * u ** 1.3)
    cols = []
    for k in range(m):
        radial = np.array([math.sin(th[k]), -math.cos(th[k]) * squash, 0.0])
        radial /= np.linalg.norm(radial)
        tang = np.cross((0, 0, 1), radial)
        dirs = np.cos(e)[:, None] * radial + np.sin(e)[:, None] * np.array([0, 0, 1.0])
        L = length * (0.78 + 0.22 * crest[k] ** 2)
        c = np.array([0, cy, z0]) + radial * r_in + np.r_[[np.zeros(3)], np.cumsum(dirs[1:] * L / (nr - 1), axis=0)]
        nrm = np.cross(dirs, tang)
        cols.append([bm.verts.new(p) for p in c + (amp * u ** 0.8 * fold[k])[:, None] * nrm])
    for k in range(m):
        a, b = cols[k], cols[(k + 1) % m]
        for i in range(nr - 1):
            bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))


def build_ruff(cy, M):
    """Three stacked pleated layers of chrome, wider than the shoulders, rising to just under the chin."""
    bm = bmesh.new()
    ruff_layer(bm, 20, 0.045, -0.132, 0.19, 0.018, 14, -36, 0.0, cy)
    ruff_layer(bm, 18, 0.043, -0.112, 0.14, 0.016, 34, -14, 0.5, cy)
    ruff_layer(bm, 16, 0.040, -0.094, 0.09, 0.012, 66, 24, 0.25, cy)
    ob = mesh_obj("GEO-ruff", bm, M["chrome"])
    ob.modifiers.new("sub", "SUBSURF").levels = 1
    so = ob.modifiers.new("plate", "SOLIDIFY")
    so.thickness, so.offset = 0.0016, 0.0
    bake(ob)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    return ob


# ---------------------------------------------------------------- v3: studio and cameras
def studio(c=Vector((0.0, 0.02, 0.10))):
    # HDRI (Poly Haven, CC0): only its lights reach the reflections; the camera sees black
    studio_world(BASE / "monochrome_studio_02_2k.hdr", rot_deg=-125)

    def at(az, el, dist):
        az, el = math.radians(az), math.radians(el)
        return c + dist * Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))

    emitter("LGT-softbox_key", (1.2, 0.9), at(-115, 35, 1.1), c, 1.6)
    emitter("LGT-softbox_front", (0.8, 0.6), at(-80, 18, 1.7), c, 0.6)
    emitter("LGT-strip_side.L", (0.10, 1.8), at(-170, 5, 1.0), c, 5.0)
    emitter("LGT-strip_side.R", (0.10, 1.8), at(-10, 5, 1.0), c, 5.0)
    emitter("LGT-strip_rim.L", (0.06, 1.6), at(140, 10, 0.9), c, 14.0)
    emitter("LGT-strip_rim.R", (0.06, 1.6), at(40, 10, 0.9), c, 14.0)
    emitter("LGT-strip_top", (1.4, 0.10), c + Vector((0.0, 0.05, 1.0)), c, 6.0)
    emitter("LGT-softbox_floor", (1.2, 0.6), at(-90, -40, 1.2), c, 0.15)
    emitter("BG-glow", (1.8, 2.4), c + Vector((0.0, 2.4, 0.0)), c, 0.015, cam_visible=True)
    smoke_card("FX-smoke_back", (2.4, 1.1), (0.0, 0.7, -0.32), 0.22, 1.7)
    smoke_card("FX-smoke_front", (1.4, 0.7), (0.0, -0.4, -0.42), 0.26, 4.2)


def smoke_card(name, size, loc, strength, seed):
    """Low drifting mist, as on the sheet: an additive noise card, denser at the bottom (no costly volume)."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    ob = mesh_obj(name, bm, smooth=False, coll="COL-lights")
    ob.scale, ob.location, ob.rotation_euler = (size[0], size[1], 1), loc, (math.pi / 2, 0, 0)
    m = bpy.data.materials.new("MAT_" + name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    tc = node(nt, "ShaderNodeTexCoord", (-1000, 0))
    nz = node(nt, "ShaderNodeTexNoise", (-800, 0), noise_dimensions="4D")
    nz.inputs["W"].default_value, nz.inputs["Scale"].default_value = seed, 2.6
    nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = 8.0, 0.62
    nz.inputs["Distortion"].default_value = 0.9
    sep = node(nt, "ShaderNodeSeparateXYZ", (-800, -250))
    nt.links.new(tc.outputs["Generated"], nz.inputs["Vector"])
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wisps = math_node(nt, "POWER", math_node(nt, "MAXIMUM", math_node(nt, "SUBTRACT", nz.outputs["Fac"], 0.42), 0.0), 1.6)
    low = math_node(nt, "POWER", math_node(nt, "SUBTRACT", 1.0, sep.outputs["Y"]), 1.8)
    side = math_node(nt, "SINE", math_node(nt, "MULTIPLY", sep.outputs["X"], math.pi))
    em = node(nt, "ShaderNodeEmission", (-150, 0))
    em.inputs["Color"].default_value = (0.86, 0.84, 0.8, 1)
    nt.links.new(math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", wisps, low), side),
                           strength * 12), em.inputs["Strength"])
    add = node(nt, "ShaderNodeAddShader", (50, 0))
    nt.links.new(node(nt, "ShaderNodeBsdfTransparent", (-150, -200)).outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    ob.data.materials.append(m)
    ob.visible_shadow = ob.visible_glossy = ob.visible_diffuse = ob.visible_transmission = False
    return ob


VIEWS = {  # name: (yaw deg, lens, frame bottom z, frame height, camera z, res, focus)
    "front": (0, 85, -0.30, 0.74, 0.05, (1080, 1350)),
    "three_quarter": (35, 85, -0.30, 0.74, 0.05, (1080, 1350)),
    "profile": (-90, 85, -0.30, 0.74, 0.05, (1080, 1350)),
    "face": (18, 105, -0.07, 0.30, 0.09, (1080, 1350)),
    "full": (0, 70, -0.42, 0.90, 0.02, (1080, 1350)),
    "hero_916": (22, 85, -0.50, 0.95, 0.0, (1080, 1920)),
}


def cameras(focus):
    for name, (yaw, lens, bottom, fh, cz, res) in VIEWS.items():
        cd = bpy.data.cameras.new("CAM-" + name)
        cd.lens, cd.sensor_fit = lens, "AUTO"
        cd.dof.use_dof, cd.dof.aperture_fstop = True, 11.0
        cam = link(bpy.data.objects.new("CAM-" + name, cd), "COL-cameras")
        aspect_h = fh if res[1] >= res[0] else fh * res[0] / res[1]
        dist = aspect_h / 2 / (18 / lens)
        a = math.radians(yaw)
        t = Vector((0.0, 0.02, cz))
        cam.location = t + Vector((math.sin(a) * dist, -math.cos(a) * dist, 0))
        look_at(cam, t)
        cd.shift_y = (bottom + fh / 2 - cz) / aspect_h
        cd.dof.focus_distance = (Vector(focus) - cam.location).length
        cam["res"] = res
    bpy.context.scene.camera = bpy.data.objects["CAM-hero_916"]


def render_view(name, path, scale=0.5, samples=64):
    sc = bpy.context.scene
    cam = bpy.data.objects["CAM-" + name]
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = cam["res"]
    sc.render.resolution_percentage = int(scale * 100)
    sc.cycles.samples = samples
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- main
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fetch_base()
    for name in ("COL-jester", "COL-lights", "COL-cameras", "COL-helpers"):
        link_coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(link_coll)
    bpy.data.collections["COL-helpers"].hide_render = True
    M = materials()
    src = import_bust()
    head_src = src.copy()
    straighten(head_src)
    head, eyes, proxy = build_head(head_src, M)
    mask, outline = build_mask(head, eyes, M)
    sink_sockets(head, eyes, M)
    print("EYES", eyes)
    build_filigree(mask, outline, eyes, M)
    build_bonnet(head, mask, M)
    build_ruff(build_body(head, M), M)

    studio()
    cameras(focus=(0.0, eyes["y"], eyes["center"][1]))
    render_settings(final=False)
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "jester3d.blend"))
    if MODE == "preview":
        OUT.parent.mkdir(parents=True, exist_ok=True)
        for v in (ARGS[2].split(",") if len(ARGS) > 2 else ["hero_916"]):
            render_view(v, f"{OUT}_{v}.png")


if __name__ == "__main__":
    main()
