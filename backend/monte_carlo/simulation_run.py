from backend.monte_carlo.guard_evaluator import GuardEvaluator
from backend.monte_carlo.update_evaluator import UpdateEvaluator
from backend.monte_carlo.property_evaluator import PropertyEvaluator
from backend.check_goal import CheckGoal

from core.model.control_flow_transition import ControlFlowTransition
from core.model.variable import TextualVariable, NumericalVariable
from core.model.element import Command, Element
from core.model.failure_formula import FailureFormula
from core.model.depm import DEPM

import random
import math
from types import CodeType


UpdatesInfo = list[list[tuple[str, CodeType | None]]]
PropUpdateInfo = tuple[list[float], UpdatesInfo]


class SimulationRun:
    MAX_STEP_COUNT_PER_SAMPLE = 5_000

    def __init__(
            self,
            depm: DEPM,
            command_to_guard_code: dict[Command, CodeType | None],
            command_to_prob_updates_code: dict[Command, PropUpdateInfo],
            failure_to_formula_code: dict[FailureFormula, CodeType],
            transition_to_guard_code: dict[ControlFlowTransition, CodeType | None],
            prob_goals: list[CheckGoal],
            mttf_goals: list[CheckGoal],
    ):
        self._depm = depm

        self._vars: dict[str, str | int] = {}
        self._updated_vars: list[tuple[str, str | int]] = []
        self._name_to_var = {}

        self._current_elements: list[Element] = []

        self._satisfied_mask: list[bool] = []

        self._satisfied_mttf_mask: list[bool] = []
        self._times_to_failure: list[float] = []

        self._prob_goals: list[CheckGoal] = prob_goals
        self._mttf_goals: list[CheckGoal] = mttf_goals

        self._command_to_guard_code: dict[Command, CodeType | None] = command_to_guard_code
        self._command_to_prob_updates_code: dict[Command, PropUpdateInfo] = command_to_prob_updates_code
        self._failure_to_formula_code: dict[FailureFormula, CodeType] = failure_to_formula_code
        self._transition_to_guard_code: dict[ControlFlowTransition, CodeType | None] = transition_to_guard_code

        self._elem_to_elapsed_time: dict[Element, int] = {}
        self._elem_to_repetitions_done: dict[Element, int] = {}

    def execute(self,
                converged_probs: list[bool],
                converged_mttfs: list[bool]
        ) -> tuple[list[float], list[float]]:
        self._elem_to_repetitions_done.clear()
        self._elem_to_elapsed_time.clear()
        for elem in self._depm.elements:
            self._elem_to_elapsed_time[elem] = 1
            self._elem_to_repetitions_done[elem] = 1

        self._vars.clear()
        self._name_to_var.clear()
        for variable in self._depm.variables:
            self._vars[variable.name] = variable.value
            self._name_to_var[variable.name] = variable

        self._current_elements = [process.init_element for process in self._depm.processes]
        self._satisfied_mask = converged_probs.copy()
        self._satisfied_mttf_mask = converged_mttfs.copy()
        self._times_to_failure = [0 for _ in self._mttf_goals]

        for _ in range(self.MAX_STEP_COUNT_PER_SAMPLE):
            if self._step():
                break

        for i in range(len(self._times_to_failure)):
            if not self._satisfied_mttf_mask[i]:
                self._times_to_failure[i] = math.inf

        return self._satisfied_mask.copy(), self._times_to_failure.copy()

    def _step(self) -> bool:
        self._update_satisfied_mask()

        is_absorbing = self._is_absorbing_state()

        shared_enabled_commands = self._get_shared_enabled_commands()

        self._compute_current_elements_state()

        self._compute_shared_modules_state(shared_enabled_commands)

        self._update_vars()

        self._update_current_elements()

        return (all(self._satisfied_mask) and all(self._satisfied_mttf_mask)) or is_absorbing

    def _compute_shared_modules_state(
            self,
            shared_enabled_commands: list[Command | None]
    ) -> None:
        for command in shared_enabled_commands:
            if not command:
                continue
            statements = random.choices(
                self._command_to_prob_updates_code[command][1],
                self._command_to_prob_updates_code[command][0]
            )[0]
            self._updated_vars.extend(UpdateEvaluator.apply(statements, self._vars))

    def _compute_current_elements_state(self) -> None:
        for cur_elem in self._current_elements:
            enabled_commands = []
            for command in cur_elem.commands:
                if GuardEvaluator.satisfied(self._command_to_guard_code[command], self._vars):
                    if self._elem_to_elapsed_time[cur_elem] < cur_elem.duration:
                        enabled_commands.append(None)
                    else:
                        enabled_commands.append(command)

            if len(enabled_commands) == 0:
                raise Exception(f"no enabled commands in process {cur_elem.name}")
            if len(enabled_commands) > 1:
                raise Exception(f"more than 1 enabled commands in process {cur_elem.name}")

            if not enabled_commands[0]:
                continue

            statements = random.choices(
                self._command_to_prob_updates_code[enabled_commands[0]][1],
                self._command_to_prob_updates_code[enabled_commands[0]][0]
            )[0]
            self._updated_vars.extend(UpdateEvaluator.apply(statements, self._vars))

    def _update_vars(self) -> None:
        for name, value in self._updated_vars:
            variable = self._name_to_var[name]
            if isinstance(variable, TextualVariable) \
                    and value not in variable.value_options:
                raise Exception(f"Variable {name} not in options")
            if isinstance(variable, NumericalVariable) \
                    and (value < variable.lower or value > variable.upper):
                raise Exception(f"Variable {name} is out of range")
            self._vars[name] = value
        self._updated_vars.clear()

    def _update_satisfied_mask(self) -> None:
        for i, g in enumerate(self._prob_goals):
            if self._satisfied_mask[i]:
                continue
            if PropertyEvaluator.apply(self._failure_to_formula_code[g.failure], self._vars):
                self._satisfied_mask[i] = True

        for i, g in enumerate(self._mttf_goals):
            if self._satisfied_mttf_mask[i]:
                continue
            if PropertyEvaluator.apply(self._failure_to_formula_code[g.failure], self._vars):
                self._satisfied_mttf_mask[i] = True

    def _update_current_elements(self) -> None:
        for i, cur_elem in enumerate(self._current_elements):
            if not cur_elem.transitions:
                continue

            for j in range(len(self._times_to_failure)):
                if not self._satisfied_mttf_mask[j]:
                    self._times_to_failure[j] += 1

            enabled_transitions = []
            for transition in cur_elem.transitions:
                if GuardEvaluator.satisfied(self._transition_to_guard_code[transition], self._vars):
                    if self._elem_to_elapsed_time[cur_elem] < cur_elem.duration:
                        enabled_transitions.append(None)
                        self._elem_to_elapsed_time[cur_elem] += 1
                    elif self._elem_to_repetitions_done[cur_elem] < cur_elem.repetition_count:
                        enabled_transitions.append(None)
                        self._elem_to_elapsed_time[cur_elem] = 1
                        self._elem_to_repetitions_done[cur_elem] += 1
                    else:
                        enabled_transitions.append(transition)
                        self._elem_to_elapsed_time[cur_elem] = 1
                        self._elem_to_repetitions_done[cur_elem] = 1

            if not enabled_transitions:
                raise Exception("no enabled transitions")
            if len(enabled_transitions) > 1:
                raise Exception("more than 1 enabled transitions")

            if not enabled_transitions[0]:
                continue

            probs = []
            targets = []
            for target in enabled_transitions[0].targets:
                probs.append(target.prob)
                targets.append(target.target)

            self._current_elements[i] = random.choices(targets, probs)[0]

    def _get_shared_enabled_commands(self) -> list[Command | None]:
        shared_enabled_commands: list[Command | None] = []
        for module in self._depm.shared_modules:
            shared_commands_to_check: list[tuple[Command, list[Element]]] = []
            for shared_command in module.commands:
                if set(shared_command.cf_equality_elements).issubset(self._current_elements) \
                        and set(shared_command.cf_inequality_elements).isdisjoint(self._current_elements):
                    shared_commands_to_check.append((shared_command.command, shared_command.cf_equality_elements))
            if len(shared_commands_to_check) == 0:
                raise Exception("deadlock in shared module")
            enabled_shared_commands = []
            for command, equality_elements in shared_commands_to_check:
                if GuardEvaluator.satisfied(self._command_to_guard_code[command], self._vars):
                    are_all_elems_on_exit = all(
                        [True if elem.duration == self._elem_to_elapsed_time[elem] else False for elem in
                         equality_elements]
                    )
                    if are_all_elems_on_exit:
                        enabled_shared_commands.append(command)
                    else:
                        enabled_shared_commands.append(None)

            if len(enabled_shared_commands) == 0:
                raise Exception("no enabled commands in shared module")
            if len(enabled_shared_commands) > 1:
                raise Exception("more than 1 enabled commands in shared module")

            shared_enabled_commands.append(enabled_shared_commands[0])
        return shared_enabled_commands

    def _is_absorbing_state(self):
        for cur_elem in self._current_elements:
            if cur_elem.transitions:
                return False

            for command in cur_elem.commands:
                updates = self._command_to_prob_updates_code[command][1]
                for update in updates:
                    for lhs, rhs in update:
                        if rhs:
                            return False

        for module in self._depm.shared_modules:
            shared_commands_to_check: list[Command] = []
            for shared_command in module.commands:
                if set(shared_command.cf_equality_elements).issubset(self._current_elements) \
                    and set(shared_command.cf_inequality_elements).isdisjoint(self._current_elements):
                    shared_commands_to_check.append(shared_command.command)

        return True

