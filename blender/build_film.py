"""
khata. — the film. One continuous photoreal take (Cycles), scrubbed by scroll on the site.

    BL=/Applications/Blender.app/Contents/MacOS/Blender
    $BL --background --python blender/build_film.py                               # render everything missing
    $BL --background --python blender/build_film.py -- --frames 1,60,200 --res 360 --samples 12 --out film_test

Frames already on disk are skipped, so the render can be stopped and resumed. Odd frames are
rendered first: after half the time the whole story exists at half the smoothness.

Beats (frame numbers):
      1– 64  the phone dies: time slows, the screen flickers out, icons lose power and fall
     52–104  the blue khata rises from below into the same light
    104–156  it turns: cover grain, card edge, the stack of sheets
    156–196  the cover opens
    196–246  pages turn, bending; the Gelly Roll arrives
    250–330  the pen writes "write your soul, not just words."
    330–344  the pen lifts away            (the site holds here for "now you")
    344–376  pages fall back, the cover closes
    376–420  the green khata rises, the capped pen settles: the set
"""
import json, math, os, random, sys
import bpy, bmesh
from mathutils import Euler, Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda k, d: type(d)(argv[argv.index(k) + 1]) if k in argv else d
RES, SAMPLES, OUTNAME = arg("--res", 1080), arg("--samples", 44), arg("--out", "film")
ONLY = [int(x) for x in arg("--frames", "").split(",") if x]

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "out", OUTNAME)
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
import build_phone as P   # builds the phone + swarm (same random seed as the loop → identical frame 1)
import build_hero as K    # khata(), gelly_roll(), paper materials

scene = bpy.context.scene
N = 420
A_END = 66            # last frame that still contains the phone
scene.frame_start, scene.frame_end = 0, N + 1
random.seed(5)

clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
sm = lambda x: (lambda t: t * t * (3 - 2 * t))(clamp(x))          # smoothstep on 0..1
ramp = lambda f, a, b: sm((f - a) / (b - a))                       # eased 0→1 between frames a and b
lerp = lambda a, b, t: a + (b - a) * t


def key(obj, f, *paths):
    for p in paths:
        obj.keyframe_insert(p, frame=f)


# ================================================================ act 1: the phone dies
# loop-time τ(F): starts in step with the looping video, then time itself slows to a stop
tau = [0.0, 1.0]
for F in range(2, A_END + 3):
    tau.append(tau[-1] + (1 - ramp(F - 1, 1, 22)))
