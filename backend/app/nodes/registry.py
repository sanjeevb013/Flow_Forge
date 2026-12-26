from app.nodes.agents import LLMAgentNode, RAGAgentNode, ToolAgentNode
from app.nodes.base import BaseNode
from app.nodes.flow import ConditionNode, EndNode, StartNode, TemplateNode

# To add a node type: subclass BaseNode in this package and list it here.
NODES: dict[str, BaseNode] = {
    node.type: node()
    for node in (StartNode, LLMAgentNode, RAGAgentNode, ToolAgentNode, ConditionNode, TemplateNode, EndNode)
}


def node_specs() -> list[dict]:
    return [node.spec() for node in NODES.values()]
