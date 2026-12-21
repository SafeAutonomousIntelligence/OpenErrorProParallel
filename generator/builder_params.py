from generator.param import Param

class BuilderParams:
    def to_dict(self) -> dict:
        return {k: v.to_dict() for k, v in self.__dict__.items()}

    @classmethod
    def from_dict(cls, d: dict) -> "BuilderParams":
        p = cls()
        for k, v in d.items():
            setattr(p, k, Param.from_dict(v))
        return p


class CFBuilderParams(BuilderParams):
    def __init__(self):
        self.elem_count                         = Param.from_value(3)
        self.elem_duration                      = Param.from_values([1, 2, 3], [0.8, 0.15, 0.05])
        self.elem_repetition_count              = Param.from_values([1, 2, 3], [0.9, 0.05, 0.05])
        self.two_elem_loop_prob                 = Param.from_value(0.01)
        self.elem_transition_count              = Param.from_value(1)
        self.absorbing_elem_count               = Param.from_values([0, 1], [0.5, 0.5])
        self.extend_transition_with_absorb_elem_prob = Param.from_value(0.2)
        self.min_required_transition_number_to_absorb_elem = Param.from_value(1)
        self.min_transition_to_absorb_elem_prob = Param.from_value(0.05)
        self.max_transition_to_absorb_elem_prob = Param.from_value(0.15)

    def validate(self):
        raise NotImplementedError


class DEPMBuilderParams(BuilderParams):
    def __init__(self):
        self.process_count = Param.from_value(2)


class FailureBuilderParams(BuilderParams):
    def __init__(self):
        self.failure_count          = Param.from_values([2, 5])
        self.var_count_per_failure  = Param.from_value(1)


class DFBuilderParams(BuilderParams):
    def __init__(self):
        self.var_count_per_elem          = Param.from_values([0, 1], [0.3, 0.7])
        self.numerical_var_prob          = Param.from_value(0.8)
        self.numerical_upper_range_val   = Param.from_range(15, 20)
        self.numerical_lower_range_val   = Param.from_range(0, 5)
        self.numerical_dist_segment_count = Param.from_value(4)
        self.txt_val_option_count        = Param.from_range(2, 3)
        self.numerical_interval_count    = Param.from_range(1, 2)
        self.active_region_prob          = Param.from_value(1)
        self.numerical_delta             = Param.from_values([1])
        self.prob_update_count_per_region = Param.from_value(2)


class SharedDFBuilderParams(BuilderParams):
    def __init__(self):
        self.shared_module_count         = Param.from_values([1, 1])
        self.elem_count_per_shared_module = Param.from_value(2)
        self.active_combination_prob     = Param.from_value(0.4)
        self.numerical_var_prob          = Param.from_value(1)
        self.numerical_upper_range_val   = Param.from_range(15, 20)
        self.numerical_lower_range_val   = Param.from_range(0, 5)
        self.numerical_dist_segment_count = Param.from_value(10)
        self.numerical_interval_count    = Param.from_range(1, 2)
        self.prob_update_count_per_region = Param.from_value(2)
        self.numerical_delta             = Param.from_values([1])

