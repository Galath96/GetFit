"""Simulated Annealing implementat fără biblioteci de optimizare."""

import math

from getfit.optimization.base import BaseOptimizer, Search
from getfit.optimization.construction import neighbor


def accepts(delta: float, temperature: float, draw: float) -> bool:
    return delta >= 0 or draw < math.exp(delta / temperature)


class SimulatedAnnealingOptimizer(BaseOptimizer):
    name = "SA"

    def run(self, search: Search) -> None:
        current, score = search.initial()
        temperature = search.config.initial_temperature
        iterations = 0
        while search.available and iterations < search.config.max_iterations:
            if temperature < search.config.min_temperature:
                search.stop_reason = "min_temperature"
                break
            candidate = neighbor(current, search.problem, search.rng)
            candidate_score = search.evaluate(candidate)
            if accepts(candidate_score.total - score.total, temperature, search.rng.random()):
                current, score = candidate, candidate_score
            temperature *= search.config.cooling_rate
            iterations += 1
        if search.available and iterations >= search.config.max_iterations:
            search.stop_reason = "max_iterations"
