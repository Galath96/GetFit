"""Finisează personajul GetFit și exportă numai vederi statice pentru alegerea modelului."""

import argparse
import json
import math
import random
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
OUT = Path("/workspace/artifacts/athlete-model")
parser = argparse.ArgumentParser()
parser.add_argument("--final", action="store_true")
parser.add_argument("--front-preview", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
sys.argv = ["render.py", "--", "--output", str(OUT), "--prepare-only"]
base = runpy.run_path(str(HERE.parent / "muscular_squat/render.py"))
scene, body, rig = base["scene"], base["body"], base["rig"]
material, rgb, look = base["material"], base["rgb"], base["look"]
heads, tails, rest = base["heads"], base["tails"], base["rest"]
for pb in rig.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)

# Poziție de prezentare relaxată, cu brațele ușor depărtate de trunchi.
wanted = {n: m.copy() for n, m in rest.items()}
for side, sign in [("l", 1), ("r", -1)]:
    shoulder = heads["upperarm_" + side]
    arm_length = (tails["upperarm_" + side] - shoulder).length
    forearm_length = (tails["lowerarm_" + side] - heads["lowerarm_" + side]).length
    elbow = shoulder + Vector((sign * 0.31, -0.025, -0.95)).normalized() * arm_length
    wrist = elbow + Vector((sign * 0.22, -0.05, -0.97)).normalized() * forearm_length
    wanted["upperarm_" + side] = base["aim"]("upperarm_" + side, shoulder, elbow)
    wanted["lowerarm_" + side] = base["aim"]("lowerarm_" + side, elbow, wrist)
    rotation = (
        (tails["lowerarm_" + side] - heads["lowerarm_" + side])
        .rotation_difference(wrist - elbow)
        .to_matrix()
        .to_4x4()
    )
    transform = Matrix.Translation(wrist) @ rotation @ Matrix.Translation(-heads["hand_" + side])
    for name in rest:
        if name == "hand_" + side or (
            name.endswith("_" + side) and name.split("_")[0] in ["index", "middle", "pinky", "ring", "thumb"]
        ):
            wanted[name] = transform @ rest[name]
for pb in rig.pose.bones:
    kw = (
        {"parent_matrix": wanted[pb.parent.name], "parent_matrix_local": rest[pb.parent.name]}
        if pb.parent
        else {}
    )
    pb.matrix_basis = pb.bone.convert_local_to_pose(wanted[pb.name], rest[pb.name], invert=True, **kw)
bpy.context.view_layer.update()

# Relief abdominal discret, modelat pe suprafața frontală a corpului.
# Valorile sunt în metri și păstrează proporțiile modelului de bază.
body_group = body.vertex_groups["body"].index
for vertex in body.data.vertices:
    if not any(g.group == body_group and g.weight > 0.5 for g in vertex.groups):
        continue
    x, y, z = vertex.co
    if abs(x) < 0.115 and 0.955 < z < 1.115 and y < -0.025:
        front = min(1.0, max(0.0, (-y - 0.025) / 0.04))
        relief = sum(
            0.0035 * math.exp(-(((abs(x) - 0.033) / 0.023) ** 2) - ((z - height) / 0.018) ** 2)
            for height in [0.980, 1.027, 1.074]
        )
        groove = 0.0010 * math.exp(-((x / 0.006) ** 2) - ((z - 1.03) / 0.075) ** 4)
        vertex.co.y += front * (groove - relief)
body.data.update()


def weights(name):
    group = body.vertex_groups[name].index
    return {v.index: next((g.weight for g in v.groups if g.group == group), 0.0) for v in body.data.vertices}


def mix(a, b, amount):
    return tuple(a[i] * (1 - amount) + b[i] * amount for i in range(3))


