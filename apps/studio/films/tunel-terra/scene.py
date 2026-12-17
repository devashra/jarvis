"""Cena 3D "Túnel pela Terra" (Blender/bpy, Cycles). 1080x1920, 30 fps, 150 quadros.

Uso: uv run python scene.py OUT_DIR [frame_inicial frame_final passo] [--preview]
Também grava track.json com a posição na tela da bolinha (para as camadas do Remotion).
"""
import json
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ASSETS = Path("/home/user/assets")
OUT = Path(sys.argv[1])
args = [a for a in sys.argv[2:] if not a.startswith("--")]
F0, F1, STEP = (int(args[0]), int(args[1]), int(args[2])) if args else (0, 149, 1)
PREVIEW = "--preview" in sys.argv
FPS, NF = 30, 150

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 8 if PREVIEW else 10
sc.cycles.adaptive_threshold = 0.04
sc.render.use_persistent_data = True
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = 50 if PREVIEW else 100
sc.render.fps = FPS
sc.render.image_settings.file_format = "PNG"
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.5
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Punchy"
sc.frame_start, sc.frame_end = 0, NF - 1


def ease(t):  # easeInOutCubic
    t = max(0.0, min(1.0, t))
    return 4 * t**3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def img(name, non_color=False):
    im = bpy.data.images.load(str(ASSETS / name))
    if non_color:
        im.colorspace_settings.name = "Non-Color"
    return im


