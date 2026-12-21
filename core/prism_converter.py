from itertools import product

from core.model.depm import DEPM
from core.model.failure_formula import FailureFormula
from core.model.process import Process
from core.model.variable import Variable, TextualVariable, NumericalVariable
from core.model.control_flow_transition import ControlFlowTransition, TransitionTarget
from core.model.shared_module import SharedModule
from core.model.element import Element, Command

import re


class PrismConverter:
    def __init__(self, depm: DEPM):
        self.__depm = depm
        self.__process_to_id: dict[Process, int] = {}
        self.__txt_value_options_count: int = 0
        self.__txt_value_to_id: dict[str, int] = {}

        self.__elem_to_prism_id: dict[Element, int] = {}

        self.__elem_to_duration_var_name: dict[Element, str] = {}
        self.__elem_to_elapsed_time_var_name: dict[Element, str] = {}

        self.__elem_to_repetition_count_var_name: dict[Element, str] = {}
        self.__elem_to_repetitions_done_var_name: dict[Element, str] = {}

    def to_prism(self) -> str:
        prism_str: str = "dtmc\n"

        prism_str += '\n'

        textual_value_options_str = self.__write_textual_value_options()
        if textual_value_options_str:
            prism_str += f'{textual_value_options_str}\n'

        const_repetition_counts_str = self.__write_const_repetition_counts()
        if const_repetition_counts_str:
            prism_str += f'{const_repetition_counts_str}\n'

        const_durations_str = self.__write_const_durations()
        if const_durations_str:
            prism_str += f'{const_durations_str}\n'

        for i, process in enumerate(self.__depm.processes):
            self.__process_to_id[process] = i
            prism_str += self.__process_to_prism(process)
            if i != len(self.__depm.processes) - 1:
                prism_str += '\n'

        for i, shared_module in enumerate(self.__depm.shared_modules):
            prism_str += self.__shared_to_prism(shared_module, f"SharedDF{i}")

        time_rewards_str = self.__write_time_rewards()
        if time_rewards_str:
            prism_str += f'\n{time_rewards_str}\n'

        prism_str += self.__failure_formulas_to_prism(self.__depm.failure_formulas)

        return prism_str

    def __write_textual_value_options(self) -> str:
        prism_str = ''
        textual_value_options = self.__depm.textual_value_options
        for i, value_option in enumerate(textual_value_options):
            self.__txt_value_to_id[value_option] = i
            prism_str += f"const int {value_option}={i};\n"
        self.__txt_value_options_count = len(textual_value_options)
        return prism_str

    def __write_time_rewards(self) -> str:
        prism_str = ""

        prism_str += 'rewards "time"\n\n'
        for proc in self.__depm.processes:
            for elem in proc.elements:
                prism_str += f"\tcf{self.__process_to_id[proc]}={self.__elem_to_prism_id[elem]}:1;\n"
        prism_str += "\nendrewards"

        return prism_str

    def __write_const_repetition_counts(self) -> str:
        prism_str = ""
        for process in self.__depm.processes:
            for elem in process.elements:
                if elem.repetition_count > 1:
                    const_var_name = f"repetitionCount{elem.name}"
                    prism_str += f"const int {const_var_name} = {elem.repetition_count};\n"
                    self.__elem_to_repetition_count_var_name[elem] = const_var_name
        return prism_str

    def __write_const_durations(self) -> str:
        prism_str = ""
        for process in self.__depm.processes:
            for elem in process.elements:
                if elem.duration > 1:
                    const_var_name = f"duration{elem.name}"
                    prism_str += f"const int {const_var_name} = {elem.duration};\n"
                    self.__elem_to_duration_var_name[elem] = const_var_name
        return prism_str

    def __process_to_prism(self, process: Process) -> str:
        prism_str: str = ""

        for i, element in enumerate(process.elements):
            self.__elem_to_prism_id[element] = i
            prism_str += f"const int {element.name}={i};\n"
        if process.elements:
            prism_str += '\n'

        cf_variable_str = f"cf{self.__process_to_id[process]}"
        prism_str += f"module {process.name}CF\n\n"
        prism_str += f"\t{cf_variable_str} : [0..{len(process.elements) - 1}] init {process.init_element.name};\n\n"

        for elem in process.elements:
            if elem.duration < 2:
                continue
            elapsed_time_var_name = f"elapsed{elem.name}"
            self.__elem_to_elapsed_time_var_name[elem] = elapsed_time_var_name
            prism_str += f"\t{elapsed_time_var_name} : [1..{elem.duration}] init 1;\n"
        if self.__elem_to_elapsed_time_var_name:
            prism_str += '\n'

        for elem in process.elements:
            if elem.repetition_count < 2:
                continue
            repetitions_done_var_name = f"repetitionsDone{elem.name}"
            self.__elem_to_repetitions_done_var_name[elem] = repetitions_done_var_name
            prism_str += f"\t{repetitions_done_var_name} : [1..{elem.repetition_count}] init 1;\n"
        if self.__elem_to_repetitions_done_var_name:
            prism_str += '\n'

        for elem in process.elements:
            commands_str: list[tuple[str, list[str]]] = []
            for transition in elem.transitions:
                guard = transition.guard
                if guard:
                    guard = ' & ' + guard
                guard = f"{cf_variable_str}={elem.name}{guard}"

                prob_target_str = []
                for target in transition.targets:
                    update_str = f"{target.prob}: ({cf_variable_str}'={target.target.name})"
                    prob_target_str.append(update_str)

                commands_str.append((guard, prob_target_str))
            if not elem.transitions:
                guard = f"{cf_variable_str}={elem.name}"
                prob_target_str = ['']
                commands_str.append((guard, prob_target_str))

            if elem.duration > 1:
                elapsed_time_var_name = self.__elem_to_elapsed_time_var_name[elem]
                duration_var_name = self.__elem_to_duration_var_name[elem]
                less_than_duration_guard = f"{elapsed_time_var_name}<{duration_var_name}"
                equal_duration_guard = f"{elapsed_time_var_name}={duration_var_name}"
                inc_duration_update = f"({elapsed_time_var_name}'={elapsed_time_var_name}+1)"
                reset_duration_update = f"({elapsed_time_var_name}'=1)"

            if elem.repetition_count > 1:
                repetition_count_var_name = self.__elem_to_repetition_count_var_name[elem]
                repetitions_done_var_name = self.__elem_to_repetitions_done_var_name[elem]
                less_than_repetition_guard = f"{repetitions_done_var_name}<{repetition_count_var_name}"
                equal_repetition_guard = f"{repetitions_done_var_name}={repetition_count_var_name}"
                inc_repetition_update = f"({repetitions_done_var_name}'={repetitions_done_var_name}+1)"
                reset_repetition_update = f"({repetitions_done_var_name}'=1)"

            for guard, prob_updates in commands_str:
                if elem.duration > 1 and elem.repetition_count > 1:

                    prism_str += f"\t[sync] {guard} & {equal_duration_guard} & {equal_repetition_guard} -> "
                    prob_targets_str = []
                    for prob_update in prob_updates:
                        if prob_update:
                            prob_update += ' & '
                        prob_targets_str.append(f"{prob_update}{reset_duration_update} & {reset_repetition_update}")
                    prism_str += ' + '.join(prob_targets_str)
                    prism_str += ";\n"

                    prism_str += f"\t[sync] {guard} & {equal_duration_guard} & {less_than_repetition_guard} -> "
                    prism_str += f"1.0: ({cf_variable_str}'={elem.name}) & {reset_duration_update} & {inc_repetition_update};\n"

                    prism_str += f"\t[sync] {guard} & {less_than_duration_guard} -> "
                    prism_str += f"1.0: ({cf_variable_str}'={elem.name}) & {inc_duration_update};\n"

                elif elem.duration > 1:

                    prism_str += f"\t[sync] {guard} & {less_than_duration_guard} -> "
                    prism_str += f"1.0: ({cf_variable_str}'={elem.name}) & {inc_duration_update};\n"

                    prism_str += f"\t[sync] {guard} & {equal_duration_guard} -> "
                    prob_targets_str = []
                    for prob_update in prob_updates:
                        if prob_update:
                            prob_update += ' & '
                        prob_targets_str.append(f"{prob_update}{reset_duration_update}")
                    prism_str += ' + '.join(prob_targets_str)
                    prism_str += ";\n"

                elif elem.repetition_count > 1:

                    prism_str += f"\t[sync] {guard} & {less_than_repetition_guard} -> "
                    prism_str += f"1.0: ({cf_variable_str}'={elem.name}) & {inc_repetition_update};\n"

                    prism_str += f"\t[sync] {guard} & {equal_repetition_guard} -> "
                    prob_targets_str = []
                    for prob_update in prob_updates:
                        if prob_update:
                            prob_update += ' & '
                        prob_targets_str.append(f"{prob_update}{reset_repetition_update}")
                    prism_str += ' + '.join(prob_targets_str)
                    prism_str += ";\n"

                else:

                    prism_str += f"\t[sync] {guard} -> "
                    prob_targets_str = []
                    for prob_update in prob_updates:
                        if not prob_update:
                            prob_update = 'true'
                        prob_targets_str.append(f"{prob_update}")
                    prism_str += ' + '.join(prob_targets_str)
                    prism_str += ";\n"
                prism_str += '\n'

        prism_str += "endmodule\n"

        prism_str += f"\nmodule {process.name}DF\n\n"
        for variable in process.variables:
            prism_str += f"\t{variable.name} : "
            if isinstance(variable, TextualVariable):
                prism_str += f"[0..{self.__txt_value_options_count - 1}] init {variable.value};\n"
            elif isinstance(variable, NumericalVariable):
                prism_str += f"[{variable.lower}..{variable.upper}] init {variable.value};\n"

        prism_str += "\n"
        for element in process.elements:
            if element.duration < 2:
                duration_guards = ['']
                duration_updates = ['']
            else:
                elapsed_time_var_name = self.__elem_to_elapsed_time_var_name[element]
                duration_var_name = self.__elem_to_duration_var_name[element]
                duration_guards = [
                    f"{elapsed_time_var_name}={duration_var_name}",
                    f"{elapsed_time_var_name}<{duration_var_name}"
                ]
                duration_updates = [
                    "",
                    "true"
                ]
            for command in element.commands:
                for i in range(len(duration_guards)):
                    guard = command.guard
                    if guard:
                        guard = ' & ' + guard
                    if duration_guards[i]:
                        guard += f" & {duration_guards[i]}"
                    prism_str += f"\t[sync] {cf_variable_str}={element.name}{guard} -> "

                    prob_update = command.prob_update
                    if not prob_update:
                        prob_update = 'true'
                    elif duration_updates[i] and len(duration_updates) > 1:
                        prob_update = duration_updates[i]

                    prism_str += prob_update
                    prism_str += ";\n"

            prism_str += "\n"
        prism_str += "endmodule\n"

        return prism_str

    def __shared_to_prism(self, shared_module: SharedModule, name: str) -> str:
