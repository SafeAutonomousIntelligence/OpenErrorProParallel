import math
import json
from core.depm_reader import DEPMReader
from core.model.depm import DEPM
from core.model.element import Command
from core.model.variable import Variable, TextualVariable, NumericalVariable
from core.model.process import Process

from types import CodeType


class GuardEvaluator:
    ALLOWED = {
        "pow": pow,
        "mod": lambda a, b: a % b,
        "max": max,
        "min": min
    }
    #TODO: add more allowed
    @staticmethod
    def satisfied(guard: CodeType | None, vars: dict[str, str | int]) -> bool:
        if not guard:
            return True

        #vars = {}
        #for variable in variables:
        #    if isinstance(variable, NumericalVariable) and isinstance(variable.value, str):
        #        vars[variable.name] = eval(variable.value, GuardEvaluator.ALLOWED, {})
        #    else:
        #        vars[variable.name] = variable.value
        return eval(guard, GuardEvaluator.ALLOWED, vars)


if __name__ == "__main__":
    try:
        with open("model.json", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        ...
    except json.JSONDecodeError as e:
        print(f"Invalid JSON: {e}")

    depm_reader = DEPMReader()
    depm = depm_reader.read(data)
    guard_evaluator = GuardEvaluator.eval_guard(depm.processes[1].elements[3].commands, depm.variables)