# Culoare pe vârfuri: contururile rămân difuze după subdivizare, fără pete dure.
tint = body.data.color_attributes.new(name="Nuanțe naturale", type="FLOAT_COLOR", domain="POINT")
base_skin = rgb("B88E78")
regional = [
    (weights("lips"), rgb("AA7268"), 0.65),
    (weights("ears"), rgb("B58376"), 0.25),
    (weights("nipple"), rgb("96705E"), 0.45),
    (weights("nippleTip"), rgb("96705E"), 0.45),
    (weights("fingernails"), rgb("C7AA99"), 0.65),
    (weights("toenails"), rgb("C7AA99"), 0.65),
]
for vertex in body.data.vertices:
    color = base_skin
    for mask, target, strength in regional:
        color = mix(color, target, mask[vertex.index] * strength)
    tint.data[vertex.index].color = (*color, 1)
skin = bpy.data.materials["Piele - sportiv"]
nodes, links = skin.node_tree.nodes, skin.node_tree.links
nodes.clear()
output = nodes.new("ShaderNodeOutputMaterial")
bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.inputs["Roughness"].default_value = 0.5
bsdf.inputs["IOR"].default_value = 1.4
bsdf.inputs["Specular IOR Level"].default_value = 0.28
bsdf.inputs["Subsurface Weight"].default_value = 0.09
bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.4, 0.23)
bsdf.inputs["Subsurface Scale"].default_value = 0.015
attribute = nodes.new("ShaderNodeVertexColor")
attribute.layer_name = tint.name
coords = nodes.new("ShaderNodeTexCoord")
variation = nodes.new("ShaderNodeTexNoise")
variation.inputs["Scale"].default_value = 6.0
variation.inputs["Detail"].default_value = 3.0
links.new(coords.outputs["Object"], variation.inputs["Vector"])
ramp = nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.88, 0.84, 0.82, 1)
ramp.color_ramp.elements[1].color = (1.06, 1.035, 1.01, 1)
links.new(variation.outputs["Fac"], ramp.inputs["Fac"])
combine = nodes.new("ShaderNodeMixRGB")
combine.blend_type = "MULTIPLY"
combine.inputs[0].default_value = 1
links.new(attribute.outputs["Color"], combine.inputs[1])
links.new(ramp.outputs["Color"], combine.inputs[2])
links.new(combine.outputs["Color"], bsdf.inputs["Base Color"])
pores = nodes.new("ShaderNodeTexNoise")
pores.inputs["Scale"].default_value = 1100
pores.inputs["Detail"].default_value = 2
links.new(coords.outputs["Object"], pores.inputs["Vector"])
bump = nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.18
bump.inputs["Distance"].default_value = 0.000055
links.new(pores.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
rough = nodes.new("ShaderNodeMapRange")
rough.inputs["To Min"].default_value = 0.44
rough.inputs["To Max"].default_value = 0.58
links.new(pores.outputs["Fac"], rough.inputs["Value"])
links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Material textil fin, cu neregularități mici, fără texturi externe.
cloth = bpy.data.materials["Pantaloni sport"]
cn, cl = cloth.node_tree.nodes, cloth.node_tree.links
cbsdf = cn.get("Principled BSDF")
cbsdf.inputs["Roughness"].default_value = 0.82
weave = cn.new("ShaderNodeTexNoise")
weave.inputs["Scale"].default_value = 900.0
weave.inputs["Detail"].default_value = 1.0
cloth_coords = cn.new("ShaderNodeTexCoord")
cl.new(cloth_coords.outputs["Object"], weave.inputs["Vector"])
cloth_bump = cn.new("ShaderNodeBump")
cloth_bump.inputs["Strength"].default_value = 0.22
cloth_bump.inputs["Distance"].default_value = 0.00008
cl.new(weave.outputs["Fac"], cloth_bump.inputs["Height"])
cl.new(cloth_bump.outputs["Normal"], cbsdf.inputs["Normal"])

# Iris cu variații de culoare și suprafață umedă discretă.
iris = bpy.data.materials["Iris"]
ino, ili = iris.node_tree.nodes, iris.node_tree.links
ibsdf = ino.get("Principled BSDF")
ibsdf.inputs["Roughness"].default_value = 0.22
ibsdf.inputs["Coat Weight"].default_value = 0.3
itex = ino.new("ShaderNodeTexNoise")
itex.inputs["Scale"].default_value = 32
itex.inputs["Detail"].default_value = 4
iramp = ino.new("ShaderNodeValToRGB")
iramp.color_ramp.elements[0].color = (*rgb("304239"), 1)
iramp.color_ramp.elements[1].color = (*rgb("9C9971"), 1)
ili.new(itex.outputs["Fac"], iramp.inputs["Fac"])
ili.new(iramp.outputs["Color"], ibsdf.inputs["Base Color"])
for obj in bpy.data.objects:
    if obj.name.startswith("Iris "):
        center = sum((v.co for v in obj.data.vertices), Vector()) / len(obj.data.vertices)
        for vertex in obj.data.vertices:
            offset = vertex.co - center
            vertex.co = center + Vector((offset.x * 1.14, offset.y, offset.z * 1.14 + 0.0007))
    elif obj.name.startswith("Pupilă "):
        obj.location.z += 0.0007
bpy.data.materials["Ochi - alb"].node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (
    *rgb("D6CDC3"),
    1,
)


def bvh_for(obj):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    tree = BVHTree.FromPolygons(
        [v.co.copy() for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons]
    )
    evaluated.to_mesh_clear()
    return tree


surface = bvh_for(body)
cloth_surface = bvh_for(bpy.data.objects["Pantaloni compresie"])
rng = random.Random(22112026)
scalp_points = [body.data.vertices[i].co for i, w in weights("scalp").items() if w > 0.5]
top = max(v.z for v in scalp_points)
head_center = Vector((0, (min(v.y for v in scalp_points) + max(v.y for v in scalp_points)) / 2, top - 0.085))


def follow_bone(obj, bone="head"):
    world = obj.matrix_world.copy()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone
    bpy.context.view_layer.update()
    obj.matrix_world = world


def curves(name, strands, materials, radius, bone="head"):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 1
    data.bevel_depth = radius
    data.bevel_resolution = 1
    for m in materials:
        data.materials.append(m)
    for index, points in enumerate(strands):
        spline = data.splines.new("POLY")
        spline.points.add(len(points) - 1)
        spline.material_index = index % len(materials)
        for j, point in enumerate(points):
            spline.points[j].co = (*point, 1)
            spline.points[j].radius = 1 - 0.85 * j / (len(points) - 1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    follow_bone(obj, bone)
    return obj


hair_materials = [
    material("Păr castaniu " + str(i), color, 0.78)
    for i, color in enumerate(["241B17", "30231C", "3C2D22", "49362A"])
]
for m in hair_materials:
    bsdf_hair = m.node_tree.nodes.get("Principled BSDF")
    bsdf_hair.inputs["Specular IOR Level"].default_value = 0.13
    if "Anisotropic" in bsdf_hair.inputs:
        bsdf_hair.inputs["Anisotropic"].default_value = 0.45


def hair_limit(phi):
    return 1.16 + 0.46 * abs(math.sin(phi)) ** 1.5 + 0.95 * max(-math.cos(phi), 0)


def scalp(phi, theta):
    direction = Vector((math.sin(theta) * math.sin(phi), -math.sin(theta) * math.cos(phi), math.cos(theta)))
    point, normal, _, _ = surface.ray_cast(head_center + direction * 0.3, -direction, 0.5)
    assert point is not None, (phi, theta)
    length = 0.006 + 0.023 * max(normal.z, 0) ** 1.3
    return point, normal, length


# Strat de bază urmărit pe suprafața reală a capului; fire individuale deasupra.
verts, faces, densities = [], [], []
rings, sectors = 48, 128
for ring in range(rings + 1):
    ratio = 0.0001 + 0.9999 * ring / rings
    for section in range(sectors):
        phi = section * 2 * math.pi / sectors
        point, normal, length = scalp(phi, ratio * hair_limit(phi))
        verts.append(point + normal * (0.0004 + length * 0.34 * min(1, (1 - ratio) / 0.07)))
        densities.append(min(1, (1 - ratio) / 0.05))
for ring in range(rings):
    for section in range(sectors):
        a = ring * sectors + section
        b = ring * sectors + (section + 1) % sectors
        faces.append((a, a + sectors, b + sectors, b))
mesh = bpy.data.meshes.new("Scalp adaptat")
mesh.from_pydata(verts, [], faces)
mesh.update()
cap = bpy.data.objects.new("Bază tunsoare scurtă", mesh)
bpy.context.collection.objects.link(cap)
capmat = material("Păr - bază cu margine difuză", "30231C", 0.8)
attr = mesh.color_attributes.new(name="Densitate", type="FLOAT_COLOR", domain="POINT")
for i, density in enumerate(densities):
    attr.data[i].color = (*mix(base_skin, rgb("30231C"), density), 1)
vcolor = capmat.node_tree.nodes.new("ShaderNodeVertexColor")
vcolor.layer_name = attr.name
capmat.node_tree.links.new(
    vcolor.outputs["Color"], capmat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"]
)
mesh.materials.append(capmat)
for p in mesh.polygons:
    p.use_smooth = True
follow_bone(cap)
strands = []
for _ in range(14500):
    phi = rng.uniform(0, 2 * math.pi)
    limit = hair_limit(phi)
    theta = math.acos(rng.uniform(math.cos(limit), 1))
    point, normal, length = scalp(phi, theta)
    length *= rng.uniform(0.76, 1.18)
    comb = Vector((0.4, 0.85, 0.10))
    tangent = comb - normal * comb.dot(normal)
    if tangent.length < 0.01:
        tangent = normal.cross(Vector((1, 0, 0)))
    tangent.normalize()
    tangent = (
        tangent + Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1)))
    ).normalized()
    strand = []
    for j in range(6):
        t = j / 5
        strand.append(
            point
            + normal * (0.0007 + length * 0.65 * math.sin(t * math.pi * 0.8))
            + tangent * length * t * 0.95
        )
    strands.append(strand)
