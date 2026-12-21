from core.model.control_flow_transition import ControlFlowTransition, TransitionTarget
from core.model.depm import DEPM
from core.model.element import Element, Command
from core.model.failure_formula import FailureFormula
from core.model.process import Process
from core.model.shared_module import SharedModule, SharedCommand
from core.model.variable import NumericalVariable, TextualVariable, Variable


class DEPMReader:
    def __init__(self):
        self.__depm: DEPM = DEPM()

    def read(self, data: dict) -> DEPM:
        if not isinstance(data, dict):
            raise TypeError("Expected dict")
        try:
            depm_dict = data["model"]
        except KeyError:
            raise ValueError("Missing 'model'")

        return self.__read_depm(depm_dict)

    def __read_depm(self, depm_dict: dict) -> DEPM:
        try:
            processes_dict = depm_dict["processes"]
            shared_modules_dict = depm_dict["shared_modules"]
            failure_formulas_dict = depm_dict["failure_formulas"]
        except KeyError:
            raise ValueError("Missing 'processes'")

        for process_dict in processes_dict:
            self.__read_process(process_dict)
        for failure_formula_dict in failure_formulas_dict:
            self.__depm.add_failure_formula(self.__read_failure_formula(failure_formula_dict))
        for shared_module_dict in shared_modules_dict:
            self.__depm.add_shared_module(self.__read_shared_module(shared_module_dict))
        return self.__depm

    def __read_failure_formula(self, failure_formula_dict: dict) -> FailureFormula:
        try:
            name = failure_formula_dict["name"]
            formula = failure_formula_dict["formula"]
        except KeyError:
            raise ValueError("Missing key in 'failure_formula'")

        failure_formula = FailureFormula(name)
        failure_formula.formula = formula
        return failure_formula

    def __read_shared_module(self, shared_module_dict: dict) -> SharedModule:
        try:
            variables_dict = shared_module_dict["variables"]
            commands = shared_module_dict["commands"]
        except KeyError:
            raise ValueError("Missing key in 'shared'")

        shared_module = SharedModule()
        for command in commands:
            shared_command = SharedCommand()
            try:
                cf_equality_elements_dict = command["cf_equality"]
                cf_inequality_elements_dict = command["cf_inequality"]
                guard = command["guard"]
                prob_update = command["prob_update"]
                command = Command(guard, prob_update)
            except KeyError:
                raise ValueError("Missing key in 'commands'")

            def read_cf_elements(cf_elements_dict: dict) -> list[Element]:
                cf_elements: list[Element] = []
                for cf_element_name in cf_elements_dict:
                    cf_element = self.__depm.find_element_by_name(cf_element_name)
                    if not cf_element:
                        raise ValueError(f"Element {cf_element_name} not found")
                    cf_elements.append(cf_element)
                return cf_elements

            for cf_equality_element in read_cf_elements(cf_equality_elements_dict):
                shared_command.add_cf_equality_element(cf_equality_element)
            for cf_inequality_element in read_cf_elements(cf_inequality_elements_dict):
                shared_command.add_cf_inequality_element(cf_inequality_element)

            shared_command.command = command
            shared_module.add_command(shared_command)

        for variable_dict in variables_dict:
            shared_module.add_variable(self.__read_variable(variable_dict))

        return shared_module

    def __read_process(self, process_dict: dict) -> Process:
        try:
            name = process_dict["name"]
            init_elem_str = process_dict["init"]
            elements_dict = process_dict["elements"]
            variables_dict = process_dict["variables"]
            cf_transitions_dict = process_dict["cf_transitions"]
        except KeyError:
            raise ValueError("Missing key in 'processes'")

        process = self.__depm.new_process(name)

        for element_dict in elements_dict:
            process.add_element(self.__read_element(element_dict, process.id))
        for variable_dict in variables_dict:
            process.add_variable(self.__read_variable(variable_dict))
        for cf_transition_dict in cf_transitions_dict:
            self.__read_cf_transitions(cf_transition_dict)

        process.init_element = self.__depm.find_element_by_name(init_elem_str)
        return process

    def __read_element(self, element_dict: dict, process_id: int) -> Element:
        try:
            name = element_dict["name"]
            duration = element_dict["duration"]
            repetition_count = element_dict["repetition_count"]
            commands_dict = element_dict["commands"]
        except KeyError:
            raise ValueError("Missing key in 'element'")

        element = Element(name, process_id)
        element.duration = duration
        element.repetition_count = repetition_count
        for command_dict in commands_dict:
            try:
                guard = command_dict["guard"]
                prob_update = command_dict["prob_update"]
            except KeyError:
                raise ValueError("Missing key in 'commands'")
            command = Command(guard, prob_update)
            element.add_command(command)
        return element

    def __read_variable(self, variable_dict: dict) -> Variable:
        try:
            name = variable_dict["name"]
        except KeyError:
            raise ValueError("Missing key 'name' in 'variable'")

        if "upper" in variable_dict:
            try:
                upper = variable_dict["upper"]
                lower = variable_dict["lower"]
                init = variable_dict["init"]
            except KeyError:
                raise ValueError("Missing key in 'variable'")
            variable = NumericalVariable(name, upper, lower, init)
            return variable
        elif "value_options" in variable_dict:
            try:
                value_options = variable_dict["value_options"]
                init = variable_dict["init"]
            except KeyError:
                raise ValueError("Missing key in 'variable'")
            variable = TextualVariable(name, value_options, init)
            return variable
        else:
            raise ValueError("Missing key in 'variable'")

    def __read_cf_transitions(self, cf_transitions_dict: dict) -> None:
        try:
            source_name = cf_transitions_dict["source"]
            outgoing_transitions_dict = cf_transitions_dict["outgoing"]
        except KeyError:
            raise ValueError("Missing key in 'cf_transitions'")

        source_element = self.__depm.find_element_by_name(source_name)
        if not source_element:
            raise ValueError(f"Invalid source name {source_name}")

        for outgoing_transition_dict in outgoing_transitions_dict:
            try:
                guard = outgoing_transition_dict["guard"]
                prob_targets_dict = outgoing_transition_dict["prob_targets"]
            except KeyError:
                raise ValueError("Missing key in 'cf_transitions'")

            transition_targets = []
            for target_dict in prob_targets_dict:
                try:
                    target_name = target_dict["target"]
                    prob = target_dict["prob"]
                except KeyError:
                    raise ValueError("Missing key in 'prob_targets'")

                target_element = self.__depm.find_element_by_name(target_name)
                if not target_element:
                    raise ValueError(f"Invalid target name {target_name}")

                target = TransitionTarget(target_element, prob)
                transition_targets.append(target)

            transition = ControlFlowTransition(transition_targets, guard)
            source_element.add_transition(transition)
