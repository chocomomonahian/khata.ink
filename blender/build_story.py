"""
khata. — the story film. One continuous photoreal take (Cycles), scrubbed by scroll on the site.

    BL=/Applications/Blender.app/Contents/MacOS/Blender
    $BL --background --python blender/build_story.py                                  # render everything missing
    $BL --background --python blender/build_story.py -- --frames 1,60,200 --res 420 --samples 16 --out story_test

Frames already on disk are skipped, so the render can be stopped and resumed. Odd frames first.

The camera looks straight down at a desk. (In the scene's own axes the desk is the plane y = DESK,
facing -Y, and "up the screen" is +Z; the phone starts hovering 22 cm above it.)

Beats (frame numbers):
      1– 40  noise, and it gets worse: the lens pushes in, the feed speeds up
     40– 78  the choice: the phone is turned face down and put on the desk; the icons fall and go out
     78–200  silence: morning light finds the desk. the phone buzzes once, face down. nobody answers
    200–275  the lens drifts down the desk and finds the khata and the pen. they were there all along
    280–330  the cap comes off
    335–385  the cover opens
    385–440  the blank page. the pen comes in, hesitates
    440–600  the pen writes "write your soul, not just words."
    600–620  the pen lifts away                (the site holds at 620 for "now you")
    620–800  time passes: pages turn, already full; the light goes from morning to evening
    800–840  the pages fall back, the cover closes, the cap goes back on
    840–900  the green khata slides in, the pen settles across both: the set
"""
import json, math, os, random, sys
import bpy, bmesh
from mathutils import Euler, Matrix, Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda k, d: type(d)(argv[argv.index(k) + 1]) if k in argv else d
RES, SAMPLES, OUTNAME = arg("--res", 1080), arg("--samples", 44), arg("--out", "story")
ONLY = [int(x) for x in arg("--frames", "").split(",") if x]

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "out", OUTNAME)
ART = os.path.join(HERE, "story_assets")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
import build_phone as P   # the phone + swarm (same random seed as the loop → identical frame 1)
import build_hero as K    # khata(), gelly_roll(), paper materials

scene = bpy.context.scene
N = 900
HOLD = 620            # the site stops here for "now you"
A_END = 104           # last frame with icons in the air
scene.frame_start, scene.frame_end = 0, N + 1
random.seed(5)

clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
sm = lambda x: (lambda t: t * t * (3 - 2 * t))(clamp(x))
ramp = lambda f, a, b: sm((f - a) / (b - a))
lerp = lambda a, b, t: a + (b - a) * t
V = lambda *a: Vector(a)

DESK = 0.22
W, Hh, TC, TP, T = K.W, K.Hh, K.TC, K.TP, K.T
BX, BZ = -0.012, -0.40                         # where the blue khata lies
BOOK = V(BX, DESK - T / 2, BZ)


def key(obj, f, *paths):
    for p in paths:
        obj.keyframe_insert(p, frame=f)


