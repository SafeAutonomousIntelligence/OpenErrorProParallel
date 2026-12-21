class ProcessTemplate:
    def cyclic(self, name: str, states: int) -> Process:
        p = Process(name)
        p.elements = [Element(f"{name}_S{i}") for i in range(states)]
        p.init_element = p.elements[0]

        for i in range(states):
            p.control_flow_edges.append(
                ControlFlowEdge(
                    p.elements[i],
                    p.elements[(i + 1) % states],
                    prob="1.0"
                )
            )
        return p

    def branching(self, name: str) -> Process:
        p = Process(name)
        s0, s1, s2 = Element("Start"), Element("OK"), Element("Fail")
        p.elements = [s0, s1, s2]
        p.init_element = s0

        p.control_flow_edges.extend([
            ControlFlowEdge(s0, s1, "0.95"),
            ControlFlowEdge(s0, s2, "0.05"),
            ControlFlowEdge(s1, s0, "1.0"),
            ControlFlowEdge(s2, s0, "1.0"),
        ])
        return p
