from core.model.variable import NumericalVariable, TextualVariable, Variable
from core.model.element import Element, Command

from typing import List


class SharedCommand:
    def __init__(self):
        self.__cf_equality: list[Element] = []
        self.__cf_inequality: list[Element] = []
        self.__command: Command | None = None

    @property
    def cf_equality_elements(self):
        return self.__cf_equality

    def add_cf_equality_element(self, element: Element):
        self.__cf_equality.append(element)

    @property
    def cf_inequality_elements(self):
        return self.__cf_inequality

    def add_cf_inequality_element(self, element: Element):
        self.__cf_inequality.append(element)

    @property
    def command(self):
        return self.__command

    @command.setter
    def command(self, command: Command):
        self.__command = command

    def to_dict(self) -> dict:
        return {
            "cf_equality": [elem.name for elem in self.__cf_equality],
            "cf_inequality": [elem.name for elem in self.__cf_inequality],
        } | self.__command.to_dict()

class SharedModule:
    def __init__(self):
        self.__variables: list = []
        self.__commands: list[SharedCommand] = []

    @property
    def variables(self):
        return self.__variables

    def add_variable(self, variable: Variable):
        self.__variables.append(variable)

    @property
    def commands(self) -> List[SharedCommand]:
        return self.__commands

    def add_command(self, command: SharedCommand):
        self.__commands.append(command)

    def to_dict(self) -> dict:
        return {
            "variables": [var.to_dict() for var in self.__variables],
            "commands": [c.to_dict() for c in self.__commands]
        }
