"""Agregare și grafice din rezultate reale, cu refuzul loturilor incompatibile."""

import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path("var/cache/matplotlib").resolve()))
os.environ.setdefault("XDG_CACHE_HOME", str(Path("var/cache").resolve()))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from getfit.domain import OptimizationResult


def summarize(results: list[dict]) -> pd.DataFrame:
    if not results:
        raise ValueError("Lotul nu conține rulări.")
    parsed = [OptimizationResult.model_validate(r) for r in results]
    if len({r.problem_fingerprint for r in parsed}) != 1:
        raise ValueError("Lot incompatibil: profil, catalog sau ponderi diferite.")
    if len({r.configuration.evaluation_budget for r in parsed}) != 1:
        raise ValueError("Lot incompatibil: bugete diferite.")
    pairs = [(r.algorithm_name, r.seed) for r in parsed]
    if len(set(pairs)) != len(pairs):
        raise ValueError("Lotul conține duplicate algoritm/seed.")
    seed_sets = {
        tuple(sorted(r.seed for r in parsed if r.algorithm_name == name))
        for name in {r.algorithm_name for r in parsed}
    }
    if len(seed_sets) != 1:
        raise ValueError("Lot incompatibil: algoritmii nu au aceleași seed-uri.")
    for algorithm in {r.algorithm_name for r in parsed}:
        configs = {r.configuration.model_dump_json() for r in parsed if r.algorithm_name == algorithm}
        if len(configs) != 1:
            raise ValueError("Lot incompatibil: configurații diferite pentru același algoritm.")
    rows = []
    for r in parsed:
        rows.append(
            {
                "algorithm": r.algorithm_name,
                "seed": r.seed,
                "status": r.status,
                "score": r.best_score,
                "seconds": r.execution_time,
                "python_peak_kb": r.peak_memory / 1024,
                "evaluations": r.objective_evaluations,
                "comparable": r.best_plan is not None
                and r.objective_evaluations == r.configuration.evaluation_budget,
            }
        )
    frame = pd.DataFrame(rows)
    summary = []
    for name, group in frame.groupby("algorithm", sort=True):
        comparable = group[group.comparable]
        scores = comparable.score.dropna()
        summary.append(
            {
                "algorithm": name,
                "runs": len(group),
                "valid": int(group.score.notna().sum()),
                "comparable": len(comparable),
                "success_rate": float(group.score.notna().mean()),
                "best": scores.max(),
                "mean": scores.mean(),
                "median": scores.median(),
                "std": scores.std(ddof=1),
                "iqr": scores.quantile(0.75) - scores.quantile(0.25),
                "mean_seconds": group.seconds.mean(),
                "mean_python_peak_kb": group.python_peak_kb.mean(),
                "mean_evaluations": group.evaluations.mean(),
            }
        )
    return pd.DataFrame(summary)


def plots(results: list[dict], output: Path) -> None:
    """Patru figuri standalone; nu inventează serii pentru rezultate lipsă."""
    summarize(results)
    output.mkdir(parents=True, exist_ok=True)
    names = sorted({r["algorithm_name"] for r in results})
    colors = {"SA": "#7c6dfa", "TS": "#22b8a0", "ACO": "#e69548"}
    with plt.rc_context({"figure.figsize": (8, 4.5), "axes.spines.top": False, "axes.spines.right": False}):
        fig, ax = plt.subplots()
        for name in names:
            series = [
                pd.Series(
                    {
                        p["evaluation"]: p["best_score"]
                        for p in r["convergence_history"]
                        if p["best_score"] is not None
                    }
                )
                for r in results
                if r["algorithm_name"] == name
                and r["objective_evaluations"] == r["configuration"]["evaluation_budget"]
            ]
            if not series:
                continue
            data = pd.concat(series, axis=1)
            median = data.median(axis=1)
            ax.plot(median.index, median, label=name, color=colors[name])
            ax.fill_between(
                median.index,
                data.quantile(0.25, axis=1),
                data.quantile(0.75, axis=1),
                color=colors[name],
                alpha=0.15,
            )
        ax.set(xlabel="Evaluări", ylabel="Cel mai bun scor", title="Convergență: mediană și interval 25–75%")
        ax.legend()
        fig.tight_layout()
        fig.savefig(output / "convergence.png", dpi=160)
        plt.close(fig)
        for metric, label, filename in (
            ("execution_time", "Secunde (cu instrumentare)", "time.png"),
            ("peak_memory", "Memorie Python, KB", "memory.png"),
        ):
            fig, ax = plt.subplots()
            values = [
                [
                    r[metric] / (1024 if metric == "peak_memory" else 1)
                    for r in results
                    if r["algorithm_name"] == name
                ]
                for name in names
            ]
            ax.bar(names, [sum(v) / len(v) for v in values], color=[colors[n] for n in names])
            for x, values_for_name in enumerate(values):
                ax.scatter([x] * len(values_for_name), values_for_name, color="#222222", s=14, zorder=3)
            ax.set(ylabel=label, title="Media și valorile fiecărei rulări")
            fig.tight_layout()
            fig.savefig(output / filename, dpi=160)
            plt.close(fig)
        fig, ax = plt.subplots()
        valid_names = [
            name
            for name in names
            if any(r["algorithm_name"] == name and r["best_score"] is not None for r in results)
        ]
        if valid_names:
            values = [
                [
                    r["best_score"]
                    for r in results
                    if r["algorithm_name"] == name and r["best_score"] is not None
                ]
                for name in valid_names
            ]
            ax.boxplot(values, tick_labels=valid_names)
            for x, group in enumerate(values, 1):
                ax.scatter([x] * len(group), group, color=colors[valid_names[x - 1]], s=16, zorder=3)
        else:
            ax.text(0.5, 0.5, "Niciun scor valid", ha="center", transform=ax.transAxes)
        ax.set(ylabel="Scor valid", title="Distribuția scorurilor; toate rulările valide")
        fig.tight_layout()
        fig.savefig(output / "scores.png", dpi=160)
        plt.close(fig)
