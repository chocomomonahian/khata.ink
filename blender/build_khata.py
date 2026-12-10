"""
khata. — procedural notebook model.

Run headless:
    /Applications/Blender.app/Contents/MacOS/Blender --background --python blender/build_khata.py

Outputs:
    public/models/khata.glb          Draco-compressed GLB
    public/textures/paper_normal.png  tileable paper-grain normal map (encoded to KTX2 afterwards)
    blender/out/preview.png           Cycles preview render

Coordinate notes (Blender is Z-up, glTF is Y-up; the exporter converts):
    X = width, Z = height, -Y = front.  So the front cover faces +Z in three.js.

Node names the web app relies on:
    CoverBack, Spine, PageBlock, WritingPage, CoverFront (origin = hinge, rotate about Z / three Y)
"""
import math
import os

import bmesh
import bpy
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_GLB = os.path.join(ROOT, "public", "models", "khata.glb")
OUT_NORMAL = os.path.join(ROOT, "public", "textures", "paper_normal.png")
OUT_PREVIEW = os.path.join(ROOT, "blender", "out", "preview.png")
for p in (OUT_GLB, OUT_NORMAL, OUT_PREVIEW):
    os.makedirs(os.path.dirname(p), exist_ok=True)

# ---- dimensions (metres, roughly A5) ---------------------------------------
W, H = 0.148, 0.210          # cover width / height
TC = 0.0016                  # cover board thickness (softcover)
TP = 0.0095                  # page block thickness
T = TP + 2 * TC              # total thickness
R = 0.006                    # corner radius
INSET = 0.0025               # page block inset from cover edges

# ---- reset -----------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name, rgb, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    return m


MAT_COVER = material("Cover", (0.05, 0.12, 0.42), 0.82)
MAT_PAPER = material("Paper", (0.86, 0.84, 0.80), 0.95)
MAT_PAGE = material("Page", (0.05, 0.12, 0.42), 0.9)


def rounded_outline(w, h, r, seg=8, round_left=True):
    """2D rounded rectangle in the XZ plane, counter-clockwise.
    round_left=False keeps the spine-side corners square."""
    pts = []
    corners = [
        (w / 2 - r, -h / 2 + r, -90, True),
        (w / 2 - r, h / 2 - r, 0, True),
        (-w / 2 + r, h / 2 - r, 90, round_left),
        (-w / 2 + r, -h / 2 + r, 180, round_left),
    ]
    for cx, cz, start, rounded in corners:
        if rounded:
            for i in range(seg + 1):
                a = math.radians(start + 90 * i / seg)
                pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
        else:
            a = math.radians(start + 45)
            pts.append((cx + r * math.copysign(1, math.cos(a)), cz + r * math.copysign(1, math.sin(a))))
    return pts


