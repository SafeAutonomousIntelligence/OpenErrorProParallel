import random


Range = tuple[int, int]


class Param:
    def __init__(self):
        self._value: int | float | None = None
        self._values: list[int] | None = None
        self._weights: list[float] | None = None
        self._range: Range | None = None

    @staticmethod
    def from_value(value: int | float) -> "Param":
        p = Param()
        p._value = value
        return p

    @staticmethod
    def from_values(values: list[int], weights: list[float] | None = None) -> "Param":
        p = Param()
        p._values = values
        p._weights = weights
        return p

    @staticmethod
    def from_range(low: int, high: int) -> "Param":
        p = Param()
        p._range = (low, high)
        return p

    def get(self) -> int | float:
        if self._value is not None:
            return self._value
        if self._range:
            return random.randint(self._range[0], self._range[1])
        return random.choices(self._values, weights=self._weights, k=1)[0]

    def to_dict(self) -> int | float | dict:
        if self._value is not None:
            return self._value
        if self._range:
            return {"range": [self._range[0], self._range[1]]}
        return {"values": self._values, "weights": self._weights}

    @staticmethod
    def from_dict(d: dict | int | float) -> "Param":
        if isinstance(d, (int, float)):
            return Param.from_value(d)
        if "range" in d:
            return Param.from_range(*d["range"])
        return Param.from_values(d["values"], d.get("weights"))