# ================================================================ the phone: a back worth looking at
m, nodes, links, b = P.principled("BackGlass")       # etched glass back
b.inputs["Base Color"].default_value = (0.30, 0.295, 0.28, 1); b.inputs["Roughness"].default_value = 0.42
b.inputs["Coat Weight"].default_value = 0.25; b.inputs["Coat Roughness"].default_value = 0.3
P.smudge(nodes, links, b, 0.38, 0.16, 26)
back = P.slab("BackPlate", P.PW - 0.0026, P.PH - 0.0026, P.PR - 0.0013, P.PT / 2 - 0.0002, P.PT / 2 + 0.00022, bevel=0.00015, seg=16)
back.data.materials.append(m); back.parent = P.phone
m2, nodes, links, b = P.principled("IslandGlass")
b.inputs["Base Color"].default_value = (0.27, 0.265, 0.25, 1); b.inputs["Roughness"].default_value = 0.16
b.inputs["Coat Weight"].default_value = 0.6
isl = P.slab("Island", 0.036, 0.037, 0.0095, P.PT / 2 + 0.0002, P.PT / 2 + 0.0019, bevel=0.0006, seg=12)
isl.data.materials.append(m2); isl.parent = P.phone; isl.location = (0.0135, 0, 0.0495)
lens_m, nodes, links, b = P.principled("LensGlass")
b.inputs["Base Color"].default_value = (0.004, 0.004, 0.006, 1); b.inputs["Roughness"].default_value = 0.03
b.inputs["Coat Weight"].default_value = 1; b.inputs["IOR"].default_value = 1.7
ring_m = P.body.data.materials[0]
for lx, lz in ((0.0052, 0.0585), (0.0052, 0.0405), (0.0222, 0.0495)):
    for rad, dep, mat in ((0.0079, 0.0012, ring_m), (0.0061, 0.0014, lens_m)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=rad, depth=dep, rotation=(math.radians(90), 0, 0))
        o = bpy.context.active_object; o.location = (lx, P.PT / 2 + 0.0019 + dep / 2, lz)
        for p in o.data.polygons:
            p.use_smooth = True
        o.modifiers.new("b", "BEVEL").width = 0.00025
        o.data.materials.append(mat); o.parent = P.phone
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.0027, depth=0.0004, rotation=(math.radians(90), 0, 0))
fl = bpy.context.active_object; fl.location = (0.0235, P.PT / 2 + 0.0021, 0.0615)
fm, nodes, links, b = P.principled("Flash"); b.inputs["Base Color"].default_value = (0.75, 0.7, 0.5, 1); b.inputs["Roughness"].default_value = 0.25
fl.data.materials.append(fm); fl.parent = P.phone

# loop-time τ(F): in step with the looping video, then faster, then it stops for good
tau = [0.0, 1.0]
for F in range(2, A_END + 3):
    tau.append(tau[-1] + lerp(1.0, 1.55, ramp(F - 1, 2, 30)) * (1 - ramp(F - 1, 40, 54)))
