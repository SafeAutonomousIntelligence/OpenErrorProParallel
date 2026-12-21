import random

from core.model.depm import DEPM
from generator.cf_builder import CFBuilder
from generator.df_builder import DFBuilder
from generator.failure_builder import FailureBuilder
from generator.shared_df_builder import SharedDFBuilder
from generator.generator_config import GeneratorConfig


class DEPMBuilder:

    def __init__(self, generator_config: GeneratorConfig):
        self._depm_params = generator_config.depm
        self._cf_builder = CFBuilder(generator_config.cf)
        self._df_builder = DFBuilder(generator_config.df)
        self._shared_df_builder = SharedDFBuilder(generator_config.shared_df)
        self._failure_builder = FailureBuilder(generator_config.failure)

    def build(self) -> DEPM:
        depm = DEPM()

        process_count = self._depm_params.process_count.get()
        processes = []
        for i in range(process_count):
            processes.append(depm.new_process(f"P{i}"))

        for process in processes:
            self._cf_builder.build(process)
            self._df_builder.build(process)

        shared_modules = self._shared_df_builder.build(processes)
        for module in shared_modules:
            depm.add_shared_module(module)

        failures = self._failure_builder.build(depm.variables)
        for failure in failures:
            depm.add_failure_formula(failure)

        return depm
