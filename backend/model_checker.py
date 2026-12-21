from __future__ import annotations

import abc
from typing import Any

from core.model.depm import DEPM
from backend.result import FailureResult, CheckerResults
from backend.check_goal import CheckGoal


class ModelChecker(abc.ABC):
    def __init__(
        self,
        depm: DEPM,
        prob_precision: float,
        mttf_precision: float
    ) -> None:
        self._depm = depm
        self._prob_precision = prob_precision
        self._mttf_precision = mttf_precision

    def check_all(
        self,
        goals: list[CheckGoal]
    ) -> CheckerResults:
        ...
    '''
    @abc.abstractmethod
    def _compute_probability(self, failure_name: str) -> float:
        """Compute the reachability / steady-state probability for *failure_name*.

        Parameters
        ----------
        failure_name:
            Identifier of the failure state as used in the model.

        Returns
        -------
        float
            Probability value in ``[0, 1]``.
        """

    @abc.abstractmethod
    def _compute_mttf(self, failure_name: str) -> float:
        ...
'''