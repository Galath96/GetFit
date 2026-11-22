"""Avatar uman MPFB/MakeHuman CC0, retargetat pe mișcarea GetFit aprobată."""

import argparse
import json
import math
import shutil
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, default=Path("/workspace/artifacts/exercise-squat-muscular"))
parser.add_argument("--prepare-only", action="store_true")
parser.add_argument("--preview", action="store_true")
parser.add_argument("--validate-only", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
OUT = args.output
bpy.ops.wm.open_mainfile(filepath=str(OUT / "human-base.blend"))
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 16
scene.eevee.shadow_ray_count = 4
scene.eevee.shadow_step_count = 8
scene.render.resolution_x = 768
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.render.image_settings.file_format = "PNG"
scene.render.threads_mode = "FIXED"
scene.render.threads = 5
scene.world.color = (0.8, 0.8, 0.8)
scene.view_settings.view_transform = "AgX"
body = bpy.data.objects["Human"]
rig = body.parent
for pb in rig.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)
bpy.context.view_layer.update()
rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
heads = {b.name: b.head_local.copy() for b in rig.data.bones}
tails = {b.name: b.tail_local.copy() for b in rig.data.bones}
pivot = (heads["thigh_l"] + heads["thigh_r"]) / 2


def rgb(value):
    result = [int(value[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in result)


def material(name, color, rough=0.6):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb(color), 1)
    mat.use_nodes = True
    node = mat.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = (*rgb(color), 1)
    node.inputs["Roughness"].default_value = rough
    return mat


skin = material("Piele - sportiv", "B98367", 0.6)
# Detaliu fin procedural; nu sunt folosite texturi cu drepturi necunoscute.
noise = skin.node_tree.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 170
noise.inputs["Detail"].default_value = 2
bump = skin.node_tree.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.07
bump.inputs["Distance"].default_value = 0.0005
skin.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
skin.node_tree.links.new(bump.outputs["Normal"], skin.node_tree.nodes["Principled BSDF"].inputs["Normal"])
shorts = material("Pantaloni sport", "272B3B", 0.8)
accent = material("Betelie bleu", "A8DCE7", 0.65)
white = material("Ochi - alb", "DAD3C9", 0.3)
iris = material("Iris", "526F79", 0.45)
pupil = material("Pupilă", "101422", 0.3)
floor_mat = material("Fundal", "F2F7F8", 0.9)
mat = material("Saltea", "D8E9ED", 0.85)
body.data.materials.clear()
for m in [skin, shorts]:
    body.data.materials.append(m)
body_group = body.vertex_groups["body"].index
body_ids = {
    v.index for v in body.data.vertices if any(g.group == body_group and g.weight > 0.5 for g in v.groups)
}
hem = pivot.z - 0.20
waist = pivot.z + 0.13
for face in body.data.polygons:
    face.use_smooth = True
    face.material_index = 0
for modifier in body.modifiers:
    if modifier.type == "ARMATURE":
        modifier.use_deform_preserve_volume = True
sub = body.modifiers.new("Piele netedă", "SUBSURF")
sub.levels = 1
sub.render_levels = 2
pants = body.copy()
pants.data = body.data.copy()
bpy.context.collection.objects.link(pants)
pants.name = "Pantaloni compresie"
pants.data.materials.clear()
pants.data.materials.append(shorts)
pants.data.materials.append(accent)
for mod in list(pants.modifiers):
    if mod.type == "MASK":
        pants.modifiers.remove(mod)
# Croială pe plane exacte, cu interpolarea ponderilor scheletului la noile vârfuri.
bm = bmesh.new()
bm.from_mesh(pants.data)
bm.verts.ensure_lookup_table()
bmesh.ops.delete(
    bm, geom=[v for v in bm.verts if v.index not in body_ids or abs(v.co.x) > 0.25], context="VERTS"
)
for height, normal, cut in [
    (hem, (0, 0, -1), True),
    (waist, (0, 0, 1), True),
    (waist - 0.027, (0, 0, 1), False),
]:
    bmesh.ops.bisect_plane(
        bm,
        geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
        dist=0.000001,
        plane_co=(0, 0, height),
        plane_no=normal,
        clear_outer=cut,
    )
for face in bm.faces:
    face.material_index = 1 if face.calc_center_median().z > waist - 0.027 else 0
bm.to_mesh(pants.data)
bm.free()
pants.data.update()
solid = pants.modifiers.new("Grosime material", "SOLIDIFY")
solid.thickness = 0.006
solid.offset = 1.0


def group_center(name):
    index = body.vertex_groups[name].index
    points = [
        v.co.copy() for v in body.data.vertices if any(g.group == index and g.weight > 0.5 for g in v.groups)
    ]
    return sum(points, Vector()) / len(points)


def eye_part(name, center, scale, material_):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.data.materials.append(material_)
    for p in obj.data.polygons:
        p.use_smooth = True
    vg = obj.vertex_groups.new(name="head")
    vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    mod = obj.modifiers.new("Urmărește capul", "ARMATURE")
    mod.object = rig
    return obj


for side in ["l", "r"]:
    center = group_center("joint-" + side + "-eye")
    eye_part("Ochi " + side, center, (0.0114, 0.0114, 0.0114), white)
    eye_part("Iris " + side, center + Vector((0, -0.0106, 0)), (0.0054, 0.0015, 0.0054), iris)
    eye_part("Pupilă " + side, center + Vector((0, -0.0118, 0)), (0.0025, 0.0008, 0.0025), pupil)

bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.004))
bpy.context.object.data.materials.append(floor_mat)
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.66, depth=0.006, location=(0, -0.03, -0.003))
bpy.context.object.data.materials.append(mat)
bpy.context.object.scale = (1, 1.1, 1)
bevel = bpy.context.object.modifiers.new("Margine saltea", "BEVEL")
bevel.width = 0.012
bevel.segments = 3


