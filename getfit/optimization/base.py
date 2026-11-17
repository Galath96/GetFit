"""Buget comun, rezultate și măsurători pentru optimizatori."""

import time
import tracemalloc
from random import Random
from typing import Protocol

import psutil

from getfit.domain import AlgorithmConfig, HistoryPoint, OptimizationResult, Score, WorkoutPlan, canonical
from getfit.optimization.construction import construct, repair
from getfit.optimization.objective import evaluate
from getfit.optimization.problem import OptimizationProblem


class Optimizer(Protocol):
    def optimize(
        self, problem: OptimizationProblem, config: AlgorithmConfig, seed: int
    ) -> OptimizationResult: ...


class Search:
    def __init__(self, problem: OptimizationProblem, config: AlgorithmConfig, seed: int):
        self.problem = problem
        self.config = config
        self.rng = Random(seed)
        self.best_plan = None
        self.best_score = None
        self.history = []
        self.count = 0
        self.stop_reason = "evaluation_budget"

    @property
    def available(self) -> bool:
        return self.count < self.config.evaluation_budget

    def evaluate(self, plan: WorkoutPlan) -> Score:
        if not self.available:
            raise RuntimeError("Bugetul funcției obiectiv a fost epuizat.")
        score = evaluate(plan, self.problem)
        self.count += 1
        if not score.violations and (
            self.best_score is None
            or score.total > self.best_score.total
            or (score.total == self.best_score.total and canonical(plan) < canonical(self.best_plan))
        ):
            self.best_plan, self.best_score = plan, score
        self.history.append(
            HistoryPoint(
                evaluation=self.count,
                current_score=score.total,
                best_score=self.best_score.total if self.best_score else None,
                violations=len(score.violations),
            )
        )
        return score

    def initial(self) -> tuple[WorkoutPlan, Score]:
        for _ in range(min(100, self.config.evaluation_budget)):
            plan = repair(construct(self.problem, self.rng), self.problem, self.rng)
            score = self.evaluate(plan)
            if not score.violations or not self.available:
                return plan, score
        return plan, score


class BaseOptimizer:
    name: str

    def optimize(
        self, problem: OptimizationProblem, config: AlgorithmConfig, seed: int
    ) -> OptimizationResult:
        """Fiecare rulare are RNG propriu. Memoria Python este măsurată, RSS este un snapshot."""
        search = Search(problem, config, seed)
        diagnostics = problem.preflight()
        baseline = psutil.Process().memory_info().rss
        started = time.perf_counter()
        if tracemalloc.is_tracing():
            raise RuntimeError("Rulările instrumentate trebuie executate secvențial în procese izolate.")
        tracemalloc.start()
        try:
            if not diagnostics:
                self.run(search)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        elapsed = time.perf_counter() - started
        return OptimizationResult(
            algorithm_name=self.name,
            status="infeasible" if diagnostics else "completed" if search.best_plan else "no_feasible_found",
            best_plan=search.best_plan,
            best_score=search.best_score.total if search.best_score else None,
            score_components=search.best_score,
            execution_time=elapsed,
            peak_memory=peak,
            rss_baseline_bytes=baseline,
            rss_final_bytes=psutil.Process().memory_info().rss,
            objective_evaluations=search.count,
            convergence_history=tuple(search.history),
            seed=seed,
            configuration=config,
            weights=problem.weights,
            problem_fingerprint=problem.fingerprint,
            stop_reason="preflight" if diagnostics else search.stop_reason,
            diagnostics=diagnostics,
        )

    def run(self, search: Search) -> None:
        raise NotImplementedError
