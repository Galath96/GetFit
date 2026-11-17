"""Servicii de calcul serializabile pentru procesele de lucru."""

from getfit.domain import AlgorithmConfig, UserProfile, Weights
from getfit.optimization.ant_colony import AntColonyOptimizer
from getfit.optimization.problem import OptimizationProblem
from getfit.optimization.simulated_annealing import SimulatedAnnealingOptimizer
from getfit.optimization.tabu_search import TabuSearchOptimizer

OPTIMIZERS = {"SA": SimulatedAnnealingOptimizer, "TS": TabuSearchOptimizer, "ACO": AntColonyOptimizer}
ALGORITHM_NAMES = {"SA": "Simulated Annealing", "TS": "Tabu Search", "ACO": "Ant Colony Optimization"}


def generate(
    profile: dict, algorithm: str, config: dict, seed: int, weights: dict | None = None
) -> list[dict]:
    problem = OptimizationProblem(UserProfile.model_validate(profile), Weights.model_validate(weights or {}))
    configuration = AlgorithmConfig.model_validate(config)
    algorithms = tuple(OPTIMIZERS) if algorithm == "all" else (algorithm,)
    if any(name not in OPTIMIZERS for name in algorithms):
        raise ValueError("Algoritm necunoscut.")
    return [
        OPTIMIZERS[name]().optimize(problem, configuration, seed).model_dump(mode="json")
        for name in algorithms
    ]
