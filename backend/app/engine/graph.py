from __future__ import annotations

from collections import Counter, deque

from app.models import WorkflowEdge, WorkflowNode
from app.nodes.registry import NODES


class WorkflowValidationError(Exception):
    """The graph cannot be run; `problems` lists every reason in plain language."""

    def __init__(self, problems: list[str]) -> None:
        self.problems = problems
        super().__init__("; ".join(problems))


class WorkflowGraph:
    """Read-only view of a workflow used to validate it and decide the run order."""

    def __init__(self, nodes: list[WorkflowNode], edges: list[WorkflowEdge]) -> None:
        self.nodes = {node.id: node for node in nodes}
        self.edges = [e for e in edges if e.source_node_id in self.nodes and e.target_node_id in self.nodes]

    def incoming(self, node_id: str) -> list[WorkflowEdge]:
        return [edge for edge in self.edges if edge.target_node_id == node_id]

    def topological_order(self) -> list[WorkflowNode]:
        """Kahn's algorithm; a result shorter than the node count means the graph has a cycle."""
        remaining = {node_id: 0 for node_id in self.nodes}
        for edge in self.edges:
            remaining[edge.target_node_id] += 1
        ready = deque(sorted((i for i, count in remaining.items() if count == 0), key=self._canvas_position))
        ordered: list[WorkflowNode] = []
        while ready:
            node_id = ready.popleft()
            ordered.append(self.nodes[node_id])
            for edge in self.edges:
                if edge.source_node_id == node_id:
                    remaining[edge.target_node_id] -= 1
                    if remaining[edge.target_node_id] == 0:
                        ready.append(edge.target_node_id)
        return ordered

    def validate(self) -> None:
        problems: list[str] = []
        nodes = list(self.nodes.values())

        starts = [node for node in nodes if node.type == "start"]
        if len(starts) != 1:
            problems.append(f"A workflow needs exactly one Start node (found {len(starts)}).")

        for label, count in Counter(node.label.strip() for node in nodes).items():
            if count > 1:
                problems.append(f"Node names must be unique, but '{label}' is used {count} times.")
            if label == "input":
                problems.append("A node cannot be named 'input'; that name is reserved for the run input.")

        for node in nodes:
            if node.type not in NODES:
                problems.append(f"Node '{node.label}' has an unknown type '{node.type}'.")
            elif node.type != "start" and not self.incoming(node.id):
                problems.append(f"Node '{node.label}' is not connected to anything before it.")

        for edge in self.edges:
            source = self.nodes[edge.source_node_id]
            handles = NODES[source.type].handles if source.type in NODES else []
            if handles and edge.source_handle not in handles:
                problems.append(f"A connection out of '{source.label}' must start from one of: {', '.join(handles)}.")

        if len(self.topological_order()) != len(nodes):
            problems.append("The workflow contains a loop; connections must flow in one direction.")

        if problems:
            raise WorkflowValidationError(problems)

    def _canvas_position(self, node_id: str) -> tuple[float, float]:
        node = self.nodes[node_id]
        return (node.position_x, node.position_y)