def slab(name, outline, y0, y1, mat, uv_w, uv_h, uv_x0=0.0):
    """Extrude a 2D outline between y0 (front) and y1 (back). Planar UVs on XZ."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    front = [bm.verts.new((x, y0, z)) for x, z in outline]
    back = [bm.verts.new((x, y1, z)) for x, z in outline]
    bm.faces.new(list(reversed(front)) if y0 < y1 else front)
    bm.faces.new(back if y0 < y1 else list(reversed(back)))
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for l in f.loops:
            x, _, z = l.vert.co
            l[uv].uv = ((x - uv_x0) / uv_w + 0.5, z / uv_h + 0.5)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    scene.collection.objects.link(obj)
    # a tiny bevel softens the board edges so nothing reads as razor-sharp CG
    bev = obj.modifiers.new("soft", "BEVEL")
    bev.width = 0.0004
    bev.segments = 2
    bev.harden_normals = True
    return obj


def apply_mods(obj):
    bpy.context.view_layer.objects.active = obj
    for m in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)


# ---- covers ------------------------------------------------------------------
cover_outline = rounded_outline(W, H, R, round_left=False)
back = slab("CoverBack", cover_outline, T / 2 - TC, T / 2, MAT_COVER, W, H)

# front cover built with its hinge at the origin, then moved so origin = hinge
front_outline = [(x + W / 2, z) for x, z in cover_outline]
front = slab("CoverFront", front_outline, -TC, 0, MAT_COVER, W, H, uv_x0=W / 2)
front.location = (-W / 2, -T / 2 + TC, 0)

# ---- spine: soft rounded strip wrapping the page block ---------------------
mesh = bpy.data.meshes.new("Spine")
SEG = 14
bm = bmesh.new()
outer, inner = [], []
for k in range(SEG + 1):
    a = math.pi / 2 + math.pi * k / SEG
    for lst, rad in ((outer, T / 2), (inner, T / 2 - TC)):
        lst.append([bm.verts.new((-W / 2 + rad * math.cos(a) * 0.55, rad * math.sin(a), z)) for z in (-H / 2, H / 2)])
for k in range(SEG):
    for lst, flip in ((outer, False), (inner, True)):
        q = (lst[k][0], lst[k + 1][0], lst[k + 1][1], lst[k][1])
        bm.faces.new(tuple(reversed(q)) if flip else q)
    for e in (0, 1):  # top/bottom caps
        q = (outer[k][e], inner[k][e], inner[k + 1][e], outer[k + 1][e])
        bm.faces.new(tuple(reversed(q)) if e else q)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
uv = bm.loops.layers.uv.new("UVMap")
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (0.0, l.vert.co.z / H + 0.5)  # samples the cover's plain edge colour
bm.to_mesh(mesh)
bm.free()
for p in mesh.polygons:
    p.use_smooth = True
spine = bpy.data.objects.new("Spine", mesh)
spine.data.materials.append(MAT_COVER)
scene.collection.objects.link(spine)

# ---- page block --------------------------------------------------------------
pw, ph = W - INSET, H - 2 * INSET
page_outline = [(x - INSET / 2, z) for x, z in rounded_outline(pw, ph, R * 0.8, round_left=False)]
pages = slab("PageBlock", page_outline, -TP / 2, TP / 2, MAT_PAPER, pw, ph, uv_x0=-INSET / 2)

# the visible top page: a separate quad so it can carry the writing texture
bpy.ops.mesh.primitive_plane_add(size=1)
wp = bpy.context.active_object
wp.name = "WritingPage"
wp.scale = (pw - 0.001, ph - 0.001, 1)
wp.rotation_euler = (math.radians(90), 0, 0)  # plane faces -Y (front)
wp.location = (-INSET / 2, -TP / 2 - 0.00015, 0)
wp.data.materials.append(MAT_PAGE)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

for o in (back, front, pages):
    apply_mods(o)

# ---- paper normal map (numpy noise -> normal) -----------------------------
N = 512
rng = np.random.default_rng(7)


def tile_noise(n, freq):
    g = rng.standard_normal((freq, freq))
    g = np.kron(g, np.ones((n // freq, n // freq)))
    # cheap separable blur, wrap-around keeps it tileable
    for _ in range(2):
        g = (g + np.roll(g, 1, 0) + np.roll(g, -1, 0) + np.roll(g, 1, 1) + np.roll(g, -1, 1)) / 5
    return g


hgt = sum(tile_noise(N, f) / (f ** 0.6) for f in (8, 32, 128, 256, 512))
hgt += 0.15 * np.roll(tile_noise(N, 64), 0, 1)  # faint fibre streak
dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 0.6
dy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 0.6
nz = np.ones_like(dx)
ln = np.sqrt(dx * dx + dy * dy + nz * nz)
nrm = np.stack([-dx / ln, -dy / ln, nz / ln], -1) * 0.5 + 0.5
img = bpy.data.images.new("paper_normal", N, N, alpha=True)
img.pixels.foreach_set(np.concatenate([nrm, np.ones((N, N, 1))], -1).astype(np.float32).ravel())
img.filepath_raw = OUT_NORMAL
img.file_format = "PNG"
img.save()

# ---- export GLB (Draco) ------------------------------------------------------
for o in scene.objects:
    o.select_set(o.name in {"CoverBack", "CoverFront", "Spine", "PageBlock", "WritingPage"})
bpy.ops.export_scene.gltf(
    filepath=OUT_GLB,
    export_format="GLB",
    use_selection=True,
    export_apply=True,
    export_draco_mesh_compression_enable=True,
    export_draco_mesh_compression_level=6,
    export_materials="EXPORT",
)

# ---- preview render ----------------------------------------------------------
front.rotation_euler = (0, 0, math.radians(-38))  # half-open to show the hinge
# logo for the preview only (the web app draws its own crisp logo texture)
bpy.ops.object.text_add(location=(0, 0, 0))
txt = bpy.context.active_object
txt.data.body = "khata."
txt.data.align_x = "CENTER"
txt.data.size = 0.018
txt.rotation_euler = (math.radians(90), 0, 0)
txt.location = (W / 2, -TC - 0.0002, H * 0.25)
txt.parent = front
txt.data.materials.append(material("Logo", (0.92, 0.92, 0.9), 0.7))

bpy.ops.object.select_all(action="DESELECT")

cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
cam.data.lens = 70
scene.collection.objects.link(cam)
cam.location = (0.28, -0.62, 0.16)
d = -cam.location
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
scene.camera = cam

floor = bpy.data.objects.new("Floor", bpy.data.meshes.new("Floor"))
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=2)
bm.to_mesh(floor.data)
bm.free()
floor.location.z = -H / 2
floor.data.materials.append(material("Floor", (0.012, 0.012, 0.014), 0.9))
scene.collection.objects.link(floor)

for name, loc, energy, size in (("Key", (0.5, -0.6, 0.6), 14, 0.8), ("Fill", (-0.6, -0.4, 0.2), 3, 1.0), ("Rim", (-0.2, 0.6, 0.5), 8, 0.5)):
    L = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
    L.data.energy, L.data.size = energy, size
    L.location = loc
    L.rotation_euler = (-L.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(L)

world = bpy.data.worlds.new("W")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.02, 0.022, 1)
scene.world = world
scene.render.engine = "CYCLES"
scene.cycles.samples = 96
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1200, 1200
scene.view_settings.view_transform = "AgX"
scene.render.filepath = OUT_PREVIEW
bpy.ops.render.render(write_still=True)
print("KHATA_DONE", OUT_GLB)
