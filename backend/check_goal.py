import enum
from dataclasses import dataclass

from core.model.failure_formula import FailureFormula


class Metric(enum.Enum):
    """Which reliability metrics to compute for a failure state."""

    PROBABILITY = "probability"
    MTTF = "mttf"

    @property
    def needs_probability(self) -> bool:
        return self is Metric.PROBABILITY

    @property
    def needs_mttf(self) -> bool:
        return self is Metric.MTTF


@dataclass(frozen=True)
class CheckGoal:
    failure: FailureFormula
    metric: Metric = Metric.PROBABILITY

    @classmethod
    def for_all(
        cls,
        failures: list[FailureFormula],
        metric: Metric = Metric.PROBABILITY,
    ) -> list["CheckGoal"]:
        if not failures:
            raise ValueError("failures must not be empty.")
        return [cls(f, metric) for f in failures]

    @property
    def needs_probability(self) -> bool:
        """True when this goal requires a probability computation."""
        return self.metric.needs_probability

    @property
    def needs_mttf(self) -> bool:
        """True when this goal requires an MTTF computation."""
        return self.metric.needs_mttf