import math

class WelfordStats:
    def __init__(self):
        self.n = 0
        self._mean = 0.0
        self.M2 = 0.0

    def update(self, x: float) -> None:
        self.n += 1

        delta = x - self._mean
        self._mean += delta / self.n
        delta2 = x - self._mean

        self.M2 += delta * delta2

    @property
    def mean(self) -> float:
        return self._mean

    @property
    def variance(self) -> float:
        if self.n < 2:
            return 0
        return self.M2 / (self.n - 1)

    @property
    def std(self) -> float:
        return math.sqrt(self.variance)

    @property
    def standard_error(self):
        if self.n == 0:
            return 0.0
        return self.std / math.sqrt(self.n)