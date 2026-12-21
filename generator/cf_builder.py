import math
import random
from collections import defaultdict

from core.model.control_flow_transition import ControlFlowTransition, TransitionTarget
from core.model.element import Element
from core.model.process import Process
from generator.builder_params import CFBuilderParams


class CFBuilder:
    def __init__(self, params: CFBuilderParams):
        self._params = params

    def build(self, process: Process):
        elem_count = self._params.elem_count.get()
        elems: list[Element] = []
        for i in range(elem_count):
            elem = Element(f"P{process.id}E{i}", process.id)
            elem.duration = self._params.elem_duration.get()
            elem.repetition_count = self._params.elem_repetition_count.get()
            elems.append(elem)

        process.init_element = random.choice(elems)

        # 1 -> 2 -> 3 -> 4 etc
        circular_cf_idx: list[int] = list(range(elem_count))
        # 1-> 2 -> 3 -> 2 -> 4 etc
        i = 0
        while i < elem_count - 1:
            if random.random() < self._params.two_elem_loop_prob.get():
                next_elem_index = (i + 1) % (elem_count - 1)
                if next_elem_index >= i:
                    insert_pos = circular_cf_idx.index(next_elem_index) + 1
                    circular_cf_idx.insert(insert_pos, i)
                i += 2
            i += 1

        source_to_targets: dict[int, list[int]] = defaultdict(list)
        for i in range(len(circular_cf_idx) - 1):
            source_to_targets[circular_cf_idx[i]].append(circular_cf_idx[i + 1])
        source_to_targets[elem_count - 1].append(0)

        for i in range(elem_count - 1):
            transition_count = self._params.elem_transition_count.get()
            if transition_count <= len(source_to_targets[i]):
                continue

            new_targets = random.sample([t for t in range(elem_count)
                                         if t != i
                                         and t not in source_to_targets[i]],
                                        transition_count - len(source_to_targets[i]))
            source_to_targets[i] += new_targets

        for i in range(elem_count):
            process.add_element(elems[i])

            if not source_to_targets[i]:
                continue

            cuts = sorted(random.sample(range(1, 100), len(source_to_targets[i]) - 1))
            parts = [b - a for a, b in zip([0] + cuts, cuts + [100])]
            probs = [p / 100 for p in parts]

            if len(source_to_targets[i]) == 1:
                probs = [1.0]

            targets: list[TransitionTarget] = []
            for j, target_idx in enumerate(source_to_targets[i]):
                targets.append(TransitionTarget(elems[target_idx], probs[j]))
            elems[i].add_transition(ControlFlowTransition(targets, ""))

        self._add_absorbing_elements(process)

    def _add_absorbing_elements(self, process: Process) -> None:
        non_absorbing_elements: list[Element] = process.elements
        non_absorbing_element_count = len(non_absorbing_elements)
        absorbing_elements: list[Element] = []
        absorbing_element_count = self._params.absorbing_elem_count.get()
        has_transition_to_absorbing_element: dict[Element, bool] = {}
        for i in range(absorbing_element_count):
            elem = Element(f"P{process.id}E{non_absorbing_element_count + i}", process.id)
            elem.duration = 1
            elem.repetition_count = 1
            absorbing_elements.append(elem)
            process.add_element(elem)

            has_transition_to_absorbing_element[elem] = False

        all_transitions = [t for non_absorb_elem in non_absorbing_elements for t in non_absorb_elem.transitions]
        transitions_to_extend: dict[ControlFlowTransition, list[Element]] = defaultdict(list)
        for elem, has_transition in has_transition_to_absorbing_element.items():
            if not has_transition:
                t = random.sample(all_transitions, 1)[0]
                transitions_to_extend[t].append(elem)

        for non_absorb_elem in non_absorbing_elements:
            for non_absorb_transition in non_absorb_elem.transitions:
                if non_absorb_transition in transitions_to_extend:
                    continue

                transition_exists = self._extend_transition_with_absorbing_elements(non_absorb_transition,
                                                                                    absorbing_elements)
                for i, exists in enumerate(transition_exists):
                    if exists:
                        has_transition_to_absorbing_element[absorbing_elements[i]] = True

        for t, elems in transitions_to_extend.items():
            transition_required = []
            for elem in absorbing_elements:
                transition_required.append(elem in elems and not has_transition_to_absorbing_element[elem])
            transition_exists = self._extend_transition_with_absorbing_elements(t,
                                                                                absorbing_elements,
                                                                                transition_required)
            for i, exists in enumerate(transition_exists):
                if exists:
                    has_transition_to_absorbing_element[absorbing_elements[i]] = True

    def _extend_transition_with_absorbing_elements(self,
                                                   transition: ControlFlowTransition,
                                                   absorbing_elements: list[Element],
                                                   transition_required: list[bool] | None = None
                                                   ) -> list[bool]:
        if not transition_required:
            transition_required = []
            for _ in absorbing_elements:
                transition_required.append(False)

        transition_exists = []
        absorb_elem_to_prob: dict[Element, float] = defaultdict(float)
        for i, absorb_elem in enumerate(absorbing_elements):
            extend = random.random() < self._params.extend_transition_with_absorb_elem_prob.get()
            if not extend and transition_required[i] == False:
                absorb_elem_to_prob[absorb_elem] = 0
                transition_exists.append(False)
            else:
                min_percentage_prob = int(self._params.min_transition_to_absorb_elem_prob.get() * 100)
                max_percentage_prob = int(self._params.max_transition_to_absorb_elem_prob.get() * 100)
                absorb_elem_to_prob[absorb_elem] = random.randint(min_percentage_prob, max_percentage_prob) / 100
                transition_exists.append(True)

        transition_targets = transition.targets

        if transition_targets:
            remaining_prob_for_non_absorb_transitions = 1 - sum(absorb_elem_to_prob.values())
            for t in transition_targets:
                t.prob = math.floor(t.prob * 100 * remaining_prob_for_non_absorb_transitions) / 100
            rounding_remainder = remaining_prob_for_non_absorb_transitions - sum([t.prob for t in transition_targets])
            transition_targets[-1].prob += rounding_remainder
            for t in transition_targets:
                t.prob = round(t.prob, 2)
        else:
            absorb_probs_sum = sum(absorb_elem_to_prob.values())
            for absorb_elem in absorbing_elements:
                prob = absorb_elem_to_prob[absorb_elem]
                absorb_elem_to_prob[absorb_elem] = math.floor(prob * 100 / absorb_probs_sum) / 100
            rounding_remainder = 1 - sum(absorb_elem_to_prob.values())
            if rounding_remainder < 1:
                absorb_elem = next(iter(absorb_elem_to_prob.keys()))
                absorb_elem_to_prob[absorb_elem] += round(rounding_remainder, 2)

        for absorb_elem in absorbing_elements:
            if absorb_elem_to_prob[absorb_elem] == 0:
                continue
            transition_target = TransitionTarget(absorb_elem, absorb_elem_to_prob[absorb_elem])
            transition.add_target(transition_target)

        return transition_exists
