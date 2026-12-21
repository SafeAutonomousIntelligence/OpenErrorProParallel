import math
import json
from core.depm_reader import DEPMReader
from core.model.depm import DEPM
from core.model.element import Command
from core.model.variable import Variable, TextualVariable, NumericalVariable
from core.model.process import Process

from types import CodeType


class PropertyEvaluator:
    ALLOWED = {
        "pow": pow,
        "mod": lambda a, b: a % b,
        "max": max,
        "min": min
    }
    #TODO: add more allowed
    @staticmethod
    def apply(predicate: CodeType, vars: dict[str, str | int]) -> bool:
        satisfied = eval(predicate, PropertyEvaluator.ALLOWED, vars)
        return satisfied