curves("Fire păr - tunsoare scurtă pieptănată", strands, hair_materials, 0.000065)
print("Păr: 14500 de fire, baza adaptată scalpului.", flush=True)

# Sprâncene urmărite pe piele, fiecare cu fire individuale.
brow_mat = material("Sprâncene castanii", "3B2B23", 0.8)
for side, sign in [("l", 1), ("r", -1)]:
    eye = base["group_center"]("joint-" + side + "-eye")
    brow_verts, brow_faces, brow_colors = [], [], []
    for k in range(41):
        t = k / 40
        for j in range(7):
            across = (j - 3) / 3
            x = sign * (0.012 + 0.040 * t)
            z = (
                eye.z
                + 0.018
                + 0.003 * math.sin(math.pi * t)
                - 0.004 * t
                + across * 0.0017 * math.sin(math.pi * t) ** 0.3
            )
            point, normal, _, _ = surface.ray_cast(Vector((x, -0.4, z)), Vector((0, 1, 0)), 0.5)
            assert point is not None
            brow_verts.append(point + normal * 0.00025)
            density = 0.82 * (1 - abs(across)) ** 0.7 * math.sin(math.pi * t) ** 0.35
            brow_colors.append((*mix(base_skin, rgb("493425"), density), 1))
    for k in range(40):
        for j in range(6):
            a = k * 7 + j
            face = (a, a + 7, a + 8, a + 1)
            brow_faces.append(face if sign > 0 else tuple(reversed(face)))
    brow_mesh = bpy.data.meshes.new("Contur difuz sprânceană " + side)
    brow_mesh.from_pydata(brow_verts, [], brow_faces)
    brow_mesh.update()
    brow_attr = brow_mesh.color_attributes.new(name="Nuanță sprânceană", type="FLOAT_COLOR", domain="POINT")
    for i, color in enumerate(brow_colors):
        brow_attr.data[i].color = color
    brow_base = material("Bază sprânceană " + side, "493425", 0.8)
    brow_color = brow_base.node_tree.nodes.new("ShaderNodeVertexColor")
    brow_color.layer_name = brow_attr.name
    brow_base.node_tree.links.new(
        brow_color.outputs["Color"], brow_base.node_tree.nodes.get("Principled BSDF").inputs["Base Color"]
    )
    brow_mesh.materials.append(brow_base)
    brow_obj = bpy.data.objects.new("Contur sprânceană " + side, brow_mesh)
    bpy.context.collection.objects.link(brow_obj)
    follow_bone(brow_obj)
    for p in brow_mesh.polygons:
        p.use_smooth = True
    brow = []
    for _ in range(650):
        t = rng.random()
        x = sign * (0.012 + 0.040 * t)
        z = eye.z + 0.018 + 0.003 * math.sin(math.pi * t) - 0.004 * t + rng.uniform(-0.0014, 0.0014)
        root, normal, _, _ = surface.ray_cast(Vector((x, -0.4, z)), Vector((0, 1, 0)), 0.5)
        if root is None:
            continue
        root += normal * 0.00035
        length = rng.uniform(0.0015, 0.003)
        brow.append(
            [
                root,
                root + Vector((sign * length * 0.45, -0.0003, length * 0.6)),
                root + Vector((sign * length, -0.0001, length * 0.5)),
            ]
        )
    curves("Sprânceană " + side, brow, [brow_mat], 0.000055)
    # Helpers CC0 marchează marginea pleoapei superioare.
    group = weights("helper-" + side + "-eyelashes-2")
    points = sorted([body.data.vertices[i].co.copy() for i, w in group.items() if w > 0.5], key=lambda p: p.x)
    lashes = []
    for j in range(28):
        t = j / 27
        f = t * (len(points) - 1)
        i = min(int(f), len(points) - 2)
        root = points[i].lerp(points[i + 1], f - i)
        root.y -= 0.0005
        length = 0.0012 + 0.0009 * math.sin(math.pi * t)
        lashes.append(
            [
                root,
                root + Vector((sign * 0.0002, -length * 0.6, 0.0001)),
                root + Vector((sign * 0.0004, -length, 0.0007)),
            ]
        )
    curves("Gene superioare " + side, lashes, [brow_mat], 0.000055)

