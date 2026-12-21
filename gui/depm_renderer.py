import pygraphviz as pgv

from core.model.depm import DEPM
from core.model.failure_formula import FailureFormula
from core.model.process import Process
from core.model.shared_module import SharedModule
from core.model.variable import Variable
from core.model.element import Element


class DEPMRenderer:
    """Renders a DEPM model structure as a directed graph and exports it to PNG."""

    def __init__(self, output_path: str = "depm.png"):
        self._output_path = output_path
        self._graph: pgv.AGraph | None = None

    def render(self, depm: DEPM) -> None:
        """Build and render the full DEPM graph to a PNG file."""
        self._graph = pgv.AGraph(directed=True, label="DEPM")

        for p in depm.processes:
                self._add_process(p)
        self._add_shared_modules(depm.shared_modules)
        for p in depm.processes:
            self._add_edges(p, depm.variables, depm.failure_formulas)

        self._add_failures(depm.failure_formulas)

        self._graph.layout(prog="dot")
        self._graph.draw(self._output_path)

    def _add_element(self, g: pgv.AGraph, name: str, is_init: bool) -> None:
        style = "rounded, filled"
        if is_init:
            style += ", bold"
        g.add_node(
            name,
            shape="rectangle",
            fillcolor="#6a5acd",
            style=style,
            fixedsize="shape",
            width="1.2",
            height="0.4",
        )

    def _add_variable(self, g: pgv.AGraph, name: str) -> None:
        g.add_node(
            name,
            shape="rectangle",
            color="blue",
            fillcolor="#c0c0c0",
            style="filled",
            fixedsize="shape",
            width="1.2",
            height="0.4",
        )

    def _add_failure(self, g: pgv.AGraph, name: str) -> None:
        g.add_node(
            name,
            shape="cds",
            color="red",
            fillcolor="#f08080",
            style="filled",
            fixedsize="shape",
            width="1.2",
            height="0.55",
        )

    def _add_process(self, process: Process) -> None:
        process_graph = self._graph.add_subgraph(
           name=f"cluster_{process.id}",
           label=process.name,
           style="dashed",
        )
        # TODO: REMOVE
        # process_graph = self._graph

        for elem in process.elements:
            is_init = process.init_element.name == elem.name
            self._add_element(process_graph, elem.name, is_init)

        for elem in process.elements:
            for t in elem.transitions:
                for target in t.targets:
                    self._graph.add_edge(elem.name, target.target.name)

        for var in process.variables:
            self._add_variable(process_graph, var.name)

    def _add_failures(self, failures: list[FailureFormula]) -> None:
        for f in failures:
            self._add_failure(self._graph, f.name)

    def _add_shared_modules(self, modules: list[SharedModule]) -> None:
        for module in modules:
            for v in module.variables:
                self._add_variable(self._graph, v.name)

                shared_command = module.commands[0]
                elems = shared_command.cf_equality_elements + shared_command.cf_inequality_elements
                for elem in elems:
                    self._graph.add_edge(elem.name, v.name, style="dashed")

                all_guards = [c.command.guard for c in module.commands]
                if any(v.name in guard for guard in all_guards):
                    for elem in elems:
                        self._graph.add_edge(v.name, elem.name, color="blue", style="dashed")

                all_prob_updates = [c.command.prob_update for c in module.commands]
                if any(v.name in upd for upd in all_prob_updates):
                    for elem in elems:
                        self._graph.add_edge(elem.name, v.name, color="blue", style="dashed")

    def _add_edges(
            self,
            process: Process,
            variables: list[Variable],
            failures: list[FailureFormula],
    ) -> None:
        for elem in process.elements:
            self._add_variable_to_element_edges(elem, variables)
        for elem in process.elements:
            self._add_element_to_variable_edges(elem, variables)
        self._add_variable_to_failure_edges(variables, failures)

    def _add_variable_to_element_edges(
            self,
            elem: Element,
            variables: list[Variable]
    ) -> None:
        """Draw blue edges from variables that appear in guards to elements."""
        all_guards = [t.guard for t in elem.transitions] + [
            c.guard for c in elem.commands
        ]
        for var in variables:
            if any(var.name in guard for guard in all_guards):
                self._graph.add_edge(var.name, elem.name, color="blue")

    def _add_element_to_variable_edges(
            self,
            elem: Element,
            variables: list[Variable]
    ) -> None:
        """Draw blue edges from elements to variables they update."""
        prob_updates = [c.prob_update for c in elem.commands]
        for var in variables:
            if any(var.name in upd for upd in prob_updates):
                self._graph.add_edge(elem.name, var.name, color="blue")

    def _add_variable_to_failure_edges(
            self,
            variables: list[Variable],
            failures: list[FailureFormula]
    ) -> None:
        """Draw red dashed edges from variables to failure formulas referencing them."""
        for var in variables:
            for f in failures:
                if var.name in f.formula:
                    self._graph.add_edge(var.name, f.name, color="red", style="dashed")
