from dataclasses import dataclass, field

from backend.check_goal import CheckGoal, Metric
from core.model.failure_formula import FailureFormula


class FailureResult:
    """Holds computed reliability metrics for a single failure state."""

    def __init__(
            self,
            goal: CheckGoal,
            converged: bool | None = None,
            iterations: int | None = None,
            *,
            probability: float | None = None,
            mttf: float | None = None,
    ) -> None:
        if goal.needs_probability and probability is None:
            raise ValueError(
                f"Goal for {goal.failure.name!r} requested probability "
                "but no probability value was supplied."
            )
        if not goal.needs_probability and probability is not None:
            raise ValueError(
                f"Goal for {goal.failure.name!r} did not request probability "
                "but a probability value was supplied."
            )
        if goal.needs_mttf and mttf is None:
            raise ValueError(
                f"Goal for {goal.failure.name!r} requested MTTF "
                "but no mttf value was supplied."
            )
        if not goal.needs_mttf and mttf is not None:
            raise ValueError(
                f"Goal for {goal.failure.name!r} did not request MTTF "
                "but an mttf value was supplied."
            )

        self._goal = goal
        self._probability = probability
        self._mttf = mttf
        self._converged = converged
        self._iterations = iterations

    @property
    def iterations(self) -> int | None:
        return self._iterations

    @property
    def converged(self) -> bool | None:
        return self._converged

    @property
    def failure(self) -> FailureFormula:
        """Name of the failure state this result belongs to."""
        return self._goal.failure.name

    @property
    def goal(self) -> CheckGoal:
        """The :py:class:`CheckGoal` that produced this result."""
        return self._goal

    @property
    def probability(self) -> float:
        """Reachability / steady-state probability.

        Raises
        ------
        AttributeError
            If probability was not requested in the associated goal.
        """
        if self._probability is None:
            raise AttributeError(
                f"Probability was not requested for failure {self.failure.name!r}. "
                f"Goal metric is {self._goal.metric.value!r}."
            )
        return self._probability

    @property
    def mttf(self) -> float:
        """Mean Time To Failure.

        Raises
        ------
        AttributeError
            If MTTF was not requested in the associated goal.
        """
        if self._mttf is None:
            raise AttributeError(
                f"MTTF was not requested for failure {self.goal.failure.name!r}. "
                f"Goal metric is {self._goal.metric.value!r}."
            )
        return self._mttf

    @property
    def has_probability(self) -> bool:
        """True when a probability value is available."""
        return self._probability is not None

    @property
    def has_mttf(self) -> bool:
        """True when an MTTF value is available."""
        return self._mttf is not None


class CheckerResults:
    def __init__(self, results: list[FailureResult]) -> None:
        self._results: list[FailureResult] = results

    def get(self, name: str, metric: Metric) -> FailureResult:
        """Return the result for *name*, raising ``KeyError`` if not found."""
        for r in self._results:
            if r.goal.failure.name == name and r.goal.metric == metric:
                return r
        raise KeyError(f"No result found for failure {name!r} and metric {metric!r}")


    def __iter__(self):
        """Make CheckerResults iterable."""
        return iter(self._results)

    def __len__(self):
        """Return number of results."""
        return len(self._results)

    def __getitem__(self, index):
        """Allow indexing like a list."""
        return self._results[index]