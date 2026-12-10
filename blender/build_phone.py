"""
khata. — act 1: the phone. A photoreal Cycles render of a seamless 2-second chaos loop
(48 frames @ 24 fps). The site plays it as a looping video; scrolling carries it away.

    BL=/Applications/Blender.app/Contents/MacOS/Blender
    $BL --background --python blender/build_phone.py -- --still 12     # one test frame
    $BL --background --python blender/build_phone.py                   # whole loop → out/phone_loop/
    npm run phone:encode                                               # → public/phone/loop.mp4

Everything is periodic over LOOP frames, so frame LOOP+1 == frame 1:
    feed      one flick every 8 frames, 6 posts in the feed
    banners   image sequence from gen_phone_assets.py (one new banner every 8 frames)
    icons     each pops off the screen, launches, and leaves the frame within one cycle
    phone     buzz = sines with whole-number cycles per loop
"""
import math, os, random, sys
import bmesh, bpy
from mathutils import Euler, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda k, d: type(d)(argv[argv.index(k) + 1]) if k in argv else d
STILL, RES, SAMPLES = arg("--still", 0), arg("--res", 1280), arg("--samples", 56)

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, "phone_assets")
OUT = os.path.join(HERE, "out", "phone_loop")
os.makedirs(OUT, exist_ok=True)
LOOP = 48
WALL = (0.70, 0.67, 0.625)  # linear ≈ the site's wall colour
random.seed(21)

LIB = __name__ != "__main__"  # imported by build_film.py: build the phone, skip stage + render
if not LIB:
    bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, LOOP
scene.render.fps = 24

