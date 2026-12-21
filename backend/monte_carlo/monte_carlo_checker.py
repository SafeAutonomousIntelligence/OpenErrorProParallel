from core.model.control_flow_transition import ControlFlowTransition
from core.model.variable import TextualVariable, NumericalVariable
from core.model.element import Command, Element
from core.model.failure_formula import FailureFormula

from backend.check_goal import CheckGoal
from backend.model_checker import ModelChecker
from backend.result import CheckerResults, FailureResult
from core.model.depm import DEPM

import os
import math
import marshal
from types import CodeType
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED

from backend.monte_carlo.predicate_normalizer import PredicateNormalizer
from backend.monte_carlo.update_normalizer import UpdateNormalizer
from backend.monte_carlo.welford_stats import WelfordStats
from backend.monte_carlo.simulation_run import SimulationRun
from backend.monte_carlo.worker import worker, init_worker

from backend.monte_carlo.utils import critical_val_from_confidence_level


UpdatesInfo = list[list[tuple[str, CodeType | None]]]
PropUpdateInfo = tuple[list[float], UpdatesInfo]


class MonteCarloChecker(ModelChecker):
    MAX_SAMPLE_COUNT = 2_000_000

    def __init__(
            self,
            depm: DEPM,
            prob_precision: float,
            mttf_precision: float,
            confidence_level: float,
            max_workers: int | None = None
    ) -> None:
        super().__init__(depm, prob_precision, mttf_precision)

        self._max_workers = max_workers if max_workers else os.cpu_count()

        self._critical_val = critical_val_from_confidence_level(confidence_level)

        self._satisfied_failures_counts: list[int] = []
        self._cum_times: list[float] = []

        self._prob_goals: list[CheckGoal] = []
        self._mttf_goals: list[CheckGoal] = []

        self._converged_probs: list[bool] = []
        self._converged_mttfs: list[bool] = []

        self._prob_stats: list[WelfordStats] = []
        self._mttf_stats: list[WelfordStats] = []

        self._prob_sample_count_to_converge: list[int] = []
        self._mttf_sample_count_to_converge: list[int] = []

        self._command_to_guard_code: dict[Command, CodeType | None] = {}
        self._command_to_prob_updates_code: dict[Command, PropUpdateInfo] = {}
        self._failure_to_formula_code: dict[FailureFormula, CodeType] = {}
        self._transition_to_guard_code: dict[ControlFlowTransition, CodeType | None] = {}

        self._simulation: SimulationRun | None = None

    def check_all(
            self,
            goals: list[CheckGoal]
    ) -> CheckerResults:
        if not goals:
            raise ValueError(
                "goals list is empty"
            )

        for goal in goals:
            if goal.needs_mttf:
                self._mttf_goals.append(goal)
            elif goal.needs_probability:
                self._prob_goals.append(goal)
            else:
                raise ValueError(
                    "Unknown check goal {}".format(goal)
                )

        failure_results = self.run()

        return CheckerResults(results=failure_results)

    def run(self) -> list[FailureResult]:
        self._compile()

        self._satisfied_failures_counts = [0 for _ in self._prob_goals]
        self._cum_times = [0 for _ in self._mttf_goals]

        self._converged_probs = [False for _ in self._prob_goals]
        self._converged_mttfs = [False for _ in self._mttf_goals]

        self._prob_stats = [WelfordStats() for _ in self._prob_goals]
        self._mttf_stats = [WelfordStats() for _ in self._mttf_goals]

        self._prob_sample_count_to_converge = [0 for _ in self._prob_goals]
        self._mttf_sample_count_to_converge = [0 for _ in self._mttf_goals]

        guard_codes_bytes = {
            cmd: marshal.dumps(c) if c else None
            for cmd, c in self._command_to_guard_code.items()
        }
        prob_updates_codes_bytes = {
            cmd: marshal.dumps(c) if c else None
            for cmd, c in self._command_to_prob_updates_code.items()
        }
        formula_codes_bytes = {
            cmd: marshal.dumps(c) if c else None
            for cmd, c in self._failure_to_formula_code.items()
        }
        transition_codes_bytes = {
            cmd: marshal.dumps(c) if c else None
            for cmd, c in self._transition_to_guard_code.items()
        }

        sample_count = 0

        with ProcessPoolExecutor(
            max_workers=self._max_workers,
            initializer=init_worker,
            initargs=(self._depm,
                      guard_codes_bytes,
                      prob_updates_codes_bytes,
                      formula_codes_bytes,
                      transition_codes_bytes,
                      self._prob_goals,
                      self._mttf_goals)
        ) as executor:
            batch_size = 100
            pending = set()
            for _ in range(self._max_workers):
                pending.add(executor.submit(worker,
                                            self._converged_probs.copy(),
                                            self._converged_mttfs.copy(),
                                            batch_size))

            converged = False
            while pending and not converged:
                done, pending = wait(pending, return_when=FIRST_COMPLETED)

                for _ in done:
                    pending.add(executor.submit(worker,
                                                self._converged_probs.copy(),
                                                self._converged_mttfs.copy(),
                                                batch_size))

                for future in done:
                    if converged:
                        break

                    results = future.result()
                    for satisfied_mask, times_to_failure in results:
                        for j in range(len(self._converged_probs)):
                            if not self._converged_probs[j]:
                                self._prob_sample_count_to_converge[j] += 1
                        for j in range(len(self._converged_mttfs)):
                            if not self._converged_mttfs[j]:
                                self._mttf_sample_count_to_converge[j] += 1

                        sample_count += 1

                        if sample_count % 100000 == 0:
                            print(f"current progress {sample_count}")

                        for j in range(len(satisfied_mask)):
                            if self._converged_probs[j]:
                                continue
                            val = int(satisfied_mask[j])
                            self._satisfied_failures_counts[j] += val

                            stats = self._prob_stats[j]
                            stats.update(val)

                            half_width = self._critical_val * stats.standard_error
                            if stats.n > 1000 and half_width <= stats.mean * self._prob_precision:
                                print(f"converged {self._prob_goals[j].failure.name} at {sample_count}")
                                self._converged_probs[j] = True

                        for j in range(len(times_to_failure)):
                            time = times_to_failure[j]
                            if self._converged_mttfs[j]:
                                continue

                            if time == math.inf:
                                self._cum_times[j] = math.inf
                                self._converged_mttfs[j] = True
                                print(f"converged {self._mttf_goals[j].failure.name}")
                            else:
                                self._cum_times[j] += time

                                stats = self._mttf_stats[j]
                                stats.update(time)

                                half_width = self._critical_val * stats.standard_error
                                if stats.n > 1000 and half_width <= stats.mean * self._mttf_precision:
                                    print(f"converged {self._mttf_goals[j].failure.name} at {sample_count}")
                                    self._converged_mttfs[j] = True

                        if (all(self._converged_probs) and all(self._converged_mttfs)) \
                                or sample_count > self.MAX_SAMPLE_COUNT:
                            for f in pending:
                                f.cancel()
                            executor.shutdown(wait=False, cancel_futures=True)
                            converged = True
                            break

        results = []
        for i, g in enumerate(self._prob_goals):
            prob = self._satisfied_failures_counts[i] / self._prob_sample_count_to_converge[i]
            result = FailureResult(g,
                                   self._converged_probs[i],
                                   self._prob_sample_count_to_converge[i],
                                   probability=prob)
            results.append(result)
        for i, g in enumerate(self._mttf_goals):
            mttf = self._cum_times[i] / self._mttf_sample_count_to_converge[i]
            result = FailureResult(g,
                                   self._converged_mttfs[i],
                                   self._mttf_sample_count_to_converge[i],
                                   mttf=mttf)
            results.append(result)
        return results

    def _compile_updates(
            self,
            updates: list[list[tuple[str, str]]]
    ) -> UpdatesInfo:
        compiled_updates: UpdatesInfo = []
        for update in updates:
            statements = []
            for lhs, rhs in update:
                rhs = self._compile_expression(rhs)
                statements.append((lhs, rhs))
            compiled_updates.append(statements)
        return compiled_updates

    def _compile_expression(
            self,
            expr: str
    ) -> CodeType | None:
        if not expr:
            return None
        return compile(expr, "<string>", "eval")

    def _compile(self) -> None:
        txt_variables = [
            var.name for var in self._depm.variables
            if isinstance(var, TextualVariable)
        ]
        for elem in self._depm.elements:
            for command in elem.commands:
                norm_guard = PredicateNormalizer.normalize(
                    command.guard,
                    txt_variables
                )
                self._command_to_guard_code[command] = self._compile_expression(norm_guard)

                probs, updates = UpdateNormalizer.normalize(
                    command.prob_update,
                    txt_variables
                )
                compiled_updates = self._compile_updates(updates)
                self._command_to_prob_updates_code[command] = (probs, compiled_updates)

        for module in self._depm.shared_modules:
            for command in module.commands:
                norm_guard = PredicateNormalizer.normalize(
                    command.command.guard,
                    txt_variables
                )
                self._command_to_guard_code[command.command] = self._compile_expression(norm_guard)

                probs, updates = UpdateNormalizer.normalize(
                    command.command.prob_update,
                    txt_variables
                )
                compiled_updates = self._compile_updates(updates)
                self._command_to_prob_updates_code[command.command] = (probs, compiled_updates)

        for elem in self._depm.elements:
            for transition in elem.transitions:
                norm_guard = PredicateNormalizer.normalize(
                    transition.guard,
                    txt_variables
                )
                self._transition_to_guard_code[transition] = self._compile_expression(norm_guard)

        goals = self._prob_goals + self._mttf_goals
        for g in goals:
            norm_formula = PredicateNormalizer.normalize(
                g.failure.formula,
                txt_variables
            )
            self._failure_to_formula_code[g.failure] = self._compile_expression(norm_formula)