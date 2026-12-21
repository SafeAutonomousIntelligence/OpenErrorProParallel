import random
import time

from backend.check_goal import CheckGoal
from backend.check_goal import Metric
from generator.depm_builder import DEPMBuilder
from generator.generator_config import GeneratorConfig
from monte_carlo_checker import MonteCarloChecker


def main():
    mttf_depm_builder = DEPMBuilder(GeneratorConfig().mttf())
    prob_depm_builder = DEPMBuilder(GeneratorConfig().probability())
    slow_total_elapsed = 0
    fast_total_elapsed = 0
    N = 100
    for i in range(N):
        print("new model started", i, "out of", N)
        if random.random() < 0.5:
            metric = Metric.MTTF
            depm = mttf_depm_builder.build()
        else:
            metric = Metric.PROBABILITY
            depm = prob_depm_builder.build()

        slow_checker = MonteCarloChecker(
            depm, 1e-2, 1e-2, 0.95, max_workers=1
        )
        fast_checker = MonteCarloChecker(
            depm, 1e-2, 1e-2, 0.95, max_workers=16
        )
        goals = [CheckGoal(f, metric) for f in depm.failure_formulas]

        start = time.perf_counter()
        slow_checker.check_all(goals)
        slow_total_elapsed += time.perf_counter() - start
        print("slow checked")

        start = time.perf_counter()
        fast_checker.check_all(goals)
        fast_total_elapsed += time.perf_counter() - start
        print("fast checked")

    print("slow avg time: ", slow_total_elapsed / N)
    print("fast avg time: ", fast_total_elapsed / N)


if __name__ == "__main__":
    main()
