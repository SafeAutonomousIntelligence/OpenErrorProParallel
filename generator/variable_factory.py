import random

class VariableFactory:
    def counter(self, name: str, maxv: int) -> Variable:
        return Variable(name, 0, maxv, random.randint(0, maxv))

    def status_flag(self, name: str) -> Variable:
        return Variable(name, 0, 1, 0)

    def sensor(self, name: str, lo: int, hi: int) -> Variable:
        return Variable(name, lo, hi, random.randint(lo, hi))