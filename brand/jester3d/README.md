# 3D chrome Jester: candidate v3 (built from the owner's reference sheet)

**Status: candidate, not official.** The official Jester (two points, `brand/jester/`) and the frozen outro stay as
they are until the owner approves this design. On approval, `BRAND_BIBLE.md` §1 must change: it says "exactly two
points", and it forbids bells and a body. This design has three lobes with jingle bells, a ruff and a bust.

Art reference: `reference/jester_reference_sheet.png` (the owner's sheet, 19/12/2026) and its crops. Built to the brief
"PROJET : THE JESTER — création d'un personnage 3D professionnel": royal Venetian jester mask, sculpted face, deep black
almond eyes, filigree, domed bonnet, three curved lobes with a spine and raised edges, metal bells, pleated chrome ruff,
fluted gunmetal neck, polished chrome, black gunmetal and a touch of aged gold, black studio with strips and mist.

## How it is made (and its honest limits)

- **Face**: a real sculpted head (Poly Haven bust, below), straightened, made symmetrical, given mask proportions
  (tapered jaw, pointed chin, mouth corners lifted). The mask is cut from that face's own topology (level-set cut:
  exact outline and almond eye holes), polished, 2 mm off the face and 3.5 mm thick. Behind the holes: a matte black
  void.
- **Bonnet and lobes**: one cast piece. A dome shrunk onto the skull, three lobes swept along splines (lens section,
  spine, raised edges; their roots run down the dome to the brim as low panels), fused by voxel union with fillets.
- **Ruff**: three accordion-pleated layers whose crests run out to points. Neck, shoulders and torso are lofts.
- **Ornaments**: gold scrollwork and piping projected onto the mask, a beaded brim, engraved rinceau on the bonnet.
- **Limit**: no hand sculpting with brushes here (no tablet, scripts only). The organic detail comes from the CC0
  sculpted bust; everything else is procedural modelling and scripted "sculpt" operations (smoothing, offsets,
  fillets). A sculptor could push the face further in Blender from `jester3d.blend`.

## Rebuild (free, no credits)

    python3 brand/jester3d/make_engraving.py                         # engraving.png (rinceau + card suits)
    blender -b -P brand/jester3d/build_jester.py -- build              # jester3d.blend, about 1 min
    blender -b -P brand/jester3d/build_jester.py -- preview /tmp/p face,front   # + quick QA renders
    blender -b brand/jester3d/jester3d.blend -P brand/jester3d/render_views.py  # renders/v3/, about 1 h
    blender -b brand/jester3d/jester3d.blend -P brand/jester3d/make_anim_version.py
                                                                     # jester3d_anim.blend + .glb

Blender 4.0, Cycles on CPU (4 cores). This build has no OpenImageDenoise: finals use 384 samples, then OpenCV
non-local means. Needs numpy and scipy in Blender's Python. If a build stalls (a BLAS thread deadlock was seen once),
run it with `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1` in front. The `.blend` and `.glb` files are gitignored (rebuildable).

Scene organisation: `COL-jester` (GEO- meshes, MAT- materials), `COL-lights` (LGT- strips and softboxes, FX- mist
cards), `COL-cameras` (CAM-front, three_quarter, profile, face, full, hero_916), `COL-helpers` (hidden: lobe spines).

Animation version: about 180k triangles, armature `ARM-jester` (root, spine, neck, head; a 4-bone chain per lobe; one
bone per bell), automatic weights from the lobe spines, a 5 s test idle (head look-around, lobes and bells follow late).

## Sources (all CC0)

- Base mesh: [Marble Bust 01](https://polyhaven.com/a/marble_bust_01), Rico Cilliers, Poly Haven, CC0.
- Reflections: HDRI [Monochrome Studio 02](https://polyhaven.com/a/monochrome_studio_02), Grzegorz Wronkowski,
  Poly Haven, CC0. Only its lights are kept; the camera sees black.
- Everything else (mask, bonnet, lobes, bells, ruff, body, filigree, engraving, lights, mist) is generated here.

This is a 3D render, not an archive photograph: never present it as a real document.
