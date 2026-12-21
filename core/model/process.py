from core.model.element import Element
from core.model.failure_formula import FailureFormula
from core.model.variable import NumericalVariable, TextualVariable, Variable

from functools import singledispatchmethod


class Process(object):
    def __init__(self, name: str, pid: int):
        self.__name = name
        self.__elements: list[Element] = []
        self.__variables: list = []
        self.__init_element: Element | None = None
        self.__data_flow_edges: list = []
        self.__id : int = pid

    @property
    def id(self):
        return self.__id

    @property
    def name(self):
        return self.__name

    @property
    def init_element(self):
        return self.__init_element

    @init_element.setter
    def init_element(self, init_element: Element):
        self.__init_element = init_element

    def add_element(self, element: Element):
        self.__elements.append(element)

    def add_variable(self, variable: Variable):
        self.__variables.append(variable)

    @singledispatchmethod
    def add_data_flow_edge(self, source, target):
        raise NotImplementedError(f"No implementation for types {type(source)} and {type(target)}")

    @add_data_flow_edge.register
    def _(self, source: Element, target: Variable):
        self.__data_flow_edges.append([source, target])

    @add_data_flow_edge.register
    def _(self, source: Variable, target: Element):
        self.__data_flow_edges.append([source, target])

    @property
    def elements(self) -> list[Element]:
        return self.__elements

    @property
    def variables(self):
        return self.__variables

    def to_dict(self) -> dict:
        return {
            "name": self.__name,
            "init": self.init_element.name,
            "elements": [elem.to_dict() for elem in self.__elements],
            "variables": [var.to_dict() for var in self.__variables],
            "cf_transitions": [
                {
                    "source": elem.name,
                    "outgoing": [t.to_dict() for t in elem.transitions]
                }
                for elem in self.__elements
            ]
        }