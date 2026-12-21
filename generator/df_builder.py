import random
import itertools

from core.model.process import Process
from core.model.element import Element, Command
from core.model.variable import Variable, NumericalVariable, TextualVariable

from generator.builder_params import DFBuilderParams


class DFBuilder:
    def __init__(self, params: DFBuilderParams):
        self._params = params

    def build(self, process: Process) -> None:
        var_idx = 0
        for elem in process.elements:
            if not elem.transitions:
                command = Command('', '')
                elem.add_command(command)
                continue

            variable_count = self._params.var_count_per_elem.get()
            variables: list[Variable] = []
            for i in range(variable_count):
                name = f"P{process.id}D{var_idx}"
                var_idx += 1
                variable = self.__generate_variable(name)
                process.add_variable(variable)
                variables.append(variable)

            regions = self.__generate_regions(variables)
            active_regions, inactive_regions  = self.__select_active_regions(regions)
            for region in regions:
                guard = self.__region_to_guard(region)

                if region in active_regions:
                    prob_update = self.__generate_prob_update(region, variable_count)
                else:
                    prob_update = ""
                command = Command(guard, prob_update)
                elem.add_command(command)

    def __random_probs(self, num: int) -> list[float]:
        cuts = sorted(random.sample(range(1, 100), num - 1))
        parts = [b - a for a, b in zip([0] + cuts, cuts + [100])]
        return [p / 100 for p in parts]

    def __region_to_guard(self,
                          region: list[tuple[Variable, tuple[int, int] | str]]
                          ) -> str:
        constraints = []
        for var, value in region:
            if isinstance(var, NumericalVariable):
                lower, upper = value
                constraints.append(f"{var.name}>={lower}")
                constraints.append(f"{var.name}<{upper}")
            elif isinstance(var, TextualVariable):
                constraints.append(f"{var.name}={value}")
        return " & ".join(constraints)

    def __generate_variable(self, name: str) -> Variable:
        if random.random() < self._params.numerical_var_prob.get():
            upper = self._params.numerical_upper_range_val.get()
            lower = self._params.numerical_lower_range_val.get()
            dist_segm = int((upper - lower) / self._params.numerical_dist_segment_count.get())
            value = random.randint(lower + dist_segm, upper - dist_segm)
            variable = NumericalVariable(name, upper, lower, value)
        else:
            value_options_count = self._params.txt_val_option_count.get()
            value_options = []
            for j in range(value_options_count):
                value_options.append(f"V{j}")
            value = random.choice(value_options)
            variable = TextualVariable(name, value_options, value)
        return variable

    def __generate_regions(self,
                           variables: list[Variable]
                           ) -> list[list[tuple[Variable, tuple[int, int] | str]]]:
        partitions = []
        for variable in variables:
            if isinstance(variable, NumericalVariable):
                interval_count = self._params.numerical_interval_count.get()
                cuts = sorted(
                    random.randint(variable.lower + 1, variable.upper - 1) for _ in range(interval_count - 1)
                )
                points = [variable.lower] + cuts + [variable.upper]
                intervals = []
                for i in range(len(points) - 1):
                    lower = points[i]
                    upper = points[i + 1]
                    if i == len(points) - 2:
                        upper += 1
                    intervals.append((lower, upper))
                partitions.append([(variable, interval) for interval in intervals])
            elif isinstance(variable, TextualVariable):
                partitions.append([(variable, val) for val in list(variable.value_options)])
        return list(itertools.product(*partitions))

    def __select_active_regions(self,
                                regions: list[list[tuple[Variable, tuple[int, int] | str]]]
                                ) -> tuple[list[list[tuple[Variable, tuple[int, int] | str]]],
                                                list[list[tuple[Variable, tuple[int, int] | str]]]]:
        active_regions = []
        inactive_regions = []
        for r in regions:
            if random.random() <= self._params.active_region_prob.get():
                active_regions.append(r)
            else:
                inactive_regions.append(r)
        if not active_regions:
            active_regions.append(random.choice(regions))

        return active_regions, inactive_regions

    def __generate_numerical_statement(self,
                                       var: NumericalVariable,
                                       delta: int
                                       ) -> str:
        if random.random() < 0.01:
            statement = f"({var.name}'={random.randint(var.lower, var.upper)})"
            return statement

        if delta < 0:
            statement = f"({var.name}'=max({var.name}-{abs(delta)}, {var.lower}))"
        else:
            statement = f"({var.name}'=min({var.name}+{delta}, {var.upper}))"
        return statement

    def __generate_textual_statement(self, var: TextualVariable, value: str) -> str:
        return f"({var.name}'={value})"

    def __generate_statements(self,
                              region: list[tuple[Variable, tuple[int, int] | str]],
                              probs_count: int
                              ) -> list[list[str]]:
        statements: list[list[str]] = []
        for var, value in region:
            statements.append([])

            if isinstance(var, NumericalVariable):
                deltas = []
                for i in range(probs_count):
                    delta = self._params.numerical_delta.get()
                    if i % 2 == 1:
                        delta *= -1
                    deltas.append(delta)
            elif isinstance(var, TextualVariable):
                vals = random.sample(var.value_options, probs_count)
            for j in range(probs_count):
                #if random.random() < 0.1:
                #    statements[-1].append("")
                #    continue
                if isinstance(var, NumericalVariable):
                    statement = self.__generate_numerical_statement(var, deltas[j])
                elif isinstance(var, TextualVariable):
                    statement = self.__generate_textual_statement(var, vals[j])
                else:
                    raise TypeError
                statements[-1].append(statement)
        return statements

    def __generate_prob_update(self,
                               region: list[tuple[Variable, tuple[int, int] | str]],
                               variables_count: int
                               ) -> str:
        txt_value_options_counts = []
        for var, value in region:
            if isinstance(var, TextualVariable):
                txt_value_options_counts.append(len(var.value_options))
        min_txt_value_options_count = 3
        if len(txt_value_options_counts):
            min_txt_value_options_count = min(txt_value_options_counts)
        probs_count = self._params.prob_update_count_per_region.get()

        statements: list[list[str]] = self.__generate_statements(region, probs_count)
        probs = self.__random_probs(probs_count)

        updates = []
        for i in range(probs_count):
            statements_per_prob = [statements[j][i] for j in range(variables_count) if statements[j][i]]
            if statements_per_prob.count("") == len(statements_per_prob):
                update = "true"
            else:
                update = ' & '.join(statements_per_prob)

            updates.append(f"{probs[i]}: {update}")
        prob_update = ' + '.join(updates)

        return prob_update