def look(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


bpy.ops.object.camera_add(location=(5.3, -5.8, 2.8))
camera = bpy.context.object
look(camera, (0, 0, 0.85))
camera.data.type = "ORTHO"
camera.data.ortho_scale = 2.15
scene.camera = camera
for name, loc, power, size in [
    ("Lumină principală", (-3, -4, 5), 850, 3),
    ("Umplere", (4, -1, 3), 260, 4),
    ("Contur", (0, 4, 4), 650, 3),
]:
    bpy.ops.object.light_add(type="AREA", location=loc)
    lamp = bpy.context.object
    lamp.name = name
    lamp.data.energy = power
    lamp.data.use_shadow = name == "Lumină principală"
    lamp.data.shadow_filter_radius = 3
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


def aim(name, head, tail):
    rotation = (tails[name] - heads[name]).rotation_difference(tail - head).to_matrix().to_4x4()
    return Matrix.Translation(head) @ rotation @ Matrix.Translation(-heads[name]) @ rest[name]


def pose(t):
    d = depth(t)
    shin = math.radians(2 + 20 * d)
    thigh = math.radians(2 + 73 * d)
    lean = math.radians(2 + 28 * d)
    joints = {}
    for side in ["l", "r"]:
        ankle = heads["foot_" + side].copy()
        knee = heads["calf_" + side].copy()
        hip = heads["thigh_" + side].copy()
        knee.x = ankle.x
        ls = (tails["calf_" + side] - heads["calf_" + side]).length
        lt = (tails["thigh_" + side] - heads["thigh_" + side]).length
        syz = math.sqrt(ls * ls - (ankle.x - knee.x) ** 2)
        tyz = math.sqrt(lt * lt - (knee.x - hip.x) ** 2)
        knee.y = ankle.y - syz * math.sin(shin)
        knee.z = ankle.z + syz * math.cos(shin)
        hip.y = knee.y + tyz * math.sin(thigh)
        hip.z = knee.z + tyz * math.cos(thigh)
        joints[side] = (hip, knee, ankle)
    hip = (joints["l"][0] + joints["r"][0]) / 2
    upper = Matrix.Translation(hip) @ Matrix.Rotation(lean, 4, "X") @ Matrix.Translation(-pivot)
    wanted = {"Root": Matrix.Translation(hip - pivot) @ rest["Root"]}
    for name in ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head", "clavicle_l", "clavicle_r"]:
        wanted[name] = upper @ rest[name]
    for side in ["l", "r"]:
        h, k, a = joints[side]
        wanted["thigh_" + side] = aim("thigh_" + side, h, k)
        wanted["calf_" + side] = aim("calf_" + side, k, a)
        wanted["foot_" + side] = rest["foot_" + side].copy()
        wanted["ball_" + side] = rest["ball_" + side].copy()
        shoulder = upper @ heads["upperarm_" + side]
        la = (tails["upperarm_" + side] - heads["upperarm_" + side]).length
        lf = (tails["lowerarm_" + side] - heads["lowerarm_" + side]).length
        elbow = shoulder + Vector((0, -math.sqrt(la * la - 0.02**2), -0.02))
        wrist = elbow + Vector((0, -math.sqrt(lf * lf - 0.015**2), 0.015))
        wanted["upperarm_" + side] = aim("upperarm_" + side, shoulder, elbow)
        wanted["lowerarm_" + side] = aim("lowerarm_" + side, elbow, wrist)
        hand_rotation = (
            (tails["lowerarm_" + side] - heads["lowerarm_" + side])
            .rotation_difference(wrist - elbow)
            .to_matrix()
            .to_4x4()
        )
        hand_transform = (
            Matrix.Translation(wrist) @ hand_rotation @ Matrix.Translation(-heads["hand_" + side])
        )
        for name in rest:
            if name == "hand_" + side or (
                name.endswith("_" + side)
                and name.split("_")[0] in ["index", "middle", "pinky", "ring", "thumb"]
            ):
                wanted[name] = hand_transform @ rest[name]
    assert set(wanted) == set(rest)
    for pb in rig.pose.bones:
        kwargs = (
            {"parent_matrix": wanted[pb.parent.name], "parent_matrix_local": rest[pb.parent.name]}
            if pb.parent
            else {}
        )
        pb.matrix_basis = pb.bone.convert_local_to_pose(wanted[pb.name], rest[pb.name], invert=True, **kwargs)
    bpy.context.view_layer.update()
    foot_error = max((rig.pose.bones["foot_" + s].head - heads["foot_" + s]).length for s in ["l", "r"])
    assert foot_error < 1e-4, foot_error
    bone_error = max(
        abs((pb.tail - pb.head).length - (tails[pb.name] - heads[pb.name]).length) for pb in rig.pose.bones
    )
    assert bone_error < 1e-5, bone_error
    knee_gap = (joints["l"][1] - joints["r"][1]).length
    assert knee_gap > 0.30, knee_gap
    return {
        "phase": d,
        "foot_joint_error_m": foot_error,
        "bone_length_error_m": bone_error,
        "knee_gap_m": knee_gap,
    }


pose(0)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "muscular-squat.blend"))
if args.prepare_only:
    pass
