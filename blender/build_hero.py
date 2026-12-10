"""
khata. — photoreal hero stills of the khata and the Sakura Gelly Roll (Cycles).

    BL=/Applications/Blender.app/Contents/MacOS/Blender
    $BL --background --python blender/build_hero.py -- --shot set      # both khatas + capped pen
    $BL --background --python blender/build_hero.py -- --shot macro    # cover corner, page edges, pen tip
    options: --res 1600 --samples 160

Real-world construction, in metres:
    cover   0.45 mm card, soft-touch, wraps front → spine → back; printed off-white logo
    block   ~8.6 mm of coloured paper, trimmed flush; individual sheets visible on three edges
    pen     Sakura Gelly Roll 08 white (XPGB08#50), 153 mm capped: frosted PP barrel over a white
            ink column, black barrel print + stock label, white cone, steel tip, white cap with clip
Scanned paper (ambientCG Paper001/006, CC0) drives normal + roughness; HDRI: Poly Haven studio_small_08 (CC0).
"""
import math, os, sys
import bmesh, bpy
from mathutils import Euler, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda k, d: type(d)(argv[argv.index(k) + 1]) if k in argv else d
SHOT, RES, SAMPLES = arg("--shot", "set"), arg("--res", 1600), arg("--samples", 160)

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "textures")
ART = os.path.join(HERE, "hero_assets")
WALL = (0.70, 0.67, 0.625)
BLUE, BLUE_PAGE = (0.0015, 0.0091, 0.0865), (0.0033, 0.0144, 0.1384)   # #051853 / #0a2068 linear
GREEN, GREEN_PAGE = (0.0, 0.2961, 0.1170), (0.0012, 0.3515, 0.1441)    # #009460 / #04a06a linear

if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
_img_cache = {}


def img(path, cs="sRGB"):
    if path not in _img_cache:
        i = bpy.data.images.load(path)
        i.colorspace_settings.name = cs
        _img_cache[path] = i
    return _img_cache[path]


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    return m, nt.nodes, nt.links, nt.nodes["Principled BSDF"]