phone_objs = [P.phone] + list(P.phone.children) + [s["o"] for s in P.swarm] + [c for s in P.swarm for c in s["o"].children]
fall = {id(s): (20 + (s["phase"] % 12) * 0.9, random.uniform(0.8, 1.35), Vector([random.uniform(-1, 1) for _ in range(3)])) for s in P.swarm}
glow = [m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"] for m in P.icon_mats + P.badge_mats + P.card_mats]

for F in range(0, A_END + 2):
    P.pose(tau[F], key=False)
    # the screen: stutters, then goes black
    flick = 1.0 if F < 11 else random.choice((0.15, 0.5, 1.0, 0.8, 0.0))
    P.EMIT.default_value *= (1 - ramp(F, 12, 24)) * flick
    P.EMIT.keyframe_insert("default_value", frame=F)
    P.mapping.inputs["Location"].keyframe_insert("default_value", frame=F)
    for g in glow:   # icons were light; unplugged, they are just plastic
        g.default_value = 0.12 * (1 - ramp(F, 14, 26))
        g.keyframe_insert("default_value", frame=F)
    # the phone tips back and drops
    d = max(0.0, F - 30)
    P.phone.location.z -= 0.00042 * d * d
    P.phone.rotation_euler.x += 0.0022 * d * d
    key(P.phone, F, "location", "rotation_euler")
    # gravity takes the swarm, each a beat apart
    for s in P.swarm:
        t0, g, spin = fall[id(s)]
        d = max(0.0, F - t0)
        o = s["o"]
        o.location.z -= 0.00046 * g * d * d
        o.rotation_euler = Euler(Vector(o.rotation_euler) + spin * 0.035 * d)
        key(o, F, "location", "rotation_euler", "scale")

# ================================================================ the khatas, pages, pens
W, Hh, TC, TP, T = K.W, K.Hh, K.TC, K.TP, K.T
ink_meta = json.load(open(os.path.join(K.ART, "ink.json")))


def child(root, prefix):
    return next(c for c in root.children if c.name.startswith(prefix))


blue = K.khata("Blue", K.BLUE, K.BLUE_PAGE)
green = K.khata("Green", K.GREEN, K.GREEN_PAGE)
# hinge the blue front cover on the spine edge
hinge = bpy.data.objects.new("Hinge", None); scene.collection.objects.link(hinge)
hinge.parent = blue; hinge.location = (-W / 2, -T / 2, 0)
front = child(blue, "Front"); front.parent = hinge; front.location = (W / 2, T / 2, 0)

# ---- paper sheets: strips of quads re-shaped every frame (see shape())
PW_, PH_, RC = W - 0.0012, Hh - 0.0009, 0.0056
SPINE_X = -W / 2 + 0.0007
NX = 96
DS = [PW_ * (0.45 * u + 0.55 * (1 - (1 - u) ** 2)) for u in (j / NX for j in range(NX + 1))]   # denser toward the free edge


def curve(a, lag, upto=NX):
    """Integrate a sheet's profile from the spine. a = turn angle, lag = how far the free edge trails.
    Near the binding the paper always bows out of the gutter before it lies flat."""
    x, y, pts = 0.0, 0.0, [(0.0, 0.0)]
    for j in range(1, upto + 1):
        d = (DS[j] + DS[j - 1]) / 2
        th = a - lag * (d / PW_) ** 2 + 0.34 * math.cos(a) * math.exp(-d / 0.006)
        x += math.cos(th) * (DS[j] - DS[j - 1]); y -= math.sin(th) * (DS[j] - DS[j - 1])
        pts.append((x, y))
    return pts


def make_sheet(name, mat, y0):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    cols = []
    for d in DS:
        k = d - (PW_ - RC)
        cut = RC - math.sqrt(max(0.0, RC * RC - k * k)) if k > 0 else 0.0   # rounded outer corners
        cols.append((bm.verts.new((d, 0, -PH_ / 2 + cut)), bm.verts.new((d, 0, PH_ / 2 - cut))))
    for j in range(NX):
        f = bm.faces.new((cols[j][0], cols[j + 1][0], cols[j + 1][1], cols[j][1]))
        for l, dd in zip(f.loops, (DS[j], DS[j + 1], DS[j + 1], DS[j])):
            l[uv].uv = (dd / PW_, l.vert.co.z / PH_ + 0.5)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    ob.data.materials.append(mat); ob.parent = blue
    ob["y0"] = y0
    return ob


def shape(ob, a, lag):
    pts = curve(a, lag)
    y0 = ob["y0"]
    for j, (x, y) in enumerate(pts):
        for v in (ob.data.vertices[2 * j], ob.data.vertices[2 * j + 1]):
            v.co.x, v.co.y = SPINE_X + x, y0 + y
    ob.data.update()


# page that gets written on: paper + gel ink revealed along the pen's path
pm, nodes, links, bsdf = K.new_mat("WritingPage")
mul, rr, nm, uvn = K.paper_nodes(nodes, links, bsdf, K.BLUE_PAGE, "Paper001", bump=0.8, rough=(0.8, 0.95))
ink = nodes.new("ShaderNodeTexImage"); ink.image = K.img(os.path.join(K.ART, "ink.png"), "Non-Color"); ink.extension = "CLIP"
order = nodes.new("ShaderNodeTexImage"); order.image = K.img(os.path.join(K.ART, "order.png"), "Non-Color"); order.extension = "CLIP"
for t in (ink, order):
    links.new(uvn.outputs["UV"], t.inputs["Vector"])
PROG = nodes.new("ShaderNodeValue")
rev = nodes.new("ShaderNodeMath"); rev.operation = "LESS_THAN"
links.new(order.outputs["Color"], rev.inputs[0]); links.new(PROG.outputs[0], rev.inputs[1])
mask = nodes.new("ShaderNodeMath"); mask.operation = "MULTIPLY"
links.new(ink.outputs["Color"], mask.inputs[0]); links.new(rev.outputs[0], mask.inputs[1])
cm = nodes.new("ShaderNodeMix"); cm.data_type = "RGBA"; cm.inputs["B"].default_value = (0.9, 0.9, 0.88, 1)
links.new(mask.outputs[0], cm.inputs["Factor"]); links.new(mul.outputs["Result"], cm.inputs["A"])
links.new(cm.outputs["Result"], bsdf.inputs["Base Color"])
rm = nodes.new("ShaderNodeMix"); rm.data_type = "FLOAT"; rm.inputs["B"].default_value = 0.3   # wet-look gel
links.new(mask.outputs[0], rm.inputs["Factor"]); links.new(rr.outputs["Result"], rm.inputs["A"])
links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])
bp = nodes.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = 0.00005; bp.inputs["Strength"].default_value = 0.6
links.new(mask.outputs[0], bp.inputs["Height"]); links.new(nm.outputs["Normal"], bp.inputs["Normal"])   # ink stands proud of the paper
links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

