"""CLI reproductibil, câte un proces nou pentru fiecare rulare."""

import argparse
import hashlib
import json
import multiprocessing
import platform
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

from getfit.benchmark import plots, summarize
from getfit.domain import AlgorithmConfig, UserProfile
from getfit.optimization.problem import OptimizationProblem
from getfit.services import generate


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--runs", type=int, default=3, help="Seed-uri, fiecare rulat cu toate cele trei algoritmi"
    )
    parser.add_argument("--budget", type=int, default=100)
    parser.add_argument("--seed", type=int, default=1000)
    parser.add_argument(
        "--profile", type=Path, help="Profil JSON; implicit profilul demonstrativ fără echipament"
    )
    parser.add_argument(
        "--output", type=Path, help="Director nou, fără suprascrierea unui experiment existent"
    )
    args = parser.parse_args()
    if not 1 <= args.runs <= 30:
        parser.error("--runs trebuie să fie între 1 și 30")
    profile = UserProfile.model_validate_json(args.profile.read_text()) if args.profile else UserProfile()
    config = AlgorithmConfig(evaluation_budget=args.budget)
    diagnostics = OptimizationProblem(profile).preflight()
    if diagnostics:
        parser.error(" ".join(diagnostics))
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = args.output or Path("var/benchmarks") / stamp
    output.mkdir(parents=True, exist_ok=False)
    code = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
    status = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, check=False)
    manifest = {
        "schema_version": 1,
        "created_at": stamp,
        "status": "running",
        "profile": profile.model_dump(mode="json"),
        "configuration": config.model_dump(),
        "seeds": list(range(args.seed, args.seed + args.runs)),
        "python": sys.version,
        "platform": platform.platform(),
        "code_head": code.stdout.strip(),
        "dirty_checkout": bool(status.stdout.strip()),
        "measurement": "perf_counter + tracemalloc; RSS initial/final snapshots, fără peak RSS",
        "dependencies": {
            package: version(package) for package in ("pydantic", "pandas", "matplotlib", "psutil")
        },
    }
    manifest_path = output / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    results = []
    failures = []
    try:
        with ProcessPoolExecutor(
            max_workers=1, max_tasks_per_child=1, mp_context=multiprocessing.get_context("spawn")
        ) as pool:
            with (output / "runs.jsonl").open("w") as stream:
                names = ["SA", "TS", "ACO"]
                for run_index, seed in enumerate(manifest["seeds"]):
                    offset = run_index % 3
                    for name in names[offset:] + names[:offset]:
                        result = pool.submit(
                            generate, profile.model_dump(mode="json"), name, config.model_dump(), seed
                        ).result()[0]
                        results.append(result)
                        stream.write(json.dumps(result, ensure_ascii=False, allow_nan=False) + "\n")
                        stream.flush()
                        if result["status"] != "completed":
                            failures.append(
                                {
                                    "algorithm": name,
                                    "seed": seed,
                                    "status": result["status"],
                                    "diagnostics": result["diagnostics"],
                                }
                            )
                        print(
                            f"{name} seed={seed}: {result['status']}, scor={result['best_score']}, evaluări={result['objective_evaluations']}",
                            flush=True,
                        )
        summary = summarize(results)
        summary.to_csv(output / "summary.csv", index=False)
        plots(results, output / "plots")
        manifest["status"] = "completed_with_failures" if failures else "completed"
        manifest["completed_runs"] = len(results)
        manifest["failures"] = failures
        manifest["problem_fingerprint"] = results[0]["problem_fingerprint"]
        manifest["files"] = {
            str(p.relative_to(output)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(output.rglob("*"))
            if p.is_file() and p != manifest_path
        }
        print(summary.to_string(index=False))
        print(f"Rezultate: {output}")
        return 1 if failures else 0
    except BaseException:
        manifest["status"] = "interrupted"
        manifest["completed_runs"] = len(results)
        raise
    finally:
        temporary = manifest_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
        temporary.replace(manifest_path)


if __name__ == "__main__":
    raise SystemExit(main())
