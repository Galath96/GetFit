"""Generează corpul uman CC0 cu MPFB, pentru aceeași animație de genuflexiuni."""

import argparse
import json
import sys
from pathlib import Path

import addon_utils
import bpy

ROOT = Path("/workspace/.getfit-build/human-model/mpfb2-master/src")
parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, default=Path("/workspace/artifacts/exercise-squat-muscular"))
parser.add_argument("--definition", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
OUT = args.output
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT))
# În modul headless, datele extensiei rămân în workspace, fără preferințe globale.
user = Path("/workspace/.getfit-build/mpfb-user")
user.mkdir(exist_ok=True)
original_extension_path = bpy.utils.extension_path_user


def extension_path(package, **kwargs):
    if package == "mpfb":
        target = user / kwargs.get("path", "")
        target.mkdir(parents=True, exist_ok=True)
        return str(target)
    return original_extension_path(package, **kwargs)


bpy.utils.extension_path_user = extension_path

addon_utils.enable("mpfb", default_set=True, persistent=False)
# MPFB trebuie înregistrat înainte de importarea serviciilor care folosesc proprietățile sale.
from mpfb.services.humanservice import HumanService  # noqa: E402
from mpfb.services.targetservice import TargetService  # noqa: E402

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
macro = TargetService.get_default_macro_info_dict()
macro.update(
    gender=1.0, age=0.35, muscle=1.0, weight=0.26 if args.definition else 0.42, proportions=0.7, height=0.5
)
human = HumanService.create_human(macro_detail_dict=macro)
targets = ROOT / "mpfb/data/targets"
for target, weight in [
    ("stomach/stomach-tone-incr", 0.9),
    ("torso/torso-muscle-pectoral-incr", 0.6),
    ("torso/torso-muscle-dorsi-incr", 0.35),
    ("arms/l-upperarm-muscle-incr", 0.35),
    ("arms/r-upperarm-muscle-incr", 0.35),
    ("legs/l-upperleg-muscle-incr", 0.45),
    ("legs/r-upperleg-muscle-incr", 0.45),
]:
    TargetService.load_target(human, str(targets / (target + ".target.gz")), weight=weight)
if args.definition:
    for race in ["african", "asian", "caucasian"]:
        TargetService.load_target(
            human, str(targets / f"expression/units/{race}/mouth-corner-puller.target.gz"), weight=0.065
        )
TargetService.bake_targets(human)
rig = HumanService.add_builtin_rig(human, "game_engine")
print("HUMAN", human.name, "vertices", len(human.data.vertices), "bones", len(rig.data.bones))
info = {
    b.name: {
        "head": list(b.head_local),
        "tail": list(b.tail_local),
        "parent": b.parent.name if b.parent else None,
    }
    for b in rig.data.bones
}
(OUT / "bones.json").write_text(json.dumps(info, indent=2))
(OUT / "groups.json").write_text(json.dumps([g.name for g in human.vertex_groups], indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "human-base.blend"))
