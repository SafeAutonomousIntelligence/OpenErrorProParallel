class FailureFormula:
    def __init__(self, name):
        self.__name: str = name
        self.__formula: str = ""

    @property
    def name(self):
        return self.__name

    @property
    def formula(self):
        return self.__formula

    @formula.setter
    def formula(self, formula):
        self.__formula = formula

    def to_dict(self) -> dict:
        return {
            "name": self.__name,
            "formula": self.__formula
        }