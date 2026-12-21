from core.model.variable import Variable, NumericalVariable, TextualVariable
from core.model.failure_formula import FailureFormula

from generator.builder_params import FailureBuilderParams

import random


class FailureBuilder:
    def __init__(self, params: FailureBuilderParams):
        self._params = params

    def build(self, vars: list[Variable]) -> list[FailureFormula]:
        failures = []

        failure_count = self._params.failure_count.get()
        for i in range(failure_count):
            vars_count_in_failure = self._params.var_count_per_failure.get()
            failure_vars = random.sample(vars, vars_count_in_failure)
            failure = FailureFormula(f"F{i}")
            expressions = []
            for var in failure_vars:
                if isinstance(var, NumericalVariable):
                    operator = random.choice(["<", ">", '='])
                    if operator == "<":
                        value = random.randint(var.lower + 1, var.value)
                    elif operator == ">":
                        value = random.randint(var.value, var.upper - 1)
                    else:
                        value = random.randint(var.lower, var.upper)
                        if value == var.value:
                            value += 1
                    expression = f"{var.name}{operator}{value}"
                else:
                    operator = random.choice(["!=", "="])
                    value = random.choice(var.value_options)
                    expression = f"{var.name}{operator}{value}"
                expressions.append(expression)

            failure.formula = ' & '.join(expressions)
            failures.append(failure)

        return failures