#TODO: write const variables before sharedDF module
        prism_str: str = ""
        shared_variables = shared_module.variables

        all_value_options = set()
        for variable in shared_variables:
            if isinstance(variable, TextualVariable):
                for value_option in variable.value_options:
                    all_value_options.add(value_option)

        # for i, value_option in enumerate(all_value_options):
        #    prism_str += f"const int {value_option}={i};\n"

        prism_str += f"\nmodule {name}\n\n"
        for variable in shared_variables:
            prism_str += f"\t{variable.name} : "
            if isinstance(variable, TextualVariable):
                prism_str += f"[0..{self.__txt_value_options_count - 1}] init {variable.value};\n"
            elif isinstance(variable, NumericalVariable):
                prism_str += f"[{variable.lower}..{variable.upper}] init {variable.value};\n"

        prism_str += "\n"
        for command in shared_module.commands:
            first_elem = True
            cf_elements_str = ""
            for cf_equality_elem in command.cf_equality_elements:
                if not first_elem:
                    cf_elements_str += " & "
                first_elem = False

                process_id = cf_equality_elem.process_id
                elem_name = cf_equality_elem.name
                cf_elements_str += f"cf{process_id}={elem_name}"

            for cf_inequality_elem in command.cf_inequality_elements:
                if not first_elem:
                    cf_elements_str += " & "
                first_elem = False

                process_id = cf_inequality_elem.process_id
                elem_name = cf_inequality_elem.name
                cf_elements_str += f"cf{process_id}!={elem_name}"

            target_combination = []
            duration_guards_per_elem = []
            for cf_equality_elem in command.cf_equality_elements:
                if cf_equality_elem.duration < 2:
                    continue
                elapsed_time_var_name = self.__elem_to_elapsed_time_var_name[cf_equality_elem]
                duration_var_name = self.__elem_to_duration_var_name[cf_equality_elem]
                duration_guards = [
                    f"{elapsed_time_var_name}={duration_var_name}",
                    f"{elapsed_time_var_name}<{duration_var_name}"
                ]
                duration_guards_per_elem.append(duration_guards)

                target_combination.append(f"{elapsed_time_var_name}={duration_var_name}")
            target_combination = set(target_combination)

            duration_guard_combinations = list(product(*duration_guards_per_elem))
            for combination in duration_guard_combinations:
                guard = command.command.guard
                if guard:
                    guard = " & " + guard
                duration_guard_str = ' & '.join(combination)
                if duration_guard_str:
                    guard += " & " + duration_guard_str

                if target_combination == set(combination):
                    prob_update = command.command.prob_update
                    if not prob_update:
                        prob_update = "true"
                else:
                    prob_update = "true"

                prism_str += f"\t[sync] {cf_elements_str}{guard} -> {prob_update};\n"
        prism_str += "\nendmodule\n"

        return prism_str

    def __failure_formulas_to_prism(self, failure_formulas: list[FailureFormula]) -> str:
        pattern = re.compile(
            r"([=!<>])\s*(" + "|".join(map(re.escape, self.__txt_value_to_id)) + r")\b"
        )
        prism_str: str = ""
        prism_str += '\n'
        for formula in failure_formulas:
            adjusted_formula = formula.formula
            if self.__txt_value_to_id:
                adjusted_formula = pattern.sub(
                    lambda m: f"{m.group(1)}{self.__txt_value_to_id[m.group(2)]}",
                    formula.formula
                )
            prism_str += f'label "{formula.name}" = {adjusted_formula};\n'
        return prism_str