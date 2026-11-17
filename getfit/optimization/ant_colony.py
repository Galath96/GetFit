"""ACO: construcții pe furnică, feromoni pe zi/slot/prescripție, evaporare."""

import math

from getfit.domain import canonical
from getfit.optimization.base import BaseOptimizer, Search
from getfit.optimization.construction import construct, repair


class Pheromones:
    def __init__(self):
        self.values = {}
        self.initial = 1.0

    def get(self, key: tuple) -> float:
        return self.values.get(key, self.initial)

    def update(self, evaporation: float, deposits: list[tuple[list[tuple], float]]) -> None:
        self.initial = max(0.01, (1 - evaporation) * self.initial)
        for key in self.values:
            self.values[key] = max(0.01, (1 - evaporation) * self.values[key])
        for keys, amount in deposits:
            for key in keys:
                self.values[key] = min(10, self.get(key) + amount)


def probabilities(pheromones: list[float], heuristics: list[float], alpha: float, beta: float) -> list[float]:
    logs = [alpha * math.log(t) + beta * math.log(h) for t, h in zip(pheromones, heuristics, strict=True)]
    peak = max(logs)
    values = [math.exp(v - peak) for v in logs]
    total = sum(values)
    return [v / total for v in values]


class AntColonyOptimizer(BaseOptimizer):
    name = "ACO"

    def run(self, search: Search) -> None:
        pheromones = Pheromones()
        iteration = 0
        while search.available and iteration < search.config.max_iterations:
            deposits = []
            for _ in range(min(search.config.ants, search.config.evaluation_budget - search.count)):

                def selector(day, slot, candidates, heuristics):
                    tau = [pheromones.get((day, slot, canonical(c))) for c in candidates]
                    weights = probabilities(tau, heuristics, search.config.alpha, search.config.beta)
                    return search.rng.choices(candidates, weights=weights, k=1)[0]

                def day_selector(candidates, heuristics):
                    tau = [pheromones.get(("day", d)) for d in candidates]
                    weights = probabilities(tau, heuristics, search.config.alpha, search.config.beta)
                    return search.rng.choices(candidates, weights=weights, k=1)[0]

                plan = repair(
                    construct(search.problem, search.rng, selector, day_selector), search.problem, search.rng
                )
                score = search.evaluate(plan)
                if not score.violations:
                    keys = [("day", d.weekday) for d in plan.days] + [
                        (d.weekday, slot, canonical(item))
                        for d in plan.days
                        for slot, item in enumerate(d.items)
                    ]
                    deposits.append((keys, search.config.deposit_q * (0.01 + score.total / 100)))
            pheromones.update(search.config.evaporation_rate, deposits)
            iteration += 1
        if search.available:
            search.stop_reason = "max_iterations"
