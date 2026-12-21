from pathlib import Path

import yaml

from generator.builder_params import (CFBuilderParams,
                                      DFBuilderParams,
                                      SharedDFBuilderParams,
                                      DEPMBuilderParams,
                                      FailureBuilderParams)
from generator.param import Param

_CONFIG_DIR = Path(__file__).parent / "configs"


class GeneratorConfig:
    def __init__(self):
        self.cf = CFBuilderParams()
        self.depm = DEPMBuilderParams()
        self.failure = FailureBuilderParams()
        self.df = DFBuilderParams()
        self.shared_df = SharedDFBuilderParams()

    def to_dict(self) -> dict:
        return {k: v.to_dict() for k, v in self.__dict__.items()}

    @classmethod
    def from_dict(cls, d: dict) -> "GeneratorConfig":
        config = cls()
        config.cf = CFBuilderParams.from_dict(d["cf"])
        config.depm = DEPMBuilderParams.from_dict(d["depm"])
        config.failure = FailureBuilderParams.from_dict(d["failure"])
        config.df = DFBuilderParams.from_dict(d["df"])
        config.shared_df = SharedDFBuilderParams.from_dict(d["shared_df"])
        return config

    def save(self, path: str):
        with open(path, "w") as f:
            yaml.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load(cls, path: str | Path) -> "GeneratorConfig":
        with open(path) as f:
            return cls.from_dict(yaml.safe_load(f))

    @classmethod
    def default(cls) -> "GeneratorConfig":
        return cls.load(_CONFIG_DIR / "default.yaml")

    @classmethod
    def probability(cls) -> "GeneratorConfig":
        config = cls.default()
        config.cf.absorbing_elem_count = Param.from_value(1)
        return config

    @classmethod
    def mttf(cls) -> "GeneratorConfig":
        config = cls.default()
        config.cf.absorbing_elem_count = Param.from_value(0)
        return config
