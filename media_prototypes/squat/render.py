"""Prototip original GetFit: model 3D articulat, fără filmări sau texturi externe.
Rulare: blender --background --threads 5 --python render.py -- --preview
"""

import argparse
import json
import math
import shutil
import sys
from pathlib import Path

import bpy
from mathutils import Vector

OUT = Path("/workspace/artifacts/exercise-squat")
parser = argparse.ArgumentParser()
parser.add_argument("--preview", action="store_true")
parser.add_argument("--frames", type=int, default=96)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 8
scene.cycles.device = "CPU"
scene.cycles.samples = 48
scene.cycles.use_denoising = False
scene.render.resolution_x = 768
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.fps = 24
scene.render.threads_mode = "FIXED"
scene.render.threads = 5
scene.world.color = (0.8, 0.8, 0.8)
scene.view_settings.view_transform = "AgX"


def rgb(hex):
    v = [int(hex[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v)


def material(name, color, rough=0.55):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb(color), 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb(color), 1)
    bsdf.inputs["Roughness"].default_value = rough
    return m


skin = material("Piele neutră", "C59C83", 0.7)
shirt = material("Tricou bleu GetFit", "A8DCE7", 0.58)
shorts = material("Pantaloni închiși", "272B3B", 0.65)
sole = material("Talpă albă", "EDF2F4")
shoe = material("Pantofi", "101422")
hair = material("Mannequin cap", "272B3B", 0.7)
ground = material("Fundal", "F2F7F8", 0.9)
mat = material("Saltea", "D8E9ED", 0.85)


def smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


def sphere(name, radii, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20)
    obj = bpy.context.object
    obj.name = name
    obj.scale = radii
    obj.data.materials.append(mat)
    smooth(obj)
    return obj


def segment(name, a, b, radius, mat):
    obj = sphere(name, (radius, radius, 1), mat)
    place_segment(obj, a, b, radius)
    return obj


def place_segment(obj, a, b, radius):
    a, b = Vector(a), Vector(b)
    delta = b - a
    obj.location = (a + b) / 2
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = delta.to_track_quat("Z", "Y")
    obj.scale = (radius, radius, delta.length / 2 + radius * 0.35)


def mesh_rings(name, rings, mat):
    vertices = []
    faces = []
    n = 40
    for z, xr, yr in rings:
        for k in range(n):
            angle = 2 * math.pi * k / n
            vertices.append((xr * math.cos(angle), yr * math.sin(angle), z))
    for j in range(len(rings) - 1):
        for k in range(n):
            faces.append((j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k))
    faces.extend([tuple(reversed(range(n))), tuple((len(rings) - 1) * n + k for k in range(n))])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    smooth(obj)
    sub = obj.modifiers.new("Suprafață netedă", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    return obj


body = mesh_rings(
    "Tricou",
    [
        (0, 0.17, 0.115),
        (0.025, 0.18, 0.118),
        (0.12, 0.16, 0.108),
        (0.25, 0.19, 0.12),
        (0.35, 0.22, 0.12),
        (0.405, 0.225, 0.105),
        (0.435, 0.18, 0.085),
    ],
    shirt,
)
pelvis = sphere("Pantaloni - bazin", (0.195, 0.135, 0.115), shorts)
neck = segment("Gât", (0, 0, 1), (0, 0, 1.1), 0.052, skin)
head = sphere("Cap neutru", (0.098, 0.09, 0.127), skin)
# Fața este intenționat neutră; fără identitate sau detalii generate între cadre.
objects = {}
for side in (-1, 1):
    prefix = "Stânga" if side < 0 else "Dreapta"
    objects[side] = {}
    for name, radius, material_ in [
        ("coapsă", 0.076, skin),
        ("gambă", 0.056, skin),
        ("pantalon", 0.085, shorts),
        ("braț", 0.049, skin),
        ("antebraț", 0.041, skin),
        ("mânecă", 0.061, shirt),
    ]:
        objects[side][name] = segment(prefix + " " + name, (0, 0, 0), (0, 0, 1), radius, material_)
    objects[side]["genunchi"] = sphere(prefix + " genunchi", (0.064, 0.066, 0.066), skin)
    objects[side]["cot"] = sphere(prefix + " cot", (0.044, 0.044, 0.044), skin)
    objects[side]["mână"] = sphere(prefix + " mână", (0.042, 0.073, 0.028), skin)
    bpy.ops.mesh.primitive_cube_add(size=1)
    bottom = bpy.context.object
    bottom.name = prefix + " talpă"
    bottom.scale = (0.145, 0.30, 0.04)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    edge = bottom.modifiers.new("Margine talpă", "BEVEL")
    edge.width = 0.015
    edge.segments = 4
    bottom.data.materials.append(sole)
    objects[side]["talpă"] = bottom
    objects[side]["pantof"] = sphere(prefix + " pantof", (0.07, 0.145, 0.047), shoe)
    objects[side]["talpă"].location = (side * 0.17, -0.065, 0.024)
    objects[side]["pantof"].location = (side * 0.17, -0.065, 0.065)

# Sol și saltea, contact fix al ambelor picioare.
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.005))
bpy.context.object.data.materials.append(ground)
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.66, depth=0.008, location=(0, -0.03, 0))
bpy.context.object.name = "Saltea de exerciții"
bpy.context.object.scale = (1, 1.1, 1)
bpy.context.object.data.materials.append(mat)
bevel = bpy.context.object.modifiers.new("Margine saltea", "BEVEL")
bevel.width = 0.012
bevel.segments = 3


