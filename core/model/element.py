from core.model.control_flow_transition import ControlFlowTransition


class Command:
    def __init__(self, guard: str, prob_update: str):
        self.__guard: str = guard
        self.__prob_update: str = prob_update

    @property
    def guard(self) -> str:
        return self.__guard

    @property
    def prob_update(self) -> str:
        return self.__prob_update

    def to_dict(self) -> dict:
        return {
            "guard": self.__guard,
            "prob_update": self.__prob_update
        }


class Element:
    def __init__(self, name, pid: int):
        self.__name: str = name
        self.__commands: list[Command] = []
        self.__transitions: list[ControlFlowTransition] = []
        self.__pid: int = pid
        self.__duration: int = 1
        self.__repetition_count: int = 1

    @property
    def repetition_count(self) -> int:
        return self.__repetition_count

    @repetition_count.setter
    def repetition_count(self, repetition_count: int):
        self.__repetition_count = repetition_count

    @property
    def duration(self) -> int:
        return self.__duration

    @duration.setter
    def duration(self, duration: int):
        self.__duration = duration

    @property
    def process_id(self):
        return self.__pid

    def add_command(self, command: Command):
        self.__commands.append(command)

    def add_transition(self, transition: ControlFlowTransition):
        self.__transitions.append(transition)

    @property
    def name(self):
        return self.__name

    @name.setter
    def name(self, name):
        self.__name = name

    @property
    def commands(self) -> list[Command]:
        return self.__commands

    @property
    def transitions(self) -> list[ControlFlowTransition]:
        return self.__transitions

    def to_dict(self) -> dict:
        return {
            "name": self.__name,
            "duration": self.__duration,
            "repetition_count": self.__repetition_count,
            "commands": [c.to_dict() for c in self.__commands],
        }
