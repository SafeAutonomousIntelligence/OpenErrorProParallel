from backend.monte_carlo.simulation_run import SimulationRun
from backend.check_goal import CheckGoal

from core.model.depm import DEPM

from types import CodeType


UpdatesInfo = list[list[tuple[str, CodeType | None]]]
PropUpdateInfo = tuple[list[float], UpdatesInfo]

_simulation: SimulationRun | None = None


def init_worker(
        depm: DEPM,
        guard_codes_bytes,
        prob_updates_codes_bytes,
        formula_codes_bytes,
        transition_codes_bytes,
        prob_goals: list[CheckGoal],
        mttf_goals: list[CheckGoal],
):
    import random
    random.seed()

    import marshal
    global _simulation

    command_to_guard_code = {
        cmd: marshal.loads(b) if b else None
        for cmd, b in guard_codes_bytes.items()
    }
    command_to_prob_updates_code = {
        f: marshal.loads(b) for f, b in prob_updates_codes_bytes.items()
    }
    failure_to_formula_code = {
        f: marshal.loads(b) for f, b in formula_codes_bytes.items()
    }
    transition_to_guard_code = {
        t: marshal.loads(b) if b else None
        for t, b in transition_codes_bytes.items()
    }

    _simulation = SimulationRun(
        depm,
        command_to_guard_code,
        command_to_prob_updates_code,
        failure_to_formula_code,
        transition_to_guard_code,
        prob_goals,
        mttf_goals,
    )

def worker(
        converged_probs: list[bool],
        converged_mttfs: list[bool],
        batch_size: int
) -> list[tuple[list[float], list[float]]]:
    results = []

    for _ in range(batch_size):
        result = _simulation.execute(converged_probs, converged_mttfs)
        results.append(result)

    return results