def paper_nodes(nodes, links, bsdf, tint, scan="Paper001", tile=(1.4, 2.0), bump=0.6, rough=(0.62, 0.86)):
    """Scanned paper: fibre normal, roughness variation, and a little of its albedo mottling over `tint`."""
    uv = nodes.new("ShaderNodeTexCoord")
    mp = nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (*tile, 1)
    links.new(uv.outputs["UV"], mp.inputs["Vector"])
    base = os.path.join(TEX, scan, f"{scan}_2K-JPG_")
    col = nodes.new("ShaderNodeTexImage"); col.image = img(base + "Color.jpg")
    nrm = nodes.new("ShaderNodeTexImage"); nrm.image = img(base + "NormalGL.jpg", "Non-Color")
    rgh = nodes.new("ShaderNodeTexImage"); rgh.image = img(base + "Roughness.jpg", "Non-Color")
    for t in (col, nrm, rgh):
        links.new(mp.outputs["Vector"], t.inputs["Vector"])
    # albedo: tint × (scan normalised around 1) so fibres and mottling survive on any colour
    bw = nodes.new("ShaderNodeRGBToBW"); links.new(col.outputs["Color"], bw.inputs["Color"])
    var = nodes.new("ShaderNodeMapRange")
    var.inputs["From Min"].default_value, var.inputs["From Max"].default_value = 0.55, 0.95
    var.inputs["To Min"].default_value, var.inputs["To Max"].default_value = 0.7, 1.05
    links.new(bw.outputs["Val"], var.inputs["Value"])
    mul = nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1
    mul.inputs["A"].default_value = (*tint, 1)
    links.new(var.outputs["Result"], mul.inputs["B"])
    rr = nodes.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = rough
    links.new(rgh.outputs["Color"], rr.inputs["Value"])
    nm = nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = bump
    links.new(nrm.outputs["Color"], nm.inputs["Color"])
    dsp = nodes.new("ShaderNodeTexImage"); dsp.image = img(base + "Displacement.jpg", "Non-Color")
    links.new(mp.outputs["Vector"], dsp.inputs["Vector"])
    hb = nodes.new("ShaderNodeBump"); hb.inputs["Strength"].default_value = min(1.0, bump * 0.6); hb.inputs["Distance"].default_value = 0.00006
    links.new(dsp.outputs["Color"], hb.inputs["Height"]); links.new(nm.outputs["Normal"], hb.inputs["Normal"])
    nm = hb  # downstream nodes chain from the combined normal
    links.new(mul.outputs["Result"], bsdf.inputs["Base Color"])
    links.new(rr.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Sheen Weight"].default_value = 0.08   # paper's soft edge glow at grazing angles
    bsdf.inputs["Sheen Roughness"].default_value = 0.5
    return mul, rr, nm, uv


def cover_mat(name, tint, logo=True):
    m, nodes, links, bsdf = new_mat(name)
    mul, rr, nm, uv = paper_nodes(nodes, links, bsdf, tint, "Paper006", tile=(1.2, 1.7), bump=1.4, rough=(0.72, 0.93))
    if logo:
        lg = nodes.new("ShaderNodeTexImage"); lg.image = img(os.path.join(ART, "logo.png")); lg.extension = "CLIP"
        links.new(uv.outputs["UV"], lg.inputs["Vector"])
        tcn = nodes.new("ShaderNodeTexCoord"); sepn = nodes.new("ShaderNodeSeparateXYZ")
        links.new(tcn.outputs["Normal"], sepn.inputs["Vector"])
        outw = nodes.new("ShaderNodeMath"); outw.operation = "LESS_THAN"; outw.inputs[1].default_value = -0.5
        links.new(sepn.outputs["Y"], outw.inputs[0])   # object-space normal: the front face looks down -Y
        la = nodes.new("ShaderNodeMath"); la.operation = "MULTIPLY"
        links.new(lg.outputs["Alpha"], la.inputs[0]); links.new(outw.outputs[0], la.inputs[1])
        mix = nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        links.new(la.outputs[0], mix.inputs["Factor"])
        links.new(mul.outputs["Result"], mix.inputs["A"])
        mix.inputs["B"].default_value = (0.87, 0.83, 0.78, 1)
        links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        # printed ink sits a few microns proud and a little smoother than the stock
        bp = nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12; bp.inputs["Distance"].default_value = 0.00004
        links.new(la.outputs[0], bp.inputs["Height"]); links.new(nm.outputs["Normal"], bp.inputs["Normal"])
        links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def block_mat(name, tint, thickness, sheets=62):
    """Page block: paper on the faces, a visible stack of sheets on the trimmed edges."""
    m, nodes, links, bsdf = new_mat(name)
    mul, rr, nm, uv = paper_nodes(nodes, links, bsdf, tint, "Paper001", bump=0.8, rough=(0.8, 0.95))
    tc = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ"); links.new(tc.outputs["Object"], sep.inputs["Vector"])
    # each sheet: a soft ridge; neighbours differ slightly in tone and how far they sit out
    wob = nodes.new("ShaderNodeTexNoise"); wob.inputs["Scale"].default_value = 14
    links.new(tc.outputs["Object"], wob.inputs["Vector"])
    yy = nodes.new("ShaderNodeMath"); yy.operation = "MULTIPLY_ADD"
    yy.inputs[1].default_value = sheets / thickness
    links.new(sep.outputs["Y"], yy.inputs[0]); links.new(wob.outputs["Fac"], yy.inputs[2])
    fr = nodes.new("ShaderNodeMath"); fr.operation = "FRACT"; links.new(yy.outputs[0], fr.inputs[0])
    ridge = nodes.new("ShaderNodeMath"); ridge.operation = "PINGPONG"; ridge.inputs[1].default_value = 0.5
    links.new(fr.outputs[0], ridge.inputs[0])
    fl = nodes.new("ShaderNodeMath"); fl.operation = "FLOOR"; links.new(yy.outputs[0], fl.inputs[0])
    wn = nodes.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "1D"; links.new(fl.outputs[0], wn.inputs["W"])
    # only on the edges (object-space normal not along the thickness axis)
    nrm = nodes.new("ShaderNodeSeparateXYZ"); links.new(tc.outputs["Normal"], nrm.inputs["Vector"])
    ab = nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; links.new(nrm.outputs["Y"], ab.inputs[0])
    edge = nodes.new("ShaderNodeMath"); edge.operation = "LESS_THAN"; edge.inputs[1].default_value = 0.5
    links.new(ab.outputs[0], edge.inputs[0])
    shade = nodes.new("ShaderNodeMapRange")
    shade.inputs["From Max"].default_value = 0.5
    shade.inputs["To Min"].default_value, shade.inputs["To Max"].default_value = 0.35, 1.25
    links.new(ridge.outputs[0], shade.inputs["Value"])
    tone = nodes.new("ShaderNodeMapRange")
    tone.inputs["To Min"].default_value, tone.inputs["To Max"].default_value = 0.8, 1.3
    links.new(wn.outputs["Value"], tone.inputs["Value"])
    k = nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"
    links.new(shade.outputs["Result"], k.inputs[0]); links.new(tone.outputs["Result"], k.inputs[1])
    kk = nodes.new("ShaderNodeMix"); kk.data_type = "FLOAT"; kk.inputs["A"].default_value = 1.0
    links.new(edge.outputs[0], kk.inputs["Factor"]); links.new(k.outputs[0], kk.inputs["B"])
    out = nodes.new("ShaderNodeMix"); out.data_type = "RGBA"; out.blend_type = "MULTIPLY"; out.inputs["Factor"].default_value = 1
    links.new(mul.outputs["Result"], out.inputs["A"]); links.new(kk.outputs["Result"], out.inputs["B"])
    links.new(out.outputs["Result"], bsdf.inputs["Base Color"])
    bp = nodes.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = 0.00012
    links.new(edge.outputs[0], bp.inputs["Strength"]); links.new(ridge.outputs[0], bp.inputs["Height"])
    links.new(nm.outputs["Normal"], bp.inputs["Normal"]); links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


# ---------------------------------------------------------------- geometry helpers
def outline(w, h, r, seg=14, round_left=True):
    pts = []
    for cx, cz, a0, rd in ((w/2-r, -h/2+r, -90, True), (w/2-r, h/2-r, 0, True), (-w/2+r, h/2-r, 90, round_left), (-w/2+r, -h/2+r, 180, round_left)):
        if rd:
            for i in range(seg + 1):
                a = math.radians(a0 + 90 * i / seg)
                pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
        else:
            a = math.radians(a0 + 45)
            pts.append((cx + r * math.copysign(1, math.cos(a)), cz + r * math.copysign(1, math.sin(a))))
    return pts


def slab(name, pts, y0, y1, mat, w, h, bevel=0.0, parent=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    f = [bm.verts.new((x, y0, z)) for x, z in pts]; b = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(list(reversed(f))); bm.faces.new(b)
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((f[i], f[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        for l in face.loops:
            l[uv].uv = (l.vert.co.x / w + 0.5, l.vert.co.z / h + 0.5)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    if bevel:
        md = ob.modifiers.new("b", "BEVEL"); md.width, md.segments, md.limit_method, md.angle_limit = bevel, 3, "ANGLE", math.radians(40)
        md.harden_normals = True
    ob.parent = parent
    return ob


def lathe(name, prof, mat, seg=72, parent=None, split=35):
    """Revolve (r, z) profile around Z. UV: u around, v along."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    zs = [z for _, z in prof]; z0, z1 = min(zs), max(zs)
    rings = []
    for r, z in prof:
        rings.append([bm.verts.new((0, 0, z))] if r < 1e-7 else [bm.verts.new((r * math.cos(math.tau * i / seg), r * math.sin(math.tau * i / seg), z)) for i in range(seg)])
    uv = bm.loops.layers.uv.new("UVMap")
    for A, B in zip(rings, rings[1:]):
        if len(A) == 1 and len(B) == 1:
            continue
        for i in range(seg):
            j = (i + 1) % seg
            if len(A) == 1: vs, us = (A[0], B[i], B[j]), (i + .5, i, i + 1)
            elif len(B) == 1: vs, us = (A[i], A[j], B[0]), (i, i + 1, i + .5)
            else: vs, us = (A[i], A[j], B[j], B[i]), (i, i + 1, i + 1, i)
            face = bm.faces.new(vs)
            for l, u in zip(face.loops, us):
                l[uv].uv = (u / seg, (l.vert.co.z - z0) / (z1 - z0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    es = ob.modifiers.new("split", "EDGE_SPLIT"); es.split_angle = math.radians(split)
    ob.parent = parent
    return ob


# ---------------------------------------------------------------- khata
W, Hh, TC, TP, R = 0.148, 0.210, 0.00045, 0.0086, 0.006
T = TP + 2 * TC


def khata(name, cover, page):
    root = bpy.data.objects.new(name, None); scene.collection.objects.link(root)
    cm, cm_plain = cover_mat(name + "Cover", cover), cover_mat(name + "CoverPlain", cover, logo=False)
    o = outline(W, Hh, R, round_left=False)
    slab("Front", o, -T / 2, -T / 2 + TC, cm, W, Hh, bevel=0.00012, parent=root)
    slab("Back", o, T / 2 - TC, T / 2, cm_plain, W, Hh, bevel=0.00012, parent=root)
    # spine: the cover card wrapping round the glued edge — a soft, slightly flattened curve
    me = bpy.data.meshes.new("Spine"); bm = bmesh.new(); SEG = 18
    shells = ([], [])
    for k in range(SEG + 1):
        a = math.pi / 2 + math.pi * k / SEG
        for lst, rad in zip(shells, (T / 2, T / 2 - TC)):
            lst.append([bm.verts.new((-W / 2 + rad * math.cos(a) * 0.42, rad * math.sin(a), z)) for z in (-Hh / 2, Hh / 2)])
    for k in range(SEG):
        for lst in shells:
            bm.faces.new((lst[k][0], lst[k + 1][0], lst[k + 1][1], lst[k][1]))
        for e in (0, 1):
            bm.faces.new((shells[0][k][e], shells[1][k][e], shells[1][k + 1][e], shells[0][k + 1][e]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        for l in face.loops:
            l[uv].uv = (0.01, l.vert.co.z / Hh + 0.5)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    sp = bpy.data.objects.new("Spine", me); scene.collection.objects.link(sp); sp.data.materials.append(cm_plain); sp.parent = root
    # page block, trimmed flush with the cover on three sides (a hair inside so the card edge reads)
    INS = 0.00035
    po = [(x - INS / 2, z) for x, z in outline(W - INS, Hh - 2 * INS, R - INS, round_left=False)]
    slab("Block", po, -TP / 2, TP / 2, block_mat(name + "Block", page, TP), W, Hh, parent=root)
    return root


# ---------------------------------------------------------------- Sakura Gelly Roll 08, white (axis = Z, nib at z = 0)
def gelly_roll(capped=True):
    root = bpy.data.objects.new("Pen", None); scene.collection.objects.link(root)
    RB = 0.00395  # barrel radius (7.9 mm)

    m, nodes, links, steel = new_mat("Steel")
    steel.inputs["Base Color"].default_value = (0.62, 0.62, 0.63, 1); steel.inputs["Metallic"].default_value = 1
    steel.inputs["Roughness"].default_value = 0.22
    lathe("Tip", [(0, 0.0), (0.00022, 0.00004), (0.00036, 0.00022), (0.0004, 0.0005), (0.00052, 0.0009), (0.00105, 0.0036), (0.0013, 0.0042)], m, parent=root)

    white, nodes, links, b = new_mat("WhitePP")     # opaque moulded polypropylene: slightly waxy
    b.inputs["Base Color"].default_value = (0.86, 0.86, 0.84, 1); b.inputs["Roughness"].default_value = 0.34
    b.inputs["Subsurface Weight"].default_value = 0.35; b.inputs["Subsurface Radius"].default_value = (0.002, 0.002, 0.002)
    b.inputs["Subsurface Scale"].default_value = 0.4
    lathe("Cone", [(0.0013, 0.0042), (0.00135, 0.0044), (0.0034, 0.0150), (0.0036, 0.0158)], white, parent=root)

    frost, nodes, links, b = new_mat("FrostedPP")   # the translucent barrel
    b.inputs["Base Color"].default_value = (0.93, 0.94, 0.94, 1)
    b.inputs["Transmission Weight"].default_value = 0.8
    b.inputs["Roughness"].default_value = 0.58; b.inputs["IOR"].default_value = 1.49
    # barrel print: black ink + white stock label, opaque over the frosted plastic
    lab = nodes.new("ShaderNodeTexImage"); lab.image = img(os.path.join(ART, "pen_label.png")); lab.extension = "CLIP"
    uvn = nodes.new("ShaderNodeTexCoord"); mp = nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value[2] = math.radians(90)   # label runs along the barrel
    mp.inputs["Location"].default_value = (1.0, 0.0, 0)
    links.new(uvn.outputs["UV"], mp.inputs["Vector"]); links.new(mp.outputs["Vector"], lab.inputs["Vector"])
    colmix = nodes.new("ShaderNodeMix"); colmix.data_type = "RGBA"; colmix.inputs["A"].default_value = (0.93, 0.94, 0.94, 1)
    links.new(lab.outputs["Alpha"], colmix.inputs["Factor"]); links.new(lab.outputs["Color"], colmix.inputs["B"])
    links.new(colmix.outputs["Result"], b.inputs["Base Color"])
    tr = nodes.new("ShaderNodeMath"); tr.operation = "MULTIPLY_ADD"; tr.inputs[1].default_value = -0.8; tr.inputs[2].default_value = 0.8
    links.new(lab.outputs["Alpha"], tr.inputs[0]); links.new(tr.outputs[0], b.inputs["Transmission Weight"])
    # barrel: collar (a touch wider) then the long straight tube, 118 mm of printable length
    Z0, Z1 = 0.0158, 0.1338
    lathe("Collar", [(0.0036, 0.0158), (0.0042, 0.0160), (0.0042, 0.0246), (RB, 0.0249)], frost_plain(), parent=root)
    lathe("Barrel", [(RB, Z0 + 0.0091), (RB, Z1)], frost, parent=root)

    ink, nodes, links, b = new_mat("WhiteInk")
    b.inputs["Base Color"].default_value = (0.95, 0.95, 0.93, 1); b.inputs["Roughness"].default_value = 0.5
    lathe("InkColumn", [(0, 0.012), (0.0031, 0.0125), (0.0031, 0.118), (0, 0.1182)], ink, seg=32, parent=root)
    # ribbed end plug
    plug = [(RB, Z1)]
    z = Z1
    for _ in range(3):
        plug += [(RB, z + 0.0012), (RB - 0.00035, z + 0.0014), (RB - 0.00035, z + 0.0021), (RB, z + 0.0023)]
        z += 0.0023
    plug += [(RB, z + 0.002), (RB - 0.0006, z + 0.0027), (0, z + 0.0027)]
    lathe("Plug", plug, white, parent=root)
    END = z + 0.0027

    # cap: 9.9 mm, domed, with a flat clip running past its mouth
    cap = bpy.data.objects.new("Cap", None); scene.collection.objects.link(cap); cap.parent = root
    RC, LC = 0.00495, 0.036
    lathe("CapBody", [(RC - 0.0006, 0), (RC + 0.00035, 0.0001), (RC + 0.00035, 0.0016), (RC, 0.0019), (RC, LC - 0.0045),
                      (RC * 0.92, LC - 0.0022), (RC * 0.7, LC - 0.0007), (RC * 0.35, LC - 0.0001), (0, LC)], white, parent=cap)
    bpy.ops.mesh.primitive_cube_add(size=1)
    clip = bpy.context.active_object; clip.name = "Clip"
    clip.scale = (0.0028, 0.0011, 0.033); clip.location = (0, -(RC + 0.0011), 0.0125)
    bv = clip.modifiers.new("b", "BEVEL"); bv.width, bv.segments = 0.00045, 4
    clip.data.materials.append(white); clip.parent = cap
    bpy.ops.mesh.primitive_cube_add(size=1)   # the bridge that joins clip to cap
    br = bpy.context.active_object; br.scale = (0.0028, 0.0022, 0.005); br.location = (0, -(RC + 0.0002), 0.0265)
    bv = br.modifiers.new("b", "BEVEL"); bv.width, bv.segments = 0.0004, 3
    br.data.materials.append(white); br.parent = cap
    if capped:   # cap over the nib: its closed end 2 mm beyond the tip, mouth toward the barrel
        cap.rotation_euler = (math.pi, 0, 0); cap.location = (0, 0, LC - 0.002)
    else:        # posted on the tail
        cap.location = (0, 0, END - 0.012)
    return root


def frost_plain():
    m, nodes, links, b = new_mat("FrostedPlain")
    b.inputs["Base Color"].default_value = (0.93, 0.94, 0.94, 1); b.inputs["Transmission Weight"].default_value = 0.9
    b.inputs["Roughness"].default_value = 0.5; b.inputs["IOR"].default_value = 1.49
    return m


def main():
    # ---------------------------------------------------------------- stage
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0.11, 0), rotation=(math.radians(90), 0, 0))
    wall = bpy.context.active_object
    m, nodes, links, b = new_mat("Wall")
    paper_nodes(nodes, links, b, WALL, "Paper001", tile=(18, 18), bump=0.25, rough=(0.9, 1.0))
    wall.data.materials.append(m)

    world = bpy.data.worlds.new("W"); world.use_nodes = True
    wn, wl = world.node_tree.nodes, world.node_tree.links
    env = wn.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(TEX, "studio.hdr"))
    wm = wn.new("ShaderNodeMapping"); wtc = wn.new("ShaderNodeTexCoord"); wm.inputs["Rotation"].default_value[2] = math.radians(110)
    wl.new(wtc.outputs["Generated"], wm.inputs["Vector"]); wl.new(wm.outputs["Vector"], env.inputs["Vector"])
    wl.new(env.outputs["Color"], wn["Background"].inputs["Color"]); wn["Background"].inputs["Strength"].default_value = 0.3
    scene.world = world
    key = bpy.data.objects.new("Key", bpy.data.lights.new("Key", "AREA"))
    key.data.energy, key.data.size, key.data.color = 15, 0.5, (1, 0.94, 0.86)
    key.location = (-0.55, -0.75, 0.6); key.rotation_euler = (-key.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(key)

    blue = khata("Blue", BLUE, BLUE_PAGE)
    green = khata("Green", GREEN, GREEN_PAGE)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); scene.collection.objects.link(cam); scene.camera = cam
    cam.data.sensor_width = 36; cam.data.dof.use_dof = True


    def look(frm, to, lens, fstop):
        cam.location = frm
        cam.rotation_euler = (Vector(to) - Vector(frm)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens, cam.data.dof.aperture_fstop = lens, fstop
        cam.data.dof.focus_distance = (Vector(to) - Vector(frm)).length


    def place_pen(pen, nib, toward):
        """Put the nib at `nib`, barrel pointing along `toward`."""
        pen.location = nib
        pen.rotation_euler = Vector(toward).normalized().to_track_quat("Z", "Y").to_euler()


    def raking(loc, target, power, size=0.25):
        L = bpy.data.objects.new("Rake", bpy.data.lights.new("Rake", "AREA"))
        L.data.energy, L.data.size, L.data.color = power, size, (1, 0.96, 0.9)
        L.location = loc; L.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(L)


    if SHOT == "set":
        blue.location, blue.rotation_euler = (-0.088, 0, 0), Euler((0.02, 0, 0.10))
        green.location, green.rotation_euler = (0.088, 0.022, 0), Euler((0, 0, -0.10))
        # capped pen lies across the front, nib low-left, tail lifted toward the lens
        place_pen(gelly_roll(capped=True), (-0.066, -0.03, -0.062), (0.83, -0.12, 0.55))
        raking((-0.5, -0.45, 0.4), (0, 0, 0), 5, 0.3)
        look((0, -0.92, 0.0), (0, 0, 0), 85, 9)
    else:  # macro: the lower fore-edge corner — cover grain, card edge, the stack of sheets — and the nib
        green.location = (5, 0, 0)
        place_pen(gelly_roll(capped=False), (0.046, -0.0062, -0.072), (-0.62, -0.42, 0.66))
        raking((-0.2, -0.3, 0.2), (0.06, 0, -0.08), 2.2, 0.12)
        look((0.215, -0.17, -0.125), (0.066, -0.004, -0.088), 90, 13)
    scene.render.resolution_x, scene.render.resolution_y = RES, int(RES * 0.75)

    scene.render.engine = "CYCLES"
    try:
        if "--cpu" in argv:
            raise RuntimeError("cpu requested")
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"; prefs.get_devices()
        for dv in prefs.devices:
            dv.use = True
        scene.cycles.device = "GPU"
    except Exception as e:
        print("CPU render:", e)
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 10; scene.cycles.transmission_bounces = 10
    for vt in ("Khronos PBR Neutral", "Standard"):
        try:
            scene.view_settings.view_transform = vt; break
        except Exception:
            pass
    scene.view_settings.exposure = -0.2
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(HERE, "out", f"hero_{SHOT}.png")
    bpy.ops.render.render(write_still=True)
    print("HERO_DONE")


if __name__ == "__main__":
    main()