print("Sprâncene, gene și materiale pregătite.", flush=True)

# Logo-ul cu două linii și cusături pe pantalonii sport.
accent = bpy.data.materials["Betelie bleu"]
stitch = material("Cusături discrete", "596374", 0.9)
for side, sign in [("l", 1), ("r", -1)]:
    paths = []
    for x in [sign * 0.19, sign * 0.195]:
        line = []
        for j in range(25):
            z = base["hem"] + 0.012 + j / 24 * (base["waist"] - base["hem"] - 0.05)
            p, n, _, _ = cloth_surface.ray_cast(Vector((x, -0.4, z)), Vector((0, 1, 0)), 0.6)
            if p is not None:
                line.append(p + n * 0.0009)
        if len(line) > 2:
            paths.append(line)
    if paths:
        curves("Cusături " + side, paths, [stitch], 0.00036, "thigh_" + side)
logo_verts, logo_faces = [], []
for row in range(2):
    for x, z in [(0, 0), (0.023, 0), (0.028, 0.006), (0.005, 0.006)]:
        p, n, _, _ = cloth_surface.ray_cast(
            Vector((0.086 + x, -0.4, base["hem"] + 0.055 + row * 0.011 + z)), Vector((0, 1, 0)), 0.6
        )
        assert p is not None
        logo_verts.append(p + n * 0.0013)
    logo_faces.append(tuple(range(row * 4, row * 4 + 4)))