# ---------------------------------------------------------------- helpers
def rrect(w, h, r, seg=12):
    pts = []
    for cx, cz, a0 in ((w/2-r, -h/2+r, -90), (w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def slab(name, w, h, r, y0, y1, bevel=0.0, seg=12):
    """Rounded-rect slab in XZ, thickness along Y (front = -Y). UV = planar over the front."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    o = rrect(w, h, r, seg)
    f = [bm.verts.new((x, y0, z)) for x, z in o]
    b = [bm.verts.new((x, y1, z)) for x, z in o]
    bm.faces.new(list(reversed(f))); bm.faces.new(b)
    for i in range(len(o)):
        j = (i + 1) % len(o)
        bm.faces.new((f[i], f[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        for l in face.loops:
            l[uv].uv = (l.vert.co.x / w + 0.5, l.vert.co.z / h + 0.5)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    if bevel:
        m = ob.modifiers.new("bevel", "BEVEL")
        m.width, m.segments, m.limit_method, m.angle_limit = bevel, 4, "ANGLE", math.radians(40)
        m.harden_normals = True
    return ob


def img(path, colorspace="sRGB"):
    i = bpy.data.images.load(path)
    i.colorspace_settings.name = colorspace
    return i


def principled(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def smudge(nodes, links, bsdf, base, amount, scale=18):
    """Fingerprints / micro-dust: nothing real is uniformly glossy."""
    tc = nodes.new("ShaderNodeTexCoord")
    n = nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, 6
    n.inputs["Roughness"].default_value = 0.7
    r = nodes.new("ShaderNodeMapRange")
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = 0.42, 0.75
    r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = base, base + amount
    links.new(tc.outputs["Object"], n.inputs["Vector"])
    links.new(n.outputs["Fac"], r.inputs["Value"])
    links.new(r.outputs["Result"], bsdf.inputs["Roughness"])


# ---------------------------------------------------------------- phone (metres)
PW, PH, PT, PR = 0.0715, 0.147, 0.0079, 0.0115
phone = bpy.data.objects.new("Phone", None)
scene.collection.objects.link(phone)

body = slab("Body", PW, PH, PR, -PT / 2, PT / 2, bevel=0.0011, seg=16)
m, nodes, links, bsdf = principled("Titanium")
bsdf.inputs["Base Color"].default_value = (0.36, 0.35, 0.33, 1)
bsdf.inputs["Metallic"].default_value = 1
bsdf.inputs["Anisotropic"].default_value = 0.35
smudge(nodes, links, bsdf, 0.26, 0.14, 60)
body.data.materials.append(m)
body.parent = phone

glass = slab("Glass", PW - 0.0012, PH - 0.0012, PR - 0.0006, -PT / 2 - 0.00025, -PT / 2 + 0.0004, bevel=0.00018, seg=16)
m, nodes, links, bsdf = principled("Screen")
bsdf.inputs["Base Color"].default_value = (0.004, 0.004, 0.005, 1)
bsdf.inputs["IOR"].default_value = 1.52
bsdf.inputs["Coat Weight"].default_value = 1.0
bsdf.inputs["Coat Roughness"].default_value = 0.02
smudge(nodes, links, bsdf, 0.03, 0.2, 22)
uvn = nodes.new("ShaderNodeTexCoord")
mapping = nodes.new("ShaderNodeMapping")
N_POSTS = int(open(os.path.join(A, "feed_count.txt")).read())
mapping.inputs["Scale"].default_value = (1, 1 / N_POSTS, 1)
feed = nodes.new("ShaderNodeTexImage"); feed.image = img(os.path.join(A, "feed.png")); feed.extension = "REPEAT"
over = nodes.new("ShaderNodeTexImage"); over.extension = "CLIP"
over.image = img(os.path.join(A, "overlay_seq", "ov_0001.png"))
over.image.source = "SEQUENCE"
over.image_user.frame_duration, over.image_user.frame_start = LOOP, 1
over.image_user.use_cyclic = over.image_user.use_auto_refresh = True
mask = nodes.new("ShaderNodeTexImage"); mask.image = img(os.path.join(A, "mask.png"), "Non-Color"); mask.extension = "CLIP"
mix = nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
mul = nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
links.new(uvn.outputs["UV"], mapping.inputs["Vector"])
links.new(mapping.outputs["Vector"], feed.inputs["Vector"])
links.new(over.outputs["Alpha"], mix.inputs["Factor"])
links.new(feed.outputs["Color"], mix.inputs["A"])
links.new(over.outputs["Color"], mix.inputs["B"])
links.new(mix.outputs["Result"], mul.inputs["A"])
links.new(mask.outputs["Color"], mul.inputs["B"])
links.new(mul.outputs["Result"], bsdf.inputs["Emission Color"])
EMIT = bsdf.inputs["Emission Strength"]
glass.data.materials.append(m)
glass.parent = phone

for x, z, h in ((PW / 2 + 0.0002, 0.022, 0.016), (-PW / 2 - 0.0002, 0.03, 0.008), (-PW / 2 - 0.0002, 0.016, 0.008), (-PW / 2 - 0.0002, 0.045, 0.004)):
    bpy.ops.mesh.primitive_cube_add(size=1)
    b = bpy.context.active_object
    b.scale, b.location = (0.0009, 0.0028, h), (x, 0, z)
    bv = b.modifiers.new("b", "BEVEL"); bv.width, bv.segments = 0.0004, 3
    b.data.materials.append(body.data.materials[0]); b.parent = phone

# ---------------------------------------------------------------- the swarm
def tile_mat(path, rough=0.2):
    m, nodes, links, bsdf = principled(os.path.basename(path))
    t = nodes.new("ShaderNodeTexImage"); t.image = img(path)
    links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Coat Weight"].default_value = 0.6
    bsdf.inputs["Coat Roughness"].default_value = 0.06
    smudge(nodes, links, bsdf, rough, 0.12, 40)
    links.new(t.outputs["Color"], bsdf.inputs["Emission Color"])  # they are light, not painted plastic
    bsdf.inputs["Emission Strength"].default_value = 0.12
    return m


icon_mats = [tile_mat(os.path.join(A, "icons", f)) for f in sorted(os.listdir(os.path.join(A, "icons")))]
badge_mats = [tile_mat(os.path.join(A, "badges", f), 0.3) for f in sorted(os.listdir(os.path.join(A, "badges")))]
card_mats = [tile_mat(os.path.join(A, "cards", f), 0.28) for f in sorted(os.listdir(os.path.join(A, "cards")))]

IS = 0.0125
icon_mesh = slab("IconMesh", IS, IS, IS * 0.225, -0.0008, 0.0008, bevel=0.0003, seg=10)
badge_mesh = slab("BadgeMesh", 0.0052, 0.0052, 0.0026, -0.0005, 0.0005, bevel=0.0002, seg=10)
card_mesh = slab("CardMesh", 0.062, 0.016, 0.0042, -0.0005, 0.0005, bevel=0.0002, seg=10)
for o in (icon_mesh, badge_mesh, card_mesh):
    scene.collection.objects.unlink(o)


def instance(src, mat, name):
    o = bpy.data.objects.new(name, src.data)
    for md in src.modifiers:
        n = o.modifiers.new(md.name, md.type)
        n.width, n.segments, n.limit_method, n.angle_limit = md.width, md.segments, md.limit_method, md.angle_limit
    scene.collection.objects.link(o)
    o.material_slots[0].link = "OBJECT"
    o.material_slots[0].material = mat
    return o


for mesh_ob in (icon_mesh, badge_mesh, card_mesh):
    mesh_ob.data.materials.append(icon_mats[0])  # slot to override per object

CAM_Y = -0.7
BASE_ROT = Vector((0.08, 0.0, 0.12))  # how the phone hangs in the air
swarm = []
N = 66
for i in range(N):
    is_card = i % 7 == 6
    if is_card:
        o = instance(card_mesh, card_mats[(i // 7) % len(card_mats)], f"Card{i}")
    else:
        o = instance(icon_mesh, icon_mats[i % len(icon_mats)], f"Icon{i}")
        if random.random() < 0.75:
            bd = instance(badge_mesh, random.choice(badge_mats), f"Badge{i}")
            bd.parent = o
            bd.location = (IS * 0.42, -0.0011, IS * 0.42)
    # born on the glass, like an icon on the home screen
    src = Vector((random.uniform(-0.027, 0.027), -PT / 2 - 0.0016, random.uniform(-0.06, 0.06)))
    if random.random() < 0.42:   # straight at the viewer, past the lens
        tgt = Vector((random.uniform(-0.16, 0.16), CAM_Y - 0.08, random.uniform(-0.16, 0.16)))
    else:                        # out of frame sideways / up / down
        a = random.uniform(0, math.tau)
        tgt = Vector((math.cos(a) * 0.46, -random.uniform(0.04, 0.42), math.sin(a) * 0.46))
    swarm.append(dict(o=o, src=src, tgt=tgt, phase=(i * 29 + random.randint(0, 3)) % LOOP,
                      spin=Vector([random.uniform(-1, 1) for _ in range(3)]) * (2.2 if is_card else 5.0),
                      curve=Vector((random.uniform(-1, 1), 0, random.uniform(-1, 1))) * 0.05,
                      scale=random.uniform(0.9, 1.7) if not is_card else random.uniform(0.6, 0.95)))

TAU = math.tau


def pose(f, key=True):
    """Set every animated value for loop time `f` (may be fractional); optionally keyframe it."""
    ph = TAU * f / LOOP
    # buzz: bursts of vibration (envelope 4×/loop) on top of a slow sway
    env = 0.35 + 0.65 * math.sin(ph * 2) ** 2
    jit = Vector((math.sin(ph * 11), math.sin(ph * 13 + 1), math.sin(ph * 17 + 2))) * 0.022 * env
    sway = Vector((math.sin(ph) * 0.03, math.sin(ph * 2) * 0.02, math.cos(ph) * 0.035))
    phone.location = (math.sin(ph * 12) * 0.0012 * env, 0, math.sin(ph) * 0.003 + math.sin(ph * 14) * 0.001 * env)
    phone.rotation_euler = Euler(BASE_ROT + jit + sway)
    key and phone.keyframe_insert("location", frame=f); key and phone.keyframe_insert("rotation_euler", frame=f)

    swipe = f / 8.0  # one flick every 8 frames; 6 flicks = the whole feed = one loop
    mapping.inputs["Location"].default_value[1] = -(math.floor(swipe) + (1 - (1 - min(1, (swipe % 1) * 1.8)) ** 3)) / N_POSTS
    key and mapping.inputs["Location"].keyframe_insert("default_value", frame=f)
    EMIT.default_value = 1.7 * (0.86 + 0.14 * math.sin(ph * 6))
    key and EMIT.keyframe_insert("default_value", frame=f)

    for s in swarm:
        k = (f + s["phase"]) % LOOP
        t = k / LOOP
        o = s["o"]
        if t < 0.14:   # pop: swell up on the glass, with overshoot
            u = t / 0.14
            p = s["src"] + Vector((0, -0.004 * u, 0))
            sc = s["scale"] * (0.55 + 0.6 * math.sin(u * math.pi * 0.62) / math.sin(math.pi * 0.62) * (1 + 0.12 * math.sin(u * math.pi)))
            r = BASE_ROT.copy()
        else:          # launch: accelerate away, tumbling
            u = (t - 0.14) / 0.86
            e = u ** 1.55
            p = s["src"].lerp(s["tgt"], e) + s["curve"] * math.sin(u * math.pi)
            sc = s["scale"] * (1.15 + 0.5 * e)
            r = BASE_ROT + s["spin"] * e
        if k == 0 or k >= LOOP - 2:
            sc = 0.0   # invisible across the wrap, so motion blur never streaks back to the phone
        o.location, o.rotation_euler, o.scale = p, Euler(r), (sc, sc, sc)
        for path in ("location", "rotation_euler", "scale"):
            key and o.keyframe_insert(path, frame=f)


def main():
    for f in range(0, LOOP + 2):
        pose(f)
    # straight segments between keys: bezier overshoot would break the loop
    for act in bpy.data.actions:
        try:
            curves = act.fcurves
        except AttributeError:
            curves = [fc for layer in act.layers for strip in layer.strips for cb in strip.channelbags for fc in cb.fcurves]
        for fc in curves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"

    # ---------------------------------------------------------------- stage, light, camera
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0.22, 0), rotation=(math.radians(90), 0, 0))
    wall = bpy.context.active_object
    m, nodes, links, bsdf = principled("Wall")
    bsdf.inputs["Base Color"].default_value = (*WALL, 1)
    bsdf.inputs["Roughness"].default_value = 1
    wall.data.materials.append(m)

    world = bpy.data.worlds.new("W"); world.use_nodes = True
    wn, wl = world.node_tree.nodes, world.node_tree.links
    env_tex = wn.new("ShaderNodeTexEnvironment")
    env_tex.image = bpy.data.images.load(os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles", "studiolights", "world", "interior.exr"))
    wm = wn.new("ShaderNodeMapping"); wtc = wn.new("ShaderNodeTexCoord")
    wm.inputs["Rotation"].default_value[2] = math.radians(200)
    wl.new(wtc.outputs["Generated"], wm.inputs["Vector"]); wl.new(wm.outputs["Vector"], env_tex.inputs["Vector"])
    wl.new(env_tex.outputs["Color"], wn["Background"].inputs["Color"])
    wn["Background"].inputs["Strength"].default_value = 0.3
    scene.world = world

    for name, loc, power, size, col in (("Key", (-0.55, -0.7, 0.6), 25, 0.5, (1, 0.95, 0.9)), ("Rim", (0.55, 0.1, 0.35), 11, 0.4, (0.9, 0.95, 1))):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
        L.data.energy, L.data.size, L.data.color = power, size, col
        L.location = loc
        L.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(L)

    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens, cam.data.sensor_width = 70, 36
    cam.location = (0, CAM_Y, 0)
    cam.rotation_euler = (math.radians(90), 0, 0)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = phone
    cam.data.dof.aperture_fstop = 5.6
    scene.collection.objects.link(cam)
    scene.camera = cam

    # ---------------------------------------------------------------- render
    scene.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        scene.cycles.device = "GPU"
    except Exception as e:
        print("GPU unavailable, CPU render:", e)
    scene.cycles.samples = SAMPLES
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.5
    scene.render.resolution_x = scene.render.resolution_y = RES
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    # Khronos PBR Neutral keeps UI colours saturated (AgX washed the reds to salmon)
    for vt in ("Khronos PBR Neutral", "Standard"):
        try:
            scene.view_settings.view_transform = vt
            break
        except Exception:
            pass
    scene.view_settings.exposure = -0.22

    if STILL:
        scene.frame_set(STILL)
        scene.render.filepath = os.path.join(HERE, "out", "phone_still.png")
        bpy.ops.render.render(write_still=True)
    else:
        scene.render.filepath = os.path.join(OUT, "f_")
        bpy.ops.render.render(animation=True)
    print("PHONE_DONE")


if not LIB:
    main()