swarm_objs = [s["o"] for s in P.swarm] + [c for s in P.swarm for c in s["o"].children]
fall = {id(s): (44 + (s["phase"] % 16) * 1.0, random.uniform(0.8, 1.35), Vector([random.uniform(-1, 1) for _ in range(3)])) for s in P.swarm}
glow = [m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"] for m in P.icon_mats + P.badge_mats + P.card_mats]
PHONE_REST = V(0, DESK - P.PT / 2 - 0.0006, 0)
PHONE_SKEW = 0.11

for F in range(0, 200):
    t = tau[min(F, A_END + 1)]
    P.pose(t, key=False)
    live = 1 - ramp(F, 46, 60)                       # how much of the hover/buzz is left
    flip = ramp(F, 46, 72)
    drop = clamp((F - 46) / 26) ** 2
    base_loc, base_rot = Vector(P.phone.location), Vector(P.phone.rotation_euler)
    loc = base_loc * live
    loc.y = lerp(0, PHONE_REST.y, drop)
    rot = Vector((base_rot.x * live, lerp(base_rot.y * live, PHONE_SKEW, flip), lerp(base_rot.z * live + P.BASE_ROT.z * (1 - live), math.pi, flip)))
    if 72 <= F < 82:                                 # it lands: one short rock on its long edge, then still
        k = (F - 72) / 10
        loc.y -= 0.0022 * math.sin(k * math.pi) * (1 - k)
        rot.x += 0.03 * math.sin(k * math.pi * 2) * (1 - k)
    buzz = math.sin(clamp((F - 118) / 16) * math.pi) if 118 <= F <= 134 else 0.0     # a notification, face down
    loc.x += math.sin(F * 2.4) * 0.0007 * buzz; loc.z += math.cos(F * 2.9) * 0.0005 * buzz
    rot.y += math.sin(F * 3.1) * 0.006 * buzz
    P.phone.location, P.phone.rotation_euler = loc, Euler(rot)
    key(P.phone, F, "location", "rotation_euler")
    # the screen: still on as it turns over, asleep once it is down — except for that one buzz
    P.EMIT.default_value = P.EMIT.default_value * (1 - ramp(F, 70, 84)) + 14 * (1 if buzz > 0.05 else 0)
    P.EMIT.keyframe_insert("default_value", frame=F)
    P.mapping.inputs["Location"].keyframe_insert("default_value", frame=F)
    for g in glow:                                   # icons were light; cut off, they are just plastic
        g.default_value = 0.12 * (1 - ramp(F, 46, 58))
        g.keyframe_insert("default_value", frame=F)
    if F <= A_END + 1:
        for s in P.swarm:                            # gravity takes them, each a beat apart; on the desk they go out
            t0, g, spin = fall[id(s)]
            d = max(0.0, F - t0)
            o = s["o"]
            y = o.location.y + 0.00042 * g * d * d
            floor = DESK - 0.002
            if y >= floor:
                over = (y - floor) / (0.00042 * g * max(d, 1) * 2)      # ≈ frames since it touched
                sc = max(0.0, 1 - over / 4)
                o.scale = Vector(o.scale) * sc
                y = floor
            o.location.y = y
            o.rotation_euler = Euler(Vector(o.rotation_euler) + spin * 0.03 * d)
            key(o, F, "location", "rotation_euler", "scale")

# ================================================================ the khatas, pages, pen
ink_meta = json.load(open(os.path.join(ART, "p00.json")))
child = lambda root, prefix: next(c for c in root.children if c.name.startswith(prefix))

blue = K.khata("Blue", K.BLUE, K.BLUE_PAGE)
green = K.khata("Green", K.GREEN, K.GREEN_PAGE)
hinge = bpy.data.objects.new("Hinge", None); scene.collection.objects.link(hinge)
hinge.parent = blue; hinge.location = (-W / 2, -T / 2, 0)
front = child(blue, "Front"); front.parent = hinge; front.location = (W / 2, T / 2, 0)

PW_, PH_, RC = W - 0.0012, Hh - 0.0009, 0.0056
SPINE_X = -W / 2 + 0.0007
NX = 96
DS = [PW_ * (0.45 * u + 0.55 * (1 - (1 - u) ** 2)) for u in (j / NX for j in range(NX + 1))]


def curve(a, lag, upto=NX):
    """A sheet's profile from the spine. a = turn angle, lag = how far the free edge trails."""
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
        cut = RC - math.sqrt(max(0.0, RC * RC - k * k)) if k > 0 else 0.0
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
    y0 = ob["y0"]
    for j, (x, y) in enumerate(curve(a, lag)):
        for v in (ob.data.vertices[2 * j], ob.data.vertices[2 * j + 1]):
            v.co.x, v.co.y = SPINE_X + x, y0 + y
    ob.data.update()


PROG = None


def sheet_mat(name, front, back, reveal=False):
    """Paper with gel ink on both faces. `reveal`: the front is laid down along the pen's path (PROG)."""
    global PROG
    m, nodes, links, bsdf = K.new_mat(name)
    mul, rr, nm, uvn = K.paper_nodes(nodes, links, bsdf, K.BLUE_PAGE, "Paper001", bump=0.9, rough=(0.8, 0.95))
    geo = nodes.new("ShaderNodeNewGeometry")
    flipn = nodes.new("ShaderNodeMapping"); flipn.inputs["Scale"].default_value = (-1, 1, 1); flipn.inputs["Location"].default_value = (1, 0, 0)
    links.new(uvn.outputs["UV"], flipn.inputs["Vector"])

    def tex(path, vec):
        t = nodes.new("ShaderNodeTexImage"); t.extension = "CLIP"
        if path:
            t.image = K.img(os.path.join(ART, path), "Non-Color")
        links.new(vec, t.inputs["Vector"])
        return t

    fi, bi = tex(front, uvn.outputs["UV"]), tex(back, flipn.outputs["Vector"])
    fmask = fi.outputs["Color"]
    dry = None
    if reveal:
        order = tex("p00_order.png", uvn.outputs["UV"])
        PROG = nodes.new("ShaderNodeValue")
        rev = nodes.new("ShaderNodeMath"); rev.operation = "LESS_THAN"
        links.new(order.outputs["Color"], rev.inputs[0]); links.new(PROG.outputs[0], rev.inputs[1])
        mk = nodes.new("ShaderNodeMath"); mk.operation = "MULTIPLY"
        links.new(fi.outputs["Color"], mk.inputs[0]); links.new(rev.outputs[0], mk.inputs[1])
        fmask = mk.outputs[0]
        age = nodes.new("ShaderNodeMath"); age.operation = "SUBTRACT"       # how long ago the pen passed
        links.new(PROG.outputs[0], age.inputs[0]); links.new(order.outputs["Color"], age.inputs[1])
        dry = nodes.new("ShaderNodeMapRange"); dry.inputs["From Max"].default_value = 0.10
        dry.inputs["To Min"].default_value, dry.inputs["To Max"].default_value = 0.07, 0.36
        links.new(age.outputs[0], dry.inputs["Value"])
    mask = nodes.new("ShaderNodeMix"); mask.data_type = "FLOAT"
    links.new(geo.outputs["Backfacing"], mask.inputs["Factor"]); links.new(fmask, mask.inputs["A"])
    if back:
        links.new(bi.outputs["Color"], mask.inputs["B"])
    else:
        mask.inputs["B"].default_value = 0
    cm = nodes.new("ShaderNodeMix"); cm.data_type = "RGBA"; cm.inputs["B"].default_value = (0.9, 0.9, 0.87, 1)
    links.new(mask.outputs["Result"], cm.inputs["Factor"]); links.new(mul.outputs["Result"], cm.inputs["A"])
    links.new(cm.outputs["Result"], bsdf.inputs["Base Color"])
    rm = nodes.new("ShaderNodeMix"); rm.data_type = "FLOAT"; rm.inputs["B"].default_value = 0.36   # dried gel: satin
    if dry:
        links.new(dry.outputs["Result"], rm.inputs["B"])                                            # wet behind the nib
    links.new(mask.outputs["Result"], rm.inputs["Factor"]); links.new(rr.outputs["Result"], rm.inputs["A"])
    links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])
    bp = nodes.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = 0.00009; bp.inputs["Strength"].default_value = 0.9
    links.new(mask.outputs["Result"], bp.inputs["Height"]); links.new(nm.outputs["Normal"], bp.inputs["Normal"])   # ink stands proud
    links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