plain, nodes, links, bsdf = K.new_mat("LoosePage")
K.paper_nodes(nodes, links, bsdf, K.BLUE_PAGE, "Paper001", bump=0.8, rough=(0.8, 0.95))

NTURN = 5
Y_PAGE = -TP / 2 - 0.00012
page = make_sheet("WritingSheet", pm, Y_PAGE)
turning = [make_sheet(f"Sheet{i}", plain, Y_PAGE - 0.00012 * (NTURN - i)) for i in range(NTURN)]


def on_page(px, py):
    """Ink-texture pixel → khata-local point on the (curved) writing page."""
    d = px / ink_meta["w"] * PW_
    j = min(range(NX + 1), key=lambda k: abs(DS[k] - d))
    x, y = curve(0.0, 0.0, j)[-1]
    return Vector((SPINE_X + x, Y_PAGE + y, (0.5 - py / ink_meta["h"]) * PH_))


pen_w = K.gelly_roll(capped=False)   # the one that writes (cap posted on the tail)
pen_s = K.gelly_roll(capped=True)    # the one in the set
WRITE_AXIS = Vector((0.5, -0.62, -0.6)).normalized()   # a right hand: leaning right, down, out of the page


def aim(pen, nib, axis, roll):
    pen.location = nib
    pen.rotation_euler = (axis.to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), roll)).to_euler()


# ================================================================ stage, light, lens
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0.22, 0), rotation=(math.radians(90), 0, 0))
wall = bpy.context.active_object
m, nodes, links, b = K.new_mat("Wall")
K.paper_nodes(nodes, links, b, K.WALL, "Paper001", tile=(18, 18), bump=0.25, rough=(0.9, 1.0))
wall.data.materials.append(m)

world = bpy.data.worlds.new("W"); world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
envs = []
for path, rot in ((os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles", "studiolights", "world", "interior.exr"), 200),
                  (os.path.join(K.TEX, "studio.hdr"), 110)):
    e = wn.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(path)
    mp = wn.new("ShaderNodeMapping"); tc = wn.new("ShaderNodeTexCoord"); mp.inputs["Rotation"].default_value[2] = math.radians(rot)
    wl.new(tc.outputs["Generated"], mp.inputs["Vector"]); wl.new(mp.outputs["Vector"], e.inputs["Vector"])
    envs.append(e)
ENV = wn.new("ShaderNodeMix"); ENV.data_type = "RGBA"   # 0 = the phone's room, 1 = the studio the khata was lit in
wl.new(envs[0].outputs["Color"], ENV.inputs["A"]); wl.new(envs[1].outputs["Color"], ENV.inputs["B"])
wl.new(ENV.outputs["Result"], wn["Background"].inputs["Color"])
wn["Background"].inputs["Strength"].default_value = 0.3
scene.world = world


def area(name, loc, target, size, col):
    L = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
    L.data.size, L.data.color = size, col
    L.location = loc; L.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(L)
    return L


key_l = area("Key", (-0.55, -0.72, 0.6), (0, 0, 0), 0.5, (1, 0.94, 0.87))
rim_l = area("Rim", (0.55, 0.1, 0.35), (0, 0, 0), 0.4, (0.9, 0.95, 1))
rake_l = area("Rake", (-0.5, -0.45, 0.4), (0, 0, 0), 0.3, (1, 0.96, 0.9))

cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); scene.collection.objects.link(cam); scene.camera = cam
cam.data.lens, cam.data.sensor_width = 70, 36
cam.rotation_euler = (math.radians(90), 0, 0)
cam.data.dof.use_dof = True

