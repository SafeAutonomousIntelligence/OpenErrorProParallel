from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.model.element import Element


#TODO: refactor
class TransitionTarget:
    def __init__(self, target: "Element", prob: float | str):
        self.__target: "Element" = target
        self.__prob: float | str = prob

    @property
    def target(self) -> "Element":
        return self.__target

    @property
    def prob(self) -> float | str:
        return self.__prob

    @prob.setter
    def prob(self, prob: float | str):
        self.__prob = prob

    def to_dict(self) -> dict:
        return {
            "target": self.__target.name,
            "prob": self.__prob,
        }


class ControlFlowTransition:
    def __init__(self, targets: list[TransitionTarget], guard: str):
        self.__targets: list[TransitionTarget] = targets
        self.__guard: str = guard

    @property
    def targets(self) -> list[TransitionTarget]:
        return self.__targets

    def add_target(self, target: TransitionTarget):
        self.__targets.append(target)

    def remove_target(self, target: TransitionTarget) -> bool:
        try:
            self.__targets.remove(target)
            return True
        except ValueError:
            return False

    @property
    def guard(self) -> str:
        return self.__guard

    def to_dict(self) -> dict:
        return {
            "guard": self.__guard,
            "prob_targets": [t.to_dict() for t in self.__targets],
        }