NTURN = 5                                    # sheets that turn; one more stays as the last right-hand page
Y_TOP = -TP / 2 - 0.0009
sheets = []
for i in range(NTURN + 1):
    f_img = "p00_ink.png" if i == 0 else f"p{2 * i:02d}_ink.png"
    b_img = f"p{2 * i + 1:02d}_ink.png" if i < NTURN else None
    sheets.append(make_sheet(f"Sheet{i}", sheet_mat(f"Sheet{i}", f_img, b_img, reveal=(i == 0)), Y_TOP + 0.00014 * i))
page = sheets[0]
TURN0, TURN_GAP, TURN_LEN = 648, 28, 36


def on_page(px, py):
    """Ink-texture pixel → world point on the writing page."""
    d = px / ink_meta["w"] * PW_
    j = min(range(NX + 1), key=lambda k: abs(DS[k] - d))
    x, y = curve(0.0, 0.0, j)[-1]
    return BOOK + V(SPINE_X + x, Y_TOP + y, (0.5 - py / ink_meta["h"]) * PH_)


pen = K.gelly_roll(capped=True)
cap = child(pen, "Cap")
CAP_ON = Vector(cap.location)
loose = K.gelly_roll(capped=True)            # only its cap is ever shown: the one left lying on the desk
loose_cap = child(loose, "Cap")
loose_hidden = [c for c in loose.children_recursive if c != loose_cap and c not in loose_cap.children_recursive]

WRITE_Q = V(0.5, -0.62, -0.6).normalized().to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), math.radians(200))
REST_NIB = V(0.076, DESK - 0.0058, BZ + 0.062)
REST_Q = V(0.07, 0.0, -1).normalized().to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), math.radians(75))
HOVER = (V(0.118, DESK - 0.075, BZ - 0.03), WRITE_Q)
SET_NIB = V(-0.062, DESK - T - 0.0056, BZ - 0.062)
SET_Q = V(0.83, 0.0, 0.55).normalized().to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), math.radians(250))
CAP_SLIDE = 0.052


