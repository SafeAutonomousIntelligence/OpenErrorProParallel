class State:
    def __init__(self, variables: dict):
        self.vars = dict(variables)

    def copy(self):
        return State(self.vars)

    def __getitem__(self, item):
        return self.vars[item]

    def __setitem__(self, key, value):
        self.vars[key] = value
