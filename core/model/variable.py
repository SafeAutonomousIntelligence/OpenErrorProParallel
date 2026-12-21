from abc import ABC, abstractmethod


class Variable(ABC):
    def __init__(self, name: str, value: str | int):
        self._name: str = name
        self._value: str | int = value #TODO: rename to domain

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, name):
        self._name = name

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, value):
        self._value = value

    @abstractmethod
    def to_dict(self) -> dict:
        pass


class NumericalVariable(Variable):
    def __init__(self, name: str, upper: int | str, lower: int | str, value: int | str):
        super().__init__(name, value)

        self.__upper: int | str = upper
        self.__lower: int | str = lower

    @property
    def upper(self):
        return self.__upper

    @upper.setter
    def upper(self, upper: int | str):
        self.__upper = upper

    @property
    def lower(self):
        return self.__lower

    @lower.setter
    def lower(self, lower: int | str):
        self.__lower = lower

    def to_dict(self) -> dict:
        return {
            "name": self._name,
            "init": self._value,
            "upper": self.__upper,
            "lower": self.__lower
        }


class TextualVariable(Variable):
    def __init__(self, name: str, value_options: list, value: str):
        super().__init__(name, value)
        self.__value_options: list = value_options

    @property
    def value_options(self):
        return self.__value_options

    def to_dict(self) -> dict:
        return {
            "name": self._name,
            "init": self._value,
            "value_options": self.__value_options
        }