lmesh = bpy.data.meshes.new("Două linii GetFit")
lmesh.from_pydata(logo_verts, [], logo_faces)
lmesh.materials.append(accent)
logo = bpy.data.objects.new("Emblemă GetFit pe pantaloni", lmesh)
bpy.context.collection.objects.link(logo)
follow_bone(logo, "thigh_l")

scene.eevee.taa_render_samples = 32 if args.final else 24
scene.eevee.shadow_ray_count = 4
scene.eevee.shadow_step_count = 8
scene.camera.data.lens = 65
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.color_depth = "8"
scene.render.film_transparent = False
# Lumină laterală mai direcționată pentru detaliile feței și musculaturii.
for light in bpy.data.lights:
    light.use_shadow = False
key = bpy.data.objects["Lumină principală"]
key.data.use_shadow = True
key.data.size = 2.2
key.data.energy = 900
bpy.data.objects["Umplere"].data.energy = 170
bpy.data.objects["Contur"].data.energy = 450
scene.world.color = (0.65, 0.65, 0.65)
scene.world.use_nodes = True
world_background = scene.world.node_tree.nodes.get("Background")
world_background.inputs["Color"].default_value = (0.65, 0.68, 0.72, 1)
world_background.inputs["Strength"].default_value = 0.65

views = [
    ("portret", (2.4, -6.5, 1.66), (0, -0.035, top - 0.105), 0.37, (1200, 1500)),
    ("fata", (0, -6, 1.25), (0, -0.015, 0.79), 1.85, (1200, 1600)),
    ("lateral", (6, 0, 1.25), (0, -0.015, 0.79), 1.85, (1200, 1600)),
    ("spate", (0, 6, 1.25), (0, -0.015, 0.79), 1.85, (1200, 1600)),
]
if not args.final:
    views = [views[1] if args.front_preview else views[0]]
