"""Animation-ready version of the v3 Jester: light meshes, one armature, skinned, with a short test idle.

    blender -b brand/jester3d/jester3d.blend -P brand/jester3d/make_anim_version.py

Writes brand/jester3d/jester3d_anim.blend and jester3d_anim.glb (gitignored: rebuild them with this script).
Rig: root > spine > neck > head; each lobe is a 4-bone chain off the head (its free part only: the panel on the dome
moves with the head) and each bell hangs from the last bone of its lobe. Weights are computed from the lobe spines
that build_jester.py keeps as CRV-lobe* helper curves.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_jester import bake, link, smoothstep, verts_np  # noqa: E402

FACES = {"GEO-bonnet": 30000, "GEO-ruff": 12000, "GEO-mask": 16000, "GEO-head_core": 6000, "GEO-torso": 3000,
         "GEO-brim_beads": 2000, "GEO-neck": 1500}  # polygons (quads, except the mask): ~150k triangles in all
LOBES = {"centre": "CRV-lobe_centre", "L": "CRV-lobe.L", "R": "CRV-lobe.R"}
CHAIN = 4


def lighten():
    """Curves become meshes (low bevel resolution); dense meshes are decimated to a real-time budget."""
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in [o for o in bpy.data.objects if o.type == "CURVE" and o.name.startswith("GEO-")]:
        ob.data.bevel_resolution, ob.data.resolution_u = 1, 2
        dg.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        name, coll, mw = ob.name, ob.users_collection[0], ob.matrix_world.copy()
        bpy.data.objects.remove(ob)
        new = bpy.data.objects.new(name, me)
        coll.objects.link(new)
        new.matrix_world = mw  # bell bands and loops hang from their bell: local coordinates
    for name, target in FACES.items():
        ob = bpy.data.objects[name]
        if len(ob.data.polygons) > target:
            dec = ob.modifiers.new("lod", "DECIMATE")
            dec.ratio = target / len(ob.data.polygons)
            bake(ob)
    for ob in [o for o in bpy.data.objects if o.name.startswith("GEO-bell_") and o.type == "MESH"]:
        if len(ob.data.polygons) > 1000:
            dec = ob.modifiers.new("lod", "DECIMATE")
            dec.ratio = 1000 / len(ob.data.polygons)
            bake(ob)


def spine(curve_name):
    ob = bpy.data.objects[curve_name]
    pts = np.array([tuple(p.co)[:3] for p in ob.data.splines[0].points])
    return pts, np.array(ob["widths"])


def build_rig(cy):
    arm = bpy.data.armatures.new("ARM-jester")
    rig = link(bpy.data.objects.new("ARM-jester", arm))
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.edit_bones

    def bone(name, head, tail, parent=None):
        b = eb.new(name)
        b.head, b.tail = Vector(head), Vector(tail)
        if parent:
            b.parent = eb[parent]
            b.use_connect = (b.parent.tail - b.head).length < 1e-6
        return b

    bone("root", (0, cy, -0.46), (0, cy, -0.30))
    bone("spine", (0, cy, -0.30), (0, cy, -0.12), "root")
    bone("neck", (0, cy, -0.12), (0, cy, -0.06), "spine")
    bone("head", (0, cy, -0.06), (0, cy, 0.22), "neck")
    chains = {}
    for tag, crv in LOBES.items():
        pts, _ = spine(crv)
        idx = np.linspace(0, len(pts) - 1, CHAIN + 1).round().astype(int)
        parent = "head"
        for k in range(CHAIN):
            parent = bone(f"lobe_{tag}.{k + 1}", pts[idx[k]], pts[idx[k + 1]], parent).name
        bell = bpy.data.objects[f"GEO-bell_{tag}"]
        bone(f"bell_{tag}", pts[-1], tuple(bell.location), parent)
        chains[tag] = pts
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig, chains


def weight(ob, groups):
    """groups: {bone: per-vertex weights}; adds the vertex groups and the armature deform."""
    for b, w in groups.items():
        vg = ob.vertex_groups.get(b) or ob.vertex_groups.new(name=b)
        w = np.broadcast_to(np.asarray(w, dtype=float), (len(ob.data.vertices),))
        for i in np.nonzero(w > 1e-3)[0]:
            vg.add([int(i)], float(w[i]), "REPLACE")


def skin(rig, chains):
    for ob in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("GEO-")]:
        n = ob.name
        if n.startswith("GEO-bell_"):
            weight(ob, {f"bell_{n[len('GEO-bell_'):].split('_')[0]}": 1.0})
        elif n in ("GEO-torso", "GEO-ruff") or n.startswith("GEO-chest"):
            weight(ob, {"spine": 1.0})
        elif n == "GEO-neck":
            weight(ob, {"neck": 1.0})
        elif n == "GEO-bonnet":
            v = verts_np(ob.data)
            best_d = np.full(len(v), np.inf)
            best = {}
            for tag, pts in chains.items():
                dense = np.array([np.interp(np.linspace(0, 1, 200), np.linspace(0, 1, len(pts)), pts[:, k])
                                  for k in range(3)]).T
                d, t = np.full(len(v), np.inf), np.zeros(len(v))
                for j0 in range(0, len(v), 20000):
                    dd = np.linalg.norm(v[j0:j0 + 20000, None, :] - dense[None], axis=2)
                    d[j0:j0 + 20000], t[j0:j0 + 20000] = dd.min(1), dd.argmin(1) / 199
                best[tag] = (d, t)
                best_d = np.minimum(best_d, d)
            groups = {"head": np.ones(len(v))}
            for tag, (d, t) in best.items():
                mine = (d <= best_d) & (d < 0.05)
                wl = mine * smoothstep(0.0, 0.18, t)  # the root of each lobe stays with the head
                groups["head"] = groups["head"] - wl
                centres = (np.arange(CHAIN) + 0.5) / CHAIN
                hats = np.clip(1 - np.abs(t[:, None] - centres[None]) * CHAIN, 0, 1)
                hats[t < centres[0], 0], hats[t > centres[-1], -1] = 1, 1
                hats /= hats.sum(1, keepdims=True)
                for k in range(CHAIN):
                    groups[f"lobe_{tag}.{k + 1}"] = wl * hats[:, k]
            weight(ob, groups)
        else:
            weight(ob, {"head": 1.0})
        mod = ob.modifiers.new("rig", "ARMATURE")
        mod.object = rig
        mw = ob.matrix_world.copy()  # bell bands and loops were children of their bell: keep them on it
        ob.parent = rig
        ob.matrix_world = mw


def idle(rig, frames=120):
    """Test cycle: a slow look-around; the lobes follow late and the bells swing (secondary motion)."""
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end, sc.render.fps = 1, frames, 24
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"
    for f in range(1, frames + 1, 4):
        ph = 2 * math.pi * (f - 1) / frames
        head = rig.pose.bones["head"]
        head.rotation_euler = (math.radians(3) * math.sin(2 * ph), 0, math.radians(7) * math.sin(ph))
        head.keyframe_insert("rotation_euler", frame=f)
        for tag in LOBES:
            for k in range(CHAIN):
                pb = rig.pose.bones[f"lobe_{tag}.{k + 1}"]
                lag = ph - 0.45 * (k + 1)
                pb.rotation_euler = (math.radians(2.5 + k) * math.sin(2 * lag), 0, math.radians(3 + 1.5 * k) * math.sin(lag))
                pb.keyframe_insert("rotation_euler", frame=f)
            pb = rig.pose.bones[f"bell_{tag}"]
            pb.rotation_euler = (math.radians(12) * math.sin(2 * (ph - 2.4)), 0, math.radians(8) * math.sin(ph - 2.4))
            pb.keyframe_insert("rotation_euler", frame=f)


def main():
    neck = bpy.data.objects["GEO-neck"]
    cy = float(np.mean([(neck.matrix_world @ Vector(c)).y for c in neck.bound_box]))
    lighten()
    rig, chains = build_rig(cy)
    skin(rig, chains)
    idle(rig)
    for c in ("COL-helpers",):
        for o in list(bpy.data.collections[c].objects):
            bpy.data.objects.remove(o)
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "jester3d_anim.blend"))
    bpy.ops.object.select_all(action="DESELECT")
    for o in bpy.data.collections["COL-jester"].objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(HERE / "jester3d_anim.glb"), export_format="GLB", use_selection=True,
                              export_animations=True, export_skins=True, export_cameras=False, export_lights=False)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects
               if o.type == "MESH" and o.name.startswith("GEO-"))
    print("ANIM triangles", tris, "bones", len(rig.data.bones))


main()