# ---------- Mundo: espaço com estrelas ----------
world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
out = wn.new("ShaderNodeOutputWorld")
bg = wn.new("ShaderNodeBackground")
mix = wn.new("ShaderNodeMix")
mix.data_type = "RGBA"
tc = wn.new("ShaderNodeTexCoord")
sep = wn.new("ShaderNodeSeparateXYZ")
wl.new(tc.outputs["Generated"], sep.inputs[0])
grad_ramp = wn.new("ShaderNodeValToRGB")
grad_ramp.color_ramp.elements[0].color = (0.004, 0.012, 0.03, 1)
grad_ramp.color_ramp.elements[1].color = (0.01, 0.045, 0.075, 1)
wl.new(sep.outputs["Z"], grad_ramp.inputs[0])
vor = wn.new("ShaderNodeTexVoronoi")
vor.feature = "F1"
vor.inputs["Scale"].default_value = 420
wl.new(tc.outputs["Generated"], vor.inputs["Vector"])
star_ramp = wn.new("ShaderNodeValToRGB")
star_ramp.color_ramp.elements[0].position = 0.0
star_ramp.color_ramp.elements[0].color = (1.6, 1.7, 2.0, 1)
star_ramp.color_ramp.elements[1].position = 0.045
star_ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
wl.new(vor.outputs["Distance"], star_ramp.inputs[0])
add = wn.new("ShaderNodeMix")
add.data_type = "RGBA"
add.blend_type = "ADD"
add.inputs["Factor"].default_value = 1.0
wl.new(grad_ramp.outputs["Color"], add.inputs["A"])
wl.new(star_ramp.outputs["Color"], add.inputs["B"])
wl.new(add.outputs["Result"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 1.0
wl.new(bg.outputs[0], out.inputs[0])

# ---------- Terra (uma malha só; o shader decide superfície x interior pelo raio) ----------
R = 1.0


def earth_material():
    m = bpy.data.materials.new("Earth")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    o = n.new("ShaderNodeOutputMaterial")
    geo = n.new("ShaderNodeNewGeometry")
    length = n.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    obj_info = n.new("ShaderNodeTexCoord")
    l.new(obj_info.outputs["Object"], length.inputs[0])
    # superfície: textura equiretangular pelas coordenadas do objeto (independe do corte)
    sepo = n.new("ShaderNodeSeparateXYZ")
    l.new(obj_info.outputs["Object"], sepo.inputs[0])
    atan = n.new("ShaderNodeMath"); atan.operation = "ARCTAN2"
    l.new(sepo.outputs["Y"], atan.inputs[0]); l.new(sepo.outputs["X"], atan.inputs[1])
    u = n.new("ShaderNodeMath"); u.operation = "MULTIPLY_ADD"
    u.inputs[1].default_value = 1 / (2 * math.pi); u.inputs[2].default_value = 0.5
    l.new(atan.outputs[0], u.inputs[0])
    nz = n.new("ShaderNodeMath"); nz.operation = "DIVIDE"
    l.new(sepo.outputs["Z"], nz.inputs[0]); l.new(length.outputs["Value"], nz.inputs[1])
    asin = n.new("ShaderNodeMath"); asin.operation = "ARCSINE"
    l.new(nz.outputs[0], asin.inputs[0])
    v = n.new("ShaderNodeMath"); v.operation = "MULTIPLY_ADD"
    v.inputs[1].default_value = 1 / math.pi; v.inputs[2].default_value = 0.5
    l.new(asin.outputs[0], v.inputs[0])
    uv = n.new("ShaderNodeCombineXYZ")
    l.new(u.outputs[0], uv.inputs["X"]); l.new(v.outputs[0], uv.inputs["Y"])
    tex = n.new("ShaderNodeTexImage"); tex.image = img("earth_atmos_2048.jpg"); tex.interpolation = "Cubic"
    spec = n.new("ShaderNodeTexImage"); spec.image = img("earth_specular_2048.jpg", True)
    lights = n.new("ShaderNodeTexImage"); lights.image = img("earth_lights_2048.png")
    for t in (tex, spec, lights):
        l.new(uv.outputs[0], t.inputs["Vector"])
    surf = n.new("ShaderNodeBsdfPrincipled")
    surf.inputs["Specular IOR Level"].default_value = 0.22
    l.new(tex.outputs["Color"], surf.inputs["Base Color"])
    rough = n.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = 0.92; rough.inputs["To Max"].default_value = 0.42
    l.new(spec.outputs["Color"], rough.inputs["Value"])
    l.new(rough.outputs["Result"], surf.inputs["Roughness"])
    l.new(lights.outputs["Color"], surf.inputs["Emission Color"])
    surf.inputs["Emission Strength"].default_value = 0.25
    # interior: camadas por raio (crosta, manto, núcleo externo, núcleo interno)
    ramp = n.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "LINEAR"
    stops = [
        (0.00, (1.00, 0.92, 0.55)),  # núcleo interno
        (0.185, (1.00, 0.80, 0.30)),
        (0.195, (0.95, 0.40, 0.04)),  # núcleo externo
        (0.535, (0.80, 0.20, 0.02)),
        (0.545, (0.42, 0.06, 0.03)),  # manto
        (0.95, (0.20, 0.035, 0.025)),
        (0.958, (0.30, 0.22, 0.15)),  # crosta
        (1.00, (0.26, 0.19, 0.13)),
    ]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*stops[0][1], 1)
    cr.elements[1].position, cr.elements[1].color = stops[1][0], (*stops[1][1], 1)
    for p, c in stops[2:]:
        e = cr.elements.new(p)
        e.color = (*c, 1)
    noi = n.new("ShaderNodeTexNoise"); noi.inputs["Scale"].default_value = 7.0; noi.inputs["Detail"].default_value = 6
    l.new(obj_info.outputs["Object"], noi.inputs["Vector"])
    wob = n.new("ShaderNodeMath"); wob.operation = "MULTIPLY_ADD"
    wob.inputs[1].default_value = 0.035; wob.inputs[2].default_value = -0.0175
    l.new(noi.outputs["Fac"], wob.inputs[0])
    rr = n.new("ShaderNodeMath"); rr.operation = "ADD"
    l.new(length.outputs["Value"], rr.inputs[0]); l.new(wob.outputs[0], rr.inputs[1])
    l.new(rr.outputs[0], ramp.inputs[0])
    glow = n.new("ShaderNodeMapRange")  # emissão forte no núcleo, fraca no manto
    glow.inputs["From Min"].default_value = 0.0; glow.inputs["From Max"].default_value = 0.95
    glow.inputs["To Min"].default_value = 3.0; glow.inputs["To Max"].default_value = 0.9
    glow.interpolation_type = "SMOOTHERSTEP"
    l.new(length.outputs["Value"], glow.inputs["Value"])
    # interior como emissão (sem artefatos de normais nas faces de corte) com sombreamento falso pela normal real
    tn = n.new("ShaderNodeNewGeometry")
    dot = n.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = tuple(Vector((2.0, -3.2, 1.8)).normalized())
    l.new(tn.outputs["True Normal"], dot.inputs[0])
    shade = n.new("ShaderNodeMapRange")
    shade.inputs["From Min"].default_value = -0.2; shade.inputs["From Max"].default_value = 1.0
    shade.inputs["To Min"].default_value = 0.35; shade.inputs["To Max"].default_value = 1.0
    l.new(dot.outputs["Value"], shade.inputs["Value"])
    strength = n.new("ShaderNodeMath"); strength.operation = "MULTIPLY"
    l.new(shade.outputs["Result"], strength.inputs[0]); l.new(glow.outputs["Result"], strength.inputs[1])
    inner = n.new("ShaderNodeEmission")
    l.new(ramp.outputs["Color"], inner.inputs["Color"])
    l.new(strength.outputs[0], inner.inputs["Strength"])
    is_surf = n.new("ShaderNodeMath"); is_surf.operation = "GREATER_THAN"
    is_surf.inputs[1].default_value = 0.992
    l.new(length.outputs["Value"], is_surf.inputs[0])
    mixs = n.new("ShaderNodeMixShader")
    l.new(is_surf.outputs[0], mixs.inputs["Fac"])
    l.new(inner.outputs[0], mixs.inputs[1]); l.new(surf.outputs[0], mixs.inputs[2])
    l.new(mixs.outputs[0], o.inputs["Surface"])
    return m


def sphere(name, r, seg=192, rings=96):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=r)
    ob = bpy.context.active_object
    ob.name = name
    bpy.ops.object.shade_smooth()
    return ob