elif args.validate_only:
    metrics = [pose(i / 96) for i in range(96)]
    (OUT / "motion-checks.json").write_text(json.dumps(metrics, indent=2))
    for phase in [0, 0.275, 0.5]:
        pose(phase)
        obj = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = obj.to_mesh()
        minimum = min(v.co.z for v in mesh.vertices)
        obj.to_mesh_clear()
        assert -0.01 < minimum < 0.01, minimum
        print("Talpă: fază", phase, "z minim", minimum, flush=True)
    print("Verificate 96 de poziții: tălpi fixe, lungimi constante, genunchi separați.", flush=True)
elif args.preview:
    for name, t in [("standing", 0), ("bottom", 0.5)]:
        pose(t)
        scene.render.filepath = str(OUT / f"{name}.png")
        bpy.ops.render.render(write_still=True)
else:
    frames = OUT / "frames"
    frames.mkdir(exist_ok=True)
    cached = {}
    metrics = []
    for i in range(96):
        key = round(depth(i / 96), 8)
        destination = frames / f"{i:04}.png"
        metrics.append(pose(i / 96))
        if key in cached:
            shutil.copyfile(cached[key], destination)
        else:
            scene.render.filepath = str(destination)
            bpy.ops.render.render(write_still=True)
            cached[key] = destination
        print("Cadru", i + 1, "/96; poziții randate", len(cached), flush=True)
    (OUT / "motion-checks.json").write_text(json.dumps(metrics, indent=2))