# ================================================================ choreography (rigid things are keyframed)
for F in range(0, N + 2):
    # light: hand over from the phone's room to the studio while the debris falls
    k = ramp(F, 30, 72)
    ENV.inputs["Factor"].default_value = k; ENV.inputs["Factor"].keyframe_insert("default_value", frame=F)
    key_l.data.energy = lerp(25, 15, k); rim_l.data.energy = lerp(11, 0, k); rake_l.data.energy = lerp(0, 5, k)
    for L in (key_l, rim_l, rake_l):
        L.data.keyframe_insert("energy", frame=F)

    rise = ramp(F, 52, 104)
    look = math.sin(math.pi * clamp((F - 104) / 52)) ** 2 if 104 <= F <= 156 else 0.0
    opened = ramp(F, 156, 196) * (1 - ramp(F, 346, 376))
    sset = ramp(F, 376, 416)

    # blue khata
    blue.location = (lerp(0, -0.088, sset), 0, lerp(-0.52, 0, 1 - (1 - rise) ** 2))
    spin = (1 - rise) ** 1.5
    blue.rotation_euler = Euler((1.0 * spin + 0.12 * look + 0.02 * sset, 0.5 * spin, -2.4 * spin - 0.72 * look + 0.10 * sset))
    key(blue, F, "location", "rotation_euler")
    hinge.rotation_euler = (0, 0, -2.75 * opened); key(hinge, F, "rotation_euler")

    # green khata + capped pen: the set
    e = ramp(F, 380, 418)
    green.location = (0.088, 0.022, lerp(-0.62, 0, 1 - (1 - e) ** 2)); green.rotation_euler = Euler((0.6 * (1 - e), 0, -0.10 + 0.3 * (1 - e)))
    key(green, F, "location", "rotation_euler")
    pe = ramp(F, 388, 420)
    aim(pen_s, Vector((-0.066, -0.03, -0.062 + (1 - pe) ** 2 * 0.62)), Vector((0.83, -0.12, 0.55)).normalized(), math.pi + (1 - pe) * 2.5)
    key(pen_s, F, "location", "rotation_euler")

    # the writing pen: down from above, along the lines, up and away
    wp = clamp((F - 250) / 80)
    lines = ink_meta["lines"]
    p = min(wp, 0.9999) * len(lines); li = int(p); fr = p - li; Ln = lines[li]
    writing = 0 < wp < 1
    px = Ln["x"] + fr * Ln["w"]
    py = Ln["y"] - 48 + (math.sin(fr * Ln["w"] * 0.11) * 26 + math.sin(fr * Ln["w"] * 0.047) * 15 if writing else 0)
    nib = on_page(px, py)
    hover = 0.0 if writing else 0.012
    nib += WRITE_AXIS * hover
    nib.z += (1 - ramp(F, 230, 250)) ** 2 * 0.45 + ramp(F, 330, 346) ** 2 * 0.55
    aim(pen_w, nib, WRITE_AXIS, math.radians(200))
    key(pen_w, F, "location", "rotation_euler")

    # camera: one lens, moving only along its own axis plus small reframes
    dist = lerp(0.7, 0.817, ramp(F, 20, 64)) * (1 - 0.34 * look)
    dist = lerp(dist, 1.42, sset)
    cam.location = (0.045 * look, -dist, -0.02 * look - 0.04 * sset)
    cam.data.dof.focus_distance = dist
    cam.data.dof.aperture_fstop = lerp(5.6, 9, ramp(F, 40, 70))
    key(cam, F, "location"); cam.data.dof.keyframe_insert("focus_distance", frame=F); cam.data.dof.keyframe_insert("aperture_fstop", frame=F)