def cube(name, center, size):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    c = bpy.context.active_object
    c.name = name
    c.scale = size
    c.hide_render = True
    c.display_type = "WIRE"
    return c


def boolean(ob, cutter, op):
    md = ob.modifiers.new("cut", "BOOLEAN")
    md.operation = op
    md.object = cutter
    md.solver = "EXACT"
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=md.name)


mat = earth_material()
# quadrante retirado: x>0, y<0 (de frente para a câmera)
Q = cube("Q", (1.5, -1.5, 0), (3, 3, 3))
earth = sphere("Earth", R)
earth.data.materials.append(mat)
wedge = sphere("Wedge", R)
wedge.data.materials.append(mat)
boolean(earth, Q, "DIFFERENCE")
boolean(wedge, Q, "INTERSECT")
# a cunha usa coordenadas de objeto: origem no centro da Terra para o shader continuar certo
for ob in (earth, wedge):
    ob.data.update()

# túnel: furo no eixo polo a polo; as paredes recebem o material brilhante do cortador
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.03, depth=2.6, location=(0, 0, 0))
tcyl = bpy.context.active_object
tcyl.name = "TunnelCutter"
tm = bpy.data.materials.new("Tunnel"); tm.use_nodes = True
tb = tm.node_tree.nodes["Principled BSDF"]
tb.inputs["Base Color"].default_value = (0.01, 0.03, 0.05, 1)
tb.inputs["Emission Color"].default_value = (0.15, 0.55, 0.8, 1)
tb.inputs["Emission Strength"].default_value = 0.35
tcyl.data.materials.append(tm)
tcyl.hide_render = True
for ob in (earth, wedge):
    md = ob.modifiers.new("tun", "BOOLEAN")
    md.operation = "DIFFERENCE"; md.object = tcyl; md.solver = "EXACT"
    md.material_mode = "TRANSFER"
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=md.name)

core = sphere("Core", 0.19, 96, 48)
cm = bpy.data.materials.new("Core"); cm.use_nodes = True
cn, cl = cm.node_tree.nodes, cm.node_tree.links
cb = cn["Principled BSDF"]
cnoise = cn.new("ShaderNodeTexNoise"); cnoise.inputs["Scale"].default_value = 18; cnoise.inputs["Detail"].default_value = 8
cramp = cn.new("ShaderNodeValToRGB")
cramp.color_ramp.elements[0].color = (1.0, 0.55, 0.08, 1); cramp.color_ramp.elements[1].color = (1.0, 0.95, 0.65, 1)
cramp.color_ramp.elements[0].position = 0.35; cramp.color_ramp.elements[1].position = 0.7
cl.new(cnoise.outputs["Fac"], cramp.inputs[0])
cl.new(cramp.outputs["Color"], cb.inputs["Base Color"]); cl.new(cramp.outputs["Color"], cb.inputs["Emission Color"])
cb.inputs["Emission Strength"].default_value = 3.2
core.data.materials.append(cm)
md = core.modifiers.new("tun", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = tcyl; md.solver = "EXACT"
md.material_mode = "TRANSFER"
bpy.context.view_layer.objects.active = core
bpy.ops.object.modifier_apply(modifier=md.name)

for ob in (earth, wedge):
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(30))
    ob.select_set(False)

