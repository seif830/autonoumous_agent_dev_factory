from langgraph.graph import StateGraph, END

from agents.dev_agent import dev_node
from agents.qa_agent import qa_node
from core.router import route

workflow = StateGraph(dict)

workflow.add_node("dev", dev_node)
workflow.add_node("qa", qa_node)

workflow.set_entry_point("dev")

workflow.add_conditional_edges(
    "dev",
    route,
    {"qa": "qa", "end": END}
)

workflow.add_conditional_edges(
    "qa",
    route,
    {"dev": "dev", "end": END}
)

app = workflow.compile()