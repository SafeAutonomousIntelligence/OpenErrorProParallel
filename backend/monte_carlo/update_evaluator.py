import math
import random
import json
from types import CodeType

from core.depm_reader import DEPMReader
from core.model.depm import DEPM
from core.model.element import Command
from core.model.variable import Variable, TextualVariable, NumericalVariable
from core.model.process import Process


class UpdateEvaluator:
    ALLOWED = {
        "pow": pow,
        "mod": lambda a, b: a % b,
        "max": max,
        "min": min
    }
    # TODO: add more allowed

    @staticmethod
    def apply(
            statements: list[tuple[str, CodeType | None]],
            vars: dict[str, str | int]
            ) -> list[tuple[str, str | int]]:
        updated_vars = []
        for lhs, rhs in statements:
            if not rhs:
                continue

            new_value = eval(rhs, UpdateEvaluator.ALLOWED, vars)
            if new_value != rhs:
                updated_vars.append((lhs, new_value))
        return updated_vars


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

    vars = {variable.name: variable.value for variable in depm.variables}
    for variable in depm.variables:
        if isinstance(variable, NumericalVariable) and isinstance(variable.value, str):
            vars[variable.name] = eval(variable.value, UpdateEvaluator.ALLOWED, {})
    new_vars = vars.copy()
    UpdateEvaluator.apply(depm.processes[0].elements[0].commands[0], vars, new_vars, depm.textual_value_options)