def line_point(wp, wobble=True):
    lines = ink_meta["lines"]
    p = min(wp, 0.9999) * len(lines); li = int(p); fr = p - li; Ln = lines[li]
    px = Ln["x"] + fr * Ln["w"]
    py = Ln["y"] - 52 + Ln.get("slope", 0) * fr * Ln["w"]
    if wobble:
        py += math.sin(fr * Ln["w"] * 0.11) * 26 + math.sin(fr * Ln["w"] * 0.047) * 15
    return on_page(px, py)


def pen_at(F):
    """(nib, quaternion) of the pen at frame F."""
    lift = V(0, -1, 0)
    if F <= 315:
        return REST_NIB.copy(), REST_Q.copy()
    if F <= 345:
        k = ramp(F, 315, 345)
        return REST_NIB.lerp(HOVER[0], k) + lift * 0.02 * math.sin(k * math.pi), REST_Q.slerp(WRITE_Q, k)
    start = line_point(0.0)
    if F <= 440:                              # over to the first line; a breath of doubt; then down
        k = ramp(F, 396, 424)
        dip = 0.009 * math.sin(clamp((F - 412) / 14) * math.pi) + 0.014 * ramp(F, 431, 440)
        return HOVER[0].lerp(start + lift * 0.014, k) - lift * dip * k, WRITE_Q.copy()
    if F <= 600:
        return line_point((F - 440) / 160), WRITE_Q.copy()
    end = line_point(1.0)
    k = ramp(F, 600, 640)
    nib = end.lerp(REST_NIB, k) + lift * 0.05 * math.sin(k * math.pi)
    if F <= 850:
        return nib, WRITE_Q.slerp(REST_Q, k)
    k = ramp(F, 852, 894)
    return REST_NIB.lerp(SET_NIB, k) + lift * 0.06 * math.sin(k * math.pi), REST_Q.slerp(SET_Q, k)


# ================================================================ the desk, the room, the light
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, DESK, 0), rotation=(math.radians(90), 0, 0))
desk = bpy.context.active_object
m, nodes, links, b = K.new_mat("Desk")
K.paper_nodes(nodes, links, b, K.WALL, "Paper001", tile=(18, 18), bump=0.25, rough=(0.9, 1.0))
desk.data.materials.append(m)