# atmosfera: casca fina com fresnel
atm = sphere("Atmos", 1.018, 128, 64)
am = bpy.data.materials.new("Atm"); am.use_nodes = True
an, al = am.node_tree.nodes, am.node_tree.links
an.clear()
ao = an.new("ShaderNodeOutputMaterial")
lw = an.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.12
pw = an.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 4.0
al.new(lw.outputs["Facing"], pw.inputs[0])
em = an.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.25, 0.6, 1.0, 1)
em.inputs["Strength"].default_value = 2.2
tr = an.new("ShaderNodeBsdfTransparent")
ms = an.new("ShaderNodeMixShader")
al.new(pw.outputs[0], ms.inputs["Fac"]); al.new(tr.outputs[0], ms.inputs[1]); al.new(em.outputs[0], ms.inputs[2])
al.new(ms.outputs[0], ao.inputs["Surface"])
atm.data.materials.append(am)
atm.visible_shadow = False
boolean(atm, cube("Q2", (1.5, -1.5, 0), (3, 3, 3)), "DIFFERENCE")
import bmesh  # noqa: E402
bm_ = bmesh.new(); bm_.from_mesh(atm.data)
caps = [f for f in bm_.faces if f.calc_center_median().length < 1.0]
bmesh.ops.delete(bm_, geom=caps, context="FACES")
bm_.to_mesh(atm.data); bm_.free()

# ---------- a bolinha ("você") ----------
ball = sphere("Ball", 0.06, 48, 24)
bm = bpy.data.materials.new("Ball"); bm.use_nodes = True
bb = bm.node_tree.nodes["Principled BSDF"]
bb.inputs["Base Color"].default_value = (0.6, 1.0, 1.0, 1)
bb.inputs["Emission Color"].default_value = (0.05, 0.75, 1.0, 1)
bb.inputs["Emission Strength"].default_value = 5
ball.data.materials.append(bm)
blight = bpy.data.lights.new("BL", "POINT"); blight.energy = 6; blight.color = (0.5, 0.95, 1.0)
blight.shadow_soft_size = 0.05
bl_ob = bpy.data.objects.new("BL", blight); sc.collection.objects.link(bl_ob)
bl_ob.parent = ball

# ---------- luzes ----------
sun = bpy.data.lights.new("Sun", "SUN"); sun.energy = 5.0; sun.angle = math.radians(2)
sun.color = (1.0, 0.96, 0.9)
sun_ob = bpy.data.objects.new("Sun", sun); sc.collection.objects.link(sun_ob)
sun_ob.rotation_euler = (-Vector((2.0, -3.2, 1.8))).to_track_quat("-Z", "Y").to_euler()
fill = bpy.data.lights.new("Fill", "SUN"); fill.energy = 0.35; fill.color = (0.4, 0.6, 1.0)
fill_ob = bpy.data.objects.new("Fill", fill); sc.collection.objects.link(fill_ob)
fill_ob.rotation_euler = (math.radians(100), 0, math.radians(150))

cam_data = bpy.data.cameras.new("Cam"); cam_data.lens = 35
cam = bpy.data.objects.new("Cam", cam_data); sc.collection.objects.link(cam)
sc.camera = cam
target = bpy.data.objects.new("Target", None); sc.collection.objects.link(target)
tc_ = cam.constraints.new("TRACK_TO"); tc_.target = target
tc_.track_axis = "TRACK_NEGATIVE_Z"; tc_.up_axis = "UP_Y"

# ---------- animação (quadro a quadro, em Python, para controle total) ----------
T_DROP0, T_ENTER = 4, 26        # bolinha cai até o polo
T_OPEN0, T_OPEN1 = 22, 52       # cunha se afasta
T_FALL0, T_FALL1 = 34, 132      # queda harmônica de polo a polo
T_POP = 132


