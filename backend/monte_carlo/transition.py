import random

class ProbabilisticBranch:
    def __init__(self, prob: float, update: str):
        self.prob = prob
        self.update = update

class Transition:
    def __init__(self, guard: str, branches: list):
        self.guard = guard
        self.branches = branches

    def enabled(self, state: State) -> bool:
        return GuardEvaluator.eval_guard(self.guard, state)

    def sample(self, state: State) -> State:
        r = random.random()
        acc = 0.0
        for b in self.branches:
            acc += b.prob
            if r <= acc:
                return UpdateEvaluator.apply(b.update, state)
        return UpdateEvaluator.apply(self.branches[-1].update, state)