world = bpy.data.worlds.new("W"); world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
envs = []
for path, rot in ((os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles", "studiolights", "world", "interior.exr"), 200),
                  (os.path.join(K.TEX, "studio.hdr"), 110)):
    e = wn.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(path)
    mp = wn.new("ShaderNodeMapping"); tc = wn.new("ShaderNodeTexCoord"); mp.inputs["Rotation"].default_value[2] = math.radians(rot)
    wl.new(tc.outputs["Generated"], mp.inputs["Vector"]); wl.new(mp.outputs["Vector"], e.inputs["Vector"])
    envs.append(e)
ENV = wn.new("ShaderNodeMix"); ENV.data_type = "RGBA"       # 0 = the phone's room, 1 = the quiet one
wl.new(envs[0].outputs["Color"], ENV.inputs["A"]); wl.new(envs[1].outputs["Color"], ENV.inputs["B"])
wl.new(ENV.outputs["Result"], wn["Background"].inputs["Color"])
BG = wn["Background"].inputs["Strength"]; BG.default_value = 0.3
scene.world = world


def area(name, loc, target, size, col):
    L = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
    L.data.size, L.data.color = size, col
    L.location = loc; L.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(L)
    return L


key_l = area("Key", (-0.55, -0.72, 0.6), (0, 0, 0), 0.5, (1, 0.94, 0.87))
rim_l = area("Rim", (0.55, 0.1, 0.35), (0, 0, 0), 0.4, (0.9, 0.95, 1))
fill_l = area("Fill", (0.2, -0.9, -0.5), (0, DESK, -0.3), 1.2, (0.92, 0.95, 1))

# the sun through a window: a far spot whose beam is cut into panes, with a little leaf-dapple
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SPOT")); scene.collection.objects.link(sun)
sun.data.spot_size, sun.data.spot_blend, sun.data.shadow_soft_size = math.radians(24), 0.0, 0.016
sun.data.use_nodes = True
ln, ll = sun.data.node_tree.nodes, sun.data.node_tree.links
em = ln["Emission"]
tc = ln.new("ShaderNodeTexCoord"); sp = ln.new("ShaderNodeSeparateXYZ"); ll.new(tc.outputs["Normal"], sp.inputs["Vector"])


def nmath(op, a, b=None, c=None):
    n = ln.new("ShaderNodeMath"); n.operation = op
    for sock, v in zip(n.inputs, (a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            sock.default_value = v
        else:
            ll.new(v, sock)
    return n.outputs[0]


def soft(v, edge, s=0.004):
    """1 inside |v| < edge, 0 outside, with a soft shoulder."""
    n = ln.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP"
    n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = edge - s, edge + s
    n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = 1, 0
    ll.new(nmath("ABSOLUTE", v), n.inputs["Value"])
    return n.outputs["Result"]


az = nmath("ABSOLUTE", sp.outputs["Z"])
u, v = nmath("DIVIDE", sp.outputs["X"], az), nmath("DIVIDE", sp.outputs["Y"], az)
WA, WB, BAR = 0.062, 0.15, 0.0042
pane = nmath("MULTIPLY", soft(u, WA), soft(v, WB))
for bar in (soft(u, BAR, 0.003), soft(nmath("ADD", v, WB / 3), BAR, 0.003), soft(nmath("SUBTRACT", v, WB / 3), BAR, 0.003)):
    pane = nmath("MULTIPLY", pane, nmath("SUBTRACT", 1.0, bar))
uvv = ln.new("ShaderNodeCombineXYZ"); ll.new(u, uvv.inputs["X"]); ll.new(v, uvv.inputs["Y"])
noise = ln.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 26; noise.inputs["Detail"].default_value = 2
ll.new(uvv.outputs["Vector"], noise.inputs["Vector"])
dap = ln.new("ShaderNodeMapRange"); dap.interpolation_type = "SMOOTHSTEP"
dap.inputs["From Min"].default_value, dap.inputs["From Max"].default_value = 0.42, 0.6
dap.inputs["To Min"].default_value, dap.inputs["To Max"].default_value = 0.45, 1.0
ll.new(noise.outputs["Fac"], dap.inputs["Value"])
SUN_E = ln.new("ShaderNodeValue")
ll.new(nmath("MULTIPLY", nmath("MULTIPLY", pane, dap.outputs["Result"]), SUN_E.outputs[0]), em.inputs["Strength"])
SUN_D = 3.2


def sun_at(F):
    """Morning from the upper left, evening low from the upper right; returns (patch centre, direction, colour, power)."""
    day = ramp(F, 630, 800)
    d = V(0.60, 0.66, -0.34).lerp(V(-0.72, 0.40, -0.30), day).normalized()
    c = V(-0.02, DESK, -0.20).lerp(V(0.03, DESK, -0.30), day)
    col = V(1.0, 0.93, 0.84).lerp(V(1.0, 0.70, 0.44), day)
    up = ramp(F, 74, 170)
    return c, d, col, up * lerp(185, 170, day)


# dust in the light: a few hundred motes, each drifting on its own slow loop
mote_m, nodes, links, b = K.new_mat("Mote")
b.inputs["Base Color"].default_value = (0.9, 0.88, 0.84, 1); b.inputs["Roughness"].default_value = 0.9
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1)
mote_src = bpy.context.active_object; mote_src.data.materials.append(mote_m); scene.collection.objects.unlink(mote_src)
motes = []
for i in range(170):
    o = bpy.data.objects.new(f"Mote{i}", mote_src.data); scene.collection.objects.link(o)
    r = random.uniform(0.00012, 0.00034); o.scale = (r, r, r)
    o.visible_shadow = False
    motes.append((o, V(random.uniform(-0.2, 0.2), random.uniform(-0.45, DESK - 0.02), random.uniform(-0.62, 0.2)),
                  V(random.uniform(-1, 1), random.uniform(-0.4, 0.4), random.uniform(-1, 1)) * 0.012, random.uniform(0, 6.28)))

cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); scene.collection.objects.link(cam); scene.camera = cam
cam.data.lens, cam.data.sensor_width = 70, 36
cam.data.dof.use_dof = True
cam.data.clip_start = 0.02

PAGE_C = BOOK + V(0, -T / 2, 0)
# (frame, camera position, what it looks at, f-stop) — eased between rows
SHOTS = [
    (1,   V(0, -0.70, 0),               V(0, 0, 0),                 5.6),
    (40,  V(0, -0.45, 0.004),           V(0, 0, 0.004),             4.0),   # it gets worse
    (80,  V(0, -0.70, 0),               V(0, DESK, 0),              6.3),   # face down
    (196, V(0, -0.64, -0.012),          V(0, DESK, -0.012),         6.3),   # silence
    (272, V(-0.002, -0.60, BZ),         V(-0.002, DESK, BZ),        7.1),   # the khata was there all along
    (304, V(0.058, -0.10, BZ - 0.075),  V(0.074, DESK, BZ + 0.075), 4.5),   # the cap
    (326, V(0.058, -0.10, BZ - 0.075),  V(0.074, DESK, BZ + 0.075), 4.5),
    (388, V(BX, -0.56, BZ),             PAGE_C,                     7.1),   # the cover opens
    (436, V(BX - 0.085, 0.045, BZ - 0.12), PAGE_C + V(-0.03, 0, 0.035), 4.0),   # the blank page
    (608, V(BX, PAGE_C.y - 0.80, BZ),   PAGE_C,                     8.0),   # the whole statement
    (HOLD, V(BX, PAGE_C.y - 0.80, BZ),  PAGE_C,                     8.0),
    (690, V(-0.086, DESK - 1.36, -0.31), V(-0.086, DESK, -0.31),    9.0),   # days go by; the phone is still there
    (800, V(-0.086, DESK - 1.32, -0.315), V(-0.086, DESK, -0.315),  9.0),
    (880, V(0, DESK - 1.47, -0.455),    V(0, DESK, -0.455),         9.0),   # the set
    (N,   V(0, DESK - 1.45, -0.455),    V(0, DESK, -0.455),         9.0),
]
MACRO_OFF = V(-0.062, -0.078, -0.125)


def cam_at(F):
    F = clamp(F, 1, N)
    for (f0, p0, t0, s0), (f1, p1, t1, s1) in zip(SHOTS, SHOTS[1:]):
        if f0 <= F <= f1:
            k = ramp(F, f0, f1)
            pos, tgt, fs = p0.lerp(p1, k), t0.lerp(t1, k), lerp(s0, s1, k)
            break
    w = ramp(F, 432, 452) * (1 - ramp(F, 500, 600))     # ride with the nib while it writes
    if w > 0:
        n = line_point(clamp((F - 440) / 160), wobble=False)
        pos, tgt, fs = pos.lerp(n + MACRO_OFF, w), tgt.lerp(n + V(0.012, 0, 0.004), w), lerp(fs, 16, w)
    return pos, tgt, fs


# ================================================================ choreography (rigid things are keyframed)
for F in range(0, N + 2):
    k = ramp(F, 50, 120)
    ENV.inputs["Factor"].default_value = k; ENV.inputs["Factor"].keyframe_insert("default_value", frame=F)
    key_l.data.energy = lerp(25, 4.5, k); rim_l.data.energy = lerp(11, 0, k); fill_l.data.energy = lerp(0, 5, k)
    for L in (key_l, rim_l, fill_l):
        L.data.keyframe_insert("energy", frame=F)
    c, d, col, power = sun_at(F)
    sun.location = c - d * SUN_D
    sun.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sun.data.color = col; SUN_E.outputs[0].default_value = power
    key(sun, F, "location", "rotation_euler"); sun.data.keyframe_insert("color", frame=F); SUN_E.outputs[0].keyframe_insert("default_value", frame=F)

    opened = ramp(F, 335, 385) * (1 - ramp(F, 806, 838))
    sset = ramp(F, 842, 884)
    blue.location = BOOK + V(lerp(0, -0.070, sset), 0, 0)
    blue.rotation_euler = Euler((0, 0.05 * sset, 0))
    key(blue, F, "location", "rotation_euler")
    hinge.rotation_euler = (0, 0, -(math.pi + 0.064) * opened); key(hinge, F, "rotation_euler")

    e = 1 - (1 - clamp((F - 846) / 46)) ** 3          # slides up the desk and settles
    green.location = (0.082, DESK - T / 2, lerp(-1.05, BZ - 0.012, e))
    green.rotation_euler = Euler((0, lerp(0.22, -0.05, e), 0))
    key(green, F, "location", "rotation_euler")

    nib, q = pen_at(F)
    pen.location, pen.rotation_euler = nib, q.to_euler()
    key(pen, F, "location", "rotation_euler")
    off = ramp(F, 288, 312) * (1 - ramp(F, 806, 832))
    cap.location = CAP_ON - V(0, 0, CAP_SLIDE * off); key(cap, F, "location")

    pos, tgt, fs = cam_at(F)
    cam.location = pos
    cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (tgt - pos).length
    cam.data.dof.aperture_fstop = fs
    key(cam, F, "location", "rotation_euler"); cam.data.dof.keyframe_insert("focus_distance", frame=F); cam.data.dof.keyframe_insert("aperture_fstop", frame=F)

    for o, p0, vel, ph in motes:
        o.location = p0 + vel * math.sin(F / 140 + ph) * 3 + V(0, 0.01 * math.sin(F / 90 + ph * 2), 0)
        key(o, F, "location")

loose.location, loose.rotation_euler = REST_NIB, REST_Q.to_euler()
loose_cap.location = CAP_ON - V(0, 0, CAP_SLIDE)

for act in bpy.data.actions:
    try:
        curves = act.fcurves
    except AttributeError:
        curves = [fc for layer in act.layers for strip in layer.strips for cb in strip.channelbags for fc in cb.fcurves]
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def tree(o):
    return [o] + list(o.children_recursive)


def per_frame(F):
    """Everything that is not a keyframe: which things exist, paper shapes, ink progress."""
    for o in swarm_objs:
        o.hide_render = F > A_END
    for o in tree(green):
        o.hide_render = F < 840
    away = 313 <= F <= 831                    # the pen is off doing its work; its cap waits on the desk
    for o in tree(cap):
        o.hide_render = away
    for o in tree(loose_cap):
        o.hide_render = not away
    for o in loose_hidden:
        o.hide_render = True
    for o, *_ in motes:
        o.hide_render = F < 86
    book_open = 330 <= F <= 842
    back = clamp((F - 802) / 26)
    for i, sh in enumerate(sheets):
        sh.hide_render = not book_open
        t = clamp((F - (TURN0 + i * TURN_GAP)) / TURN_LEN) if i < NTURN else 0.0
        t = min(t, 1 - back)
        e = t * t * (3 - 2 * t)
        shape(sh, e * (math.pi + 0.058 - i * 0.011), math.sin(e * math.pi) * 1.15)
    PROG.outputs[0].default_value = clamp((F - 440) / 160) * 1.04
    # banners follow loop-time. Blender wraps the scene frame into the sequence first, then adds the offset
    want = (int(round(tau[min(F, A_END)])) - 1) % P.LOOP + 1
    P.over.image_user.frame_offset = want - ((F - 1) % P.LOOP + 1)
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
# light on memory (8 GB Macs): render in tiles, cap texture size, rebuild nothing between frames we don't need
scene.cycles.use_auto_tile = True
scene.cycles.tile_size = 512
scene.render.use_persistent_data = False
try:
    scene.cycles.texture_limit_render = "2048"
except Exception:
    pass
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
scene.frame_set(HOLD); per_frame(HOLD); bpy.context.view_layer.update()
corners = [world_to_camera_view(scene, cam, blue.matrix_world @ Vector((SPINE_X + dx, Y_TOP, dz))) for dx in (0, PW_) for dz in (-PH_ / 2, PH_ / 2)]
rect = [min(c.x for c in corners), 1 - max(c.y for c in corners), max(c.x for c in corners), 1 - min(c.y for c in corners)]
json.dump(dict(frames=N, hold=HOLD, pageRect=[round(v, 5) for v in rect], ink=ink_meta), open(os.path.join(HERE, "out", "story_meta.json"), "w"))

todo = ONLY or (list(range(1, N + 1, 2)) + list(range(2, N + 1, 2)))
for F in todo:
    path = os.path.join(OUT, f"f_{F:04d}.png")
    if os.path.exists(path):
        continue
    scene.frame_set(F)
    per_frame(F)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
print("STORY_DONE")