def ball_pos(f):
    if f < T_DROP0:
        return Vector((0, 0, 1.22 - 0.004 * f))
    if f < T_FALL0:
        t = (f - T_DROP0) / (T_FALL0 - T_DROP0)
        return Vector((0, 0, 1.206 - 0.206 * t * t))  # cai acelerando até a boca do túnel
    if f <= T_FALL1:
        t = (f - T_FALL0) / (T_FALL1 - T_FALL0)
        return Vector((0, 0, math.cos(math.pi * t)))  # movimento harmônico simples
    t = (f - T_FALL1) / (NF - 1 - T_FALL1)
    return Vector((0, 0, -1.0 - 0.32 * math.sin(t * math.pi / 2)))


def cam_state(f):
    # 1) perto do polo norte, olhando para baixo  2) abre para a vista 3/4 do corte  3) leve deriva
    a = ease((f - 8) / 62)
    b = (f - 70) / 79 if f > 70 else 0
    p0, p1 = Vector((1.0, -1.38, 2.05)), Vector((2.05, -3.45, 1.75))
    t0, t1 = Vector((0, 0, 0.95)), Vector((0.1, -0.1, -0.12))
    pos = p0.lerp(p1, a)
    # deriva lenta (orbita) no fim
    ang = math.radians(9) * b
    pos = Vector((pos.x * math.cos(ang) - pos.y * math.sin(ang), pos.x * math.sin(ang) + pos.y * math.cos(ang), pos.z - 0.25 * b))
    tgt = t0.lerp(t1, a)
    # acompanha um pouco a bolinha na queda
    bz = ball_pos(f).z
    tgt.z = tgt.z * 0.75 + bz * 0.25 * a
    lens = 30 + 12 * a
    return pos, tgt, lens


def wedge_offset(f):
    t = ease((f - T_OPEN0) / (T_OPEN1 - T_OPEN0))
    return Vector((2.6, -2.9, 0.9)) * t, math.radians(-25) * t


for f in range(NF):
    sc.frame_set(f)
    p, t, lens = cam_state(f)
    cam.location, target.location = p, t
    cam_data.lens = lens
    cam.keyframe_insert("location", frame=f); target.keyframe_insert("location", frame=f)
    cam_data.keyframe_insert("lens", frame=f)
    ball.location = ball_pos(f)
    ball.keyframe_insert("location", frame=f)
    off, rot = wedge_offset(f)
    wedge.location = off
    wedge.rotation_euler = (0, 0, rot)
    wedge.keyframe_insert("location", frame=f); wedge.keyframe_insert("rotation_euler", frame=f)
    wedge.hide_render = f > T_OPEN1 + 6
    wedge.keyframe_insert("hide_render", frame=f)

# interpolação linear (os valores já vêm com easing)
for ob in (cam, target, ball, wedge, cam_data):
    ad = ob.animation_data
    if ad and ad.action:
        for layer in getattr(ad.action, "layers", []):
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for k in fc.keyframe_points:
                            k.interpolation = "LINEAR"

# ---------- compositor: bloom ----------
try:
    tree = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
    sc.compositing_node_group = tree
    rl = tree.nodes.new("CompositorNodeRLayers")
    gl = tree.nodes.new("CompositorNodeGlare")
    out_n = tree.nodes.new("NodeGroupOutput")
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    for k, v in (("Type", "Bloom"), ("Quality", "High"), ("Threshold", 0.9), ("Size", 0.6), ("Strength", 0.7)):
        if k in gl.inputs:
            try:
                gl.inputs[k].default_value = v
            except Exception as e:
                print("glare", k, e)
    tree.links.new(rl.outputs["Image"], gl.inputs["Image"])
    tree.links.new(gl.outputs["Image"], out_n.inputs[0])
    sc.render.use_compositing = True
    print("COMP OK", [i.name for i in gl.inputs])
except Exception as e:
    print("COMP FAIL", e)

# ---------- trilha de tela para o Remotion ----------
OUT.mkdir(parents=True, exist_ok=True)
track = []
for f in range(NF):
    sc.frame_set(f)
    co = world_to_camera_view(sc, cam, ball.matrix_world.translation)
    track.append({"f": f, "x": round(co.x, 4), "y": round(1 - co.y, 4), "depth": round(co.z, 3), "z": round(ball.location.z, 4)})
(OUT / "track.json").write_text(json.dumps({"fps": FPS, "frames": track, "fallStart": T_FALL0, "fallEnd": T_FALL1}))

for f in range(F0, F1 + 1, STEP):
    sc.frame_set(f)
    sc.render.filepath = str(OUT / f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print("frame", f, flush=True)