for act in bpy.data.actions:   # straight segments between keys
    try:
        curves = act.fcurves
    except AttributeError:
        curves = [fc for layer in act.layers for strip in layer.strips for cb in strip.channelbags for fc in cb.fcurves]
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def per_frame(F):
    """Everything that is not a keyframe: which things exist, paper shapes, ink progress."""
    for o in phone_objs:
        o.hide_render = F > A_END
    for o in [blue] + list(blue.children_recursive):
        o.hide_render = F < 50
    for o in [green] + list(green.children_recursive):
        o.hide_render = F < 378
    for o in [pen_s] + list(pen_s.children_recursive):
        o.hide_render = F < 386
    for o in [pen_w] + list(pen_w.children_recursive):
        o.hide_render = not (228 <= F <= 347)
    loose = 150 <= F <= 380
    drive = clamp((F - 196) / 50) * (1 - clamp((F - 346) / 24))
    for i, sh in enumerate(turning):
        sh.hide_render = not loose
        t = clamp(drive * (1 + (NTURN - 1) * 0.3) - i * 0.3)
        e = t * t * (3 - 2 * t)
        shape(sh, e * (2.6 - i * 0.03), math.sin(e * math.pi) * 1.15)
    page.hide_render = not loose
    shape(page, 0.0, 0.0)
    PROG.outputs[0].default_value = clamp((F - 250) / 80) * 1.03
    if F <= A_END:   # banners follow loop-time, which is slowing down
        P.over.image_user.frame_offset = int(round(tau[F])) - F
    scene.render.use_motion_blur = F <= A_END
    scene.cycles.samples = int(SAMPLES * 1.4) if F <= A_END else SAMPLES


# ================================================================ render
scene.render.engine = "CYCLES"
try:
    if "--cpu" in argv:
        raise RuntimeError("cpu requested")
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"; prefs.get_devices()
    for dv in prefs.devices:
        dv.use = True
    scene.cycles.device = "GPU"
except Exception as ex:
    print("CPU render:", ex)
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.03
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8; scene.cycles.transmission_bounces = 8
scene.render.motion_blur_shutter = 0.5
scene.render.resolution_x = scene.render.resolution_y = RES
scene.render.image_settings.file_format = "PNG"; scene.render.image_settings.color_mode = "RGB"
for vt in ("Khronos PBR Neutral", "Standard"):
    try:
        scene.view_settings.view_transform = vt; break
    except Exception:
        pass
scene.view_settings.exposure = -0.2

# where the written page sits in the frame while the site holds for "now you" (top-left origin, 0..1)
from bpy_extras.object_utils import world_to_camera_view
scene.frame_set(344); per_frame(344); bpy.context.view_layer.update()
corners = [world_to_camera_view(scene, cam, blue.matrix_world @ Vector((SPINE_X + dx, Y_PAGE, dz))) for dx in (0, PW_) for dz in (-PH_ / 2, PH_ / 2)]
rect = [min(c.x for c in corners), 1 - max(c.y for c in corners), max(c.x for c in corners), 1 - min(c.y for c in corners)]
json.dump(dict(frames=N, pageRect=[round(v, 5) for v in rect], ink=ink_meta), open(os.path.join(HERE, "out", "film_meta.json"), "w"))

todo = ONLY or (list(range(1, N + 1, 2)) + list(range(2, N + 1, 2)))
for F in todo:
    path = os.path.join(OUT, f"f_{F:04d}.png")
    if os.path.exists(path):
        continue
    scene.frame_set(F)
    per_frame(F)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
print("FILM_DONE")