for name, location, target, scale, resolution in views:
    angle = math.atan2(location[0], -location[1])
    rotation = Matrix.Rotation(angle, 4, "Z")
    for light_name, original in [
        ("Lumină principală", (-3, -4, 5)),
        ("Umplere", (4, -1, 3)),
        ("Contur", (0, 4, 4)),
    ]:
        lamp = bpy.data.objects[light_name]
        lamp.location = rotation @ Vector(original)
        look(lamp, (0, 0, 1.2 if name == "portret" else 0.8))
    scene.camera.location = location
    look(scene.camera, target)
    scene.camera.data.ortho_scale = scale
    scene.render.resolution_x, scene.render.resolution_y = resolution
    if not args.final:
        scene.render.resolution_percentage = 65
    else:
        scene.render.resolution_percentage = 100
    scene.render.filepath = str(OUT / (name + ".png"))
    bpy.ops.render.render(write_still=True)
scene.camera.location = views[0][1]
look(scene.camera, views[0][2])
scene.camera.data.ortho_scale = views[0][3]
scene.render.resolution_x, scene.render.resolution_y = views[0][4]
scene.render.filepath = str(OUT / (views[0][0] + ".png"))
angle = math.atan2(views[0][1][0], -views[0][1][1])
rotation = Matrix.Rotation(angle, 4, "Z")
for light_name, original in [
    ("Lumină principală", (-3, -4, 5)),
    ("Umplere", (4, -1, 3)),
    ("Contur", (0, 4, 4)),
]:
    lamp = bpy.data.objects[light_name]
    lamp.location = rotation @ Vector(original)
    look(lamp, (0, 0, 1.2 if views[0][0] == "portret" else 0.8))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "GetFit-personaj-finisat.blend"))
report = {
    "model": "MPFB / MakeHuman CC0, finisare procedurală GetFit",
    "hair_strands": len(strands),
    "eyebrows": 2,
    "eyelashes": 56,
    "skin": "Nuanțe regionale, pori, variații de rugozitate și subsurface scattering; fără texturi foto externe",
    "rig_bones": len(rig.data.bones),
    "views": [v[0] for v in views],
    "animated": False,
}
(OUT / "model-info.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
print(json.dumps(report, ensure_ascii=False), flush=True)
