import random
from itertools import product

from core.model.process import Process
from core.model.element import Element, Command
from core.model.shared_module import SharedModule, SharedCommand
from core.model.variable import NumericalVariable

from generator.builder_params import SharedDFBuilderParams


class SharedDFBuilder:
    def __init__(self, params: SharedDFBuilderParams):
        self._params = params

    def build(self, processes: list[Process]) -> list[SharedModule]:
        shared_modules: list[SharedModule] = []
        min_elems = min([len(process.elements) for process in processes])
        shared_modules_count = self._params.shared_module_count.get()

        shared_df_elems_per_process: list[list[Element]] = []
        for process in processes:
            available = [elem for elem in process.elements if elem.transitions]
            shared_df_elems_per_process.append(random.sample(available, shared_modules_count))

        shared_modules_elems: list[list[Element]] = list(map(list, zip(*shared_df_elems_per_process)))
        for i in range(len(shared_modules_elems)):
            # elems_count = random.randint(2, min(len(shared_modules_elems[i]), 2))
            elem_count = self._params.elem_count_per_shared_module.get()
            shared_modules_elems[i] = random.sample(shared_modules_elems[i], elem_count)

        for i, module_elems in enumerate(shared_modules_elems):
            combinations = []
            for mask in product([True, False], repeat=len(module_elems)):
                equal = []
                not_equal = []

                for item, is_equal in zip(module_elems, mask):
                    if is_equal:
                        equal.append(item)
                    else:
                        not_equal.append(item)

                combinations.append((equal, not_equal))

            active_combinations = []
            inactive_combinations = []
            for (equal, not_equal) in combinations:
                if random.random() < self._params.active_combination_prob.get() and equal:
                    active_combinations.append((equal, not_equal))
                else:
                    inactive_combinations.append((equal, not_equal))
            if not active_combinations:
                available = [c for c in combinations if c[0]]
                combination = random.choice(available)
                active_combinations.append(combination)
                inactive_combinations.remove(combination)

            upper = self._params.numerical_upper_range_val.get()
            lower = self._params.numerical_lower_range_val.get()
            dist_segm = int((upper - lower) / self._params.numerical_dist_segment_count.get())
            value = random.randint(lower + dist_segm, upper - dist_segm)
            variable = NumericalVariable(f"ShV{i}", upper, lower, value)

            module = SharedModule()
            module.add_variable(variable)

            for equal, not_equal in active_combinations:
                interval_count = self._params.numerical_interval_count.get()
                if interval_count == 1:
                    partitions = [(variable, (variable.lower, variable.upper + 1))]
                else:
                    cuts = sorted(
                        random.randint(variable.lower + 1, variable.upper - 1) for _ in range(interval_count - 1)
                    )
                    points = [variable.lower] + cuts + [variable.upper]
                    intervals = []
                    for j in range(len(points) - 1):
                        lower = points[j]
                        upper = points[j + 1]
                        if j == len(points) - 2:
                            upper += 1
                        intervals.append((lower, upper))
                    partitions = [(variable, interval) for interval in intervals]

                for var, (lower, upper) in partitions:
                    guard = f"{var.name}>={lower} & {var.name}<{upper}"

                    prob_count = self._params.prob_update_count_per_region.get()
                    probs = self.__random_probs(prob_count)

                    updates: list[str] = []
                    for j in range(prob_count):
                        delta = self._params.numerical_delta.get()
                        if j % 2 == 1:
                            delta *= -1
                        if delta < 0:
                            statement = f"({var.name}'=max({var.name}-{abs(delta)}, {var.lower}))"
                        else:
                            statement = f"({var.name}'=min({var.name}+{delta}, {var.upper}))"
                        updates.append(f"{probs[j]}: {statement}")

                    prob_update = ' + '.join(updates)

                    command = Command(guard, prob_update)
                    shared_command = SharedCommand()
                    shared_command.command = command
                    for elem in equal:
                        shared_command.add_cf_equality_element(elem)
                    for elem in not_equal:
                        shared_command.add_cf_inequality_element(elem)
                    module.add_command(shared_command)

            for (equal, not_equal) in inactive_combinations:
                command = Command("", "")
                shared_command = SharedCommand()
                shared_command.command = command
                for elem in equal:
                    shared_command.add_cf_equality_element(elem)
                for elem in not_equal:
                    shared_command.add_cf_inequality_element(elem)
                module.add_command(shared_command)

            shared_modules.append(module)

        return shared_modules

    def __random_probs(self, num: int) -> list[float]:
        cuts = sorted(random.sample(range(1, 100), num - 1))
        parts = [b - a for a, b in zip([0] + cuts, cuts + [100])]
        return [p / 100 for p in parts]
