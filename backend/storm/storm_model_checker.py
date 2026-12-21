import tempfile

import stormpy

import os
from typing import Any

from backend.check_goal import CheckGoal
from backend.model_checker import ModelChecker
from backend.result import CheckerResults, FailureResult
from core.model.depm import DEPM
from core.prism_converter import PrismConverter


class StormModelChecker(ModelChecker):
    def __init__(
            self,
            depm: DEPM,
            prob_precision: float,
            mttf_precision: float
    ) -> None:
        super().__init__(depm, prob_precision, mttf_precision)

        self._mttf_env = self._get_environment(self._mttf_precision)
        self._prob_env = self._get_environment(self._prob_precision)

        self._prism_program: Any = None
        self._model: Any = None
        self._properties: list[Any] = []
        self._goal_to_prop: dict[Any, Any] = {}

    def build(self, goals: list[CheckGoal]):
        self._goal_to_prop.clear()
        if not goals:
            raise ValueError(
                "goals list is empty"
            )

        program = self._get_prism_program()
        formulas = ";".join(self._goal_to_formula(g) for g in goals)
        self._properties = stormpy.parse_properties(formulas, program)

        self._model = stormpy.build_sparse_model(program, self._properties)
        if len(self._model.initial_states) != 1:
            raise RuntimeError(f"Expected one initial state, got {len(self._model.initial_states)}")

        for goal, prop in zip(goals, self._properties):
            self._goal_to_prop[goal] = prop

    def check(self, goal: CheckGoal) -> FailureResult:
        if goal not in self._goal_to_prop:
            raise ValueError("no property found for goal {}".format(goal.failure.name))
        prop = self._goal_to_prop[goal]

        init = self._model.initial_states[0]
        env = self._prob_env if goal.needs_probability else self._mttf_env
        res = stormpy.model_checking(
            self._model,
            prop,
            only_initial_states=True,
            environment=env
        )
        value = float(res.at(init))
        if goal.needs_probability:
            return FailureResult(goal, probability=value)
        else:
            return FailureResult(goal, mttf=value)

    def check_all(
            self,
            goals: list[CheckGoal]
    ) -> CheckerResults:
        if not goals:
            raise ValueError(
                "goals list is empty"
            )

        return CheckerResults([self.check(g) for g in goals])

    def _get_prism_program(self) -> Any:
        if self._prism_program is None:
            prism_str = PrismConverter(self._depm).to_prism()
            fd, path = tempfile.mkstemp(suffix=".pm")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(prism_str)
                self._prism_program = stormpy.parse_prism_program(path)
            finally:
                os.remove(path)
        return self._prism_program

    @staticmethod
    def _get_environment(
            precision: float
    ) -> stormpy.Environment:
        env = stormpy.Environment()
        env.solver_environment.set_linear_equation_solver_type(stormpy.EquationSolverType.native)
        env.solver_environment.native_solver_environment.method = (
            stormpy.NativeLinearEquationSolverMethod.optimistic_value_iteration
        )
        env.solver_environment.native_solver_environment.precision = stormpy.Rational(precision)
        return env

    @staticmethod
    def _goal_to_formula(
            goal: CheckGoal
    ) -> str:
        if goal.needs_probability:
            property_str_prefix = "P"
        elif goal.needs_mttf:
            property_str_prefix = "R"
        else:
            raise ValueError(
                'Unknown goal metric {}'.format(goal.metric)
            )
        return f'{property_str_prefix}=? [ F "{goal.failure.name}" ]'