def look(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


bpy.ops.object.camera_add(location=(5.3, -5.8, 2.8))
camera = bpy.context.object
look(camera, (0, 0, 0.89))
camera.data.type = "ORTHO"
camera.data.ortho_scale = 2.25
scene.camera = camera
for name, loc, power, size in [
    ("Lumină principală", (-3, -4, 5), 650, 4),
    ("Umplere", (4, -1, 3), 400, 3),
    ("Contur", (0, 4, 4), 600, 3),
]:
    bpy.ops.object.light_add(type="AREA", location=loc)
    lamp = bpy.context.object
    lamp.name = name
    lamp.data.energy = power
    lamp.data.shape = "DISK"
    lamp.data.size = size
    look(lamp, (0, 0, 0.8))


def depth(t):
    def ease(x):
        return x * x * x * (x * (x * 6 - 15) + 10)

    if t < 0.1:
        return 0.0
    if t < 0.45:
        return ease((t - 0.1) / 0.35)
    if t < 0.55:
        return 1.0
    if t < 0.9:
        return 1 - ease((t - 0.55) / 0.35)
    return 0.0


def segment_distance(p1, q1, p2, q2):
    p1, q1, p2, q2 = map(Vector, (p1, q1, p2, q2))
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e = d1.dot(d1), d2.dot(d2)
    f = d2.dot(r)

    def clamp(value):
        return max(0.0, min(1.0, value))

    if a < 1e-10 and e < 1e-10:
        return r.length
    if a < 1e-10:
        s, t = 0.0, clamp(f / e)
    else:
        c = d1.dot(r)
        if e < 1e-10:
            s, t = clamp(-c / a), 0.0
        else:
            b = d1.dot(d2)
            denom = a * e - b * b
            s = clamp((b * f - c * e) / denom) if abs(denom) > 1e-10 else 0.0
            t = (b * s + f) / e
            if t < 0:
                t = 0.0
                s = clamp(-c / a)
            elif t > 1:
                t = 1.0
                s = clamp((b - c) / a)
    return (p1 + d1 * s - p2 - d2 * t).length


def pose(t):
    d = depth(t)
    shin = math.radians(2 + 20 * d)
    thigh = math.radians(2 + 73 * d)
    lean = math.radians(2 + 28 * d)
    knee = Vector((0, -0.42 * math.sin(shin), 0.105 + 0.42 * math.cos(shin)))
    hip = knee + Vector((0, 0.44 * math.sin(thigh), 0.44 * math.cos(thigh)))
    up = Vector((0, -math.sin(lean), math.cos(lean)))
    shoulder = hip + up * 0.435
    body.location = hip
    body.rotation_euler = (lean, 0, 0)
    pelvis.location = hip + Vector((0, 0, 0.015))
    pelvis.rotation_euler = (lean * 0.5, 0, 0)
    place_segment(neck, shoulder + up * 0.01, shoulder + up * 0.12, 0.052)
    head.location = shoulder + up * 0.205
    head.rotation_euler = (lean, 0, 0)
    parts = []
    collision_parts = [("torso", hip, shoulder, 0.235), ("head", head.location, head.location, 0.127)]
    for side, items in objects.items():
        ankle = Vector((side * 0.17, 0, 0.105))
        k = knee + Vector((side * 0.17, 0, 0))
        h = hip + Vector((side * 0.17, 0, 0))
        s = shoulder + Vector((side * 0.23, 0, -0.025))
        elbow = s + Vector((0, -0.255, -0.025))
        wrist = elbow + Vector((0, -0.235, 0.005))
        place_segment(items["coapsă"], h, k, 0.076)
        place_segment(items["gambă"], k, ankle, 0.056)
        place_segment(items["pantalon"], h, h + (k - h) * 0.42, 0.085)
        place_segment(items["braț"], s, elbow, 0.049)
        place_segment(items["antebraț"], elbow, wrist, 0.041)
        place_segment(items["mânecă"], s, s + (elbow - s) * 0.38, 0.061)
        items["genunchi"].location = k
        items["cot"].location = elbow
        items["mână"].location = wrist + Vector((0, -0.04, 0))
        # Verificări geometrice, nu o validare clinică a tehnicii.
        assert abs((h - k).length - 0.44) < 1e-5 and abs((k - ankle).length - 0.42) < 1e-5
        assert wrist.y < k.y - 0.20
        assert abs(items["talpă"].location.z - 0.024) < 1e-6
        collision_parts.extend(
            [
                (f"arm{side}", s, elbow, 0.061),
                (f"forearm{side}", elbow, wrist, 0.041),
                (f"hand{side}", wrist + Vector((0, -0.04, 0)), wrist + Vector((0, -0.04, 0)), 0.073),
                (f"thigh{side}", h, k, 0.085),
                (f"shin{side}", k, ankle, 0.064),
            ]
        )
        parts.append({"ankle": list(ankle), "knee": list(k), "hip": list(h), "wrist": list(wrist)})
    assert (Vector(parts[0]["knee"]) - Vector(parts[1]["knee"])).length > 0.12
    adjacent = {frozenset(("torso", "head"))}
    for side in (-1, 1):
        adjacent.update(
            [
                frozenset(("torso", f"arm{side}")),
                frozenset(("torso", f"thigh{side}")),
                frozenset((f"arm{side}", f"forearm{side}")),
                frozenset((f"forearm{side}", f"hand{side}")),
                frozenset((f"thigh{side}", f"shin{side}")),
            ]
        )
    clearance = min(
        segment_distance(a[1], a[2], b[1], b[2]) - a[3] - b[3]
        for i, a in enumerate(collision_parts)
        for b in collision_parts[i + 1 :]
        if frozenset((a[0], b[0])) not in adjacent
    )
    assert clearance > 0.005, f"Intersecție în anvelopa conservatoare: {clearance}"
    return {
        "clearance_m": round(clearance, 5),
        "phase": round(d, 6),
        "knees_separation": round((Vector(parts[0]["knee"]) - Vector(parts[1]["knee"])).length, 6),
        "shin_degrees": math.degrees(shin),
        "thigh_degrees": math.degrees(thigh),
        "torso_degrees": math.degrees(lean),
    }


metrics = [pose(i / args.frames) for i in range(args.frames)]
(OUT / "geometry-checks.json").write_text(
    json.dumps(
        {
            "frames": args.frames,
            "fps": 24,
            "checks": "fixed soles; constant segment lengths; separate knees; wrists clear of knees",
            "poses": metrics,
        },
        indent=2,
    )
)
pose(0)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "squat-source.blend"))
if args.preview:
    for name, t in [("standing", 0), ("bottom", 0.5)]:
        pose(t)
        scene.render.filepath = str(OUT / f"{name}.png")
        bpy.ops.render.render(write_still=True)
else:
    frames = OUT / "frames"
    frames.mkdir(exist_ok=True)
    cached = {}
    for i in range(args.frames):
        key = round(depth(i / args.frames), 8)
        destination = frames / f"{i:04}.png"
        if key in cached:
            shutil.copyfile(cached[key], destination)
        else:
            pose(i / args.frames)
            scene.render.filepath = str(destination)
            bpy.ops.render.render(write_still=True)
            cached[key] = destination
    (OUT / "render-stats.json").write_text(
        json.dumps(
            {"frames": args.frames, "unique_renders": len(cached), "fps": 24, "resolution": [768, 960]}
        )
    )
