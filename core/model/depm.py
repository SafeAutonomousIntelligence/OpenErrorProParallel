from core.model.failure_formula import FailureFormula
from core.model.process import Process
from core.model.variable import Variable, TextualVariable
from core.model.shared_module import SharedModule
from core.model.element import Element


class DEPM:
    def __init__(self):
        self.__failure_formulas: list = []
        self.__id_to_process: dict[int, Process] = {}
        self.__next_process_id: int = 0
        self.__shared_modules: list[SharedModule] = []

    @property
    def shared_modules(self) -> list[SharedModule]:
        return self.__shared_modules

    def add_shared_module(self, shared_module: SharedModule):
        self.__shared_modules.append(shared_module)

    @property
    def variables(self) -> list[Variable]:
        processes_variables = [variable for process in self.processes for variable in process.variables]
        shared_variables = [module.variables[0] for module in self.__shared_modules]

        return processes_variables + shared_variables

    @property
    def processes(self) -> list[Process]:
        return list(self.__id_to_process.values())

    def new_process(self, name: str) -> Process:
        process = Process(name, self.__next_process_id)
        self.__id_to_process[self.__next_process_id] = process
        self.__next_process_id += 1
        return process

    def find_process_by_id(self, pid: int) -> Process | None:
        return self.__id_to_process.get(pid)

    def find_element_by_name(self, name: str) -> Element | None:
        return next((elem for proc in self.__id_to_process.values() for elem in proc.elements if elem.name == name), None)

    @property
    def elements(self) -> list[Element]:
        return [element for process in self.__id_to_process.values() for element in process.elements]

    def add_failure_formula(self, failure_formula: FailureFormula):
        self.__failure_formulas.append(failure_formula)

    @property
    def failure_formulas(self):
        return self.__failure_formulas

    @property
    def textual_value_options(self) -> list[str]:
        options = set()
        for variable in self.variables:
            if isinstance(variable, TextualVariable):
                for option in variable.value_options:
                    options.add(option)
        return list(options)

    def to_dict(self) -> dict:
        return {
            "processes": [proc.to_dict() for proc in self.__id_to_process.values()],
            "shared_modules": [mod.to_dict() for mod in self.__shared_modules],
            "failure_formulas": [f.to_dict() for f in self.__failure_formulas],
        }