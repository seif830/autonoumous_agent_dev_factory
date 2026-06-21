from langgraph.graph import StateGraph, END

from agents.product_manager_agent import product_manager_node
from agents.project_manager_agent import project_manager_node
from agents.dev_agent import dev_node
from agents.qa_agent import qa_node
from core.router import route

workflow = StateGraph(dict)

workflow.add_node("product_manager", product_manager_node)
workflow.add_node("project_manager", project_manager_node)
workflow.add_node("dev", dev_node)
workflow.add_node("qa", qa_node)

# Execution starts at Product Manager
workflow.set_entry_point("product_manager")

workflow.add_conditional_edges(
    "product_manager",
    route,
    {"project_manager": "project_manager", "end": END}
)

workflow.add_conditional_edges(
    "project_manager",
    route,
    {"dev": "dev", "end": END}
)

workflow.add_conditional_edges(
    "dev",
    route,
    {"qa": "qa", "end": END}
)

workflow.add_conditional_edges(
    "qa",
    route,
    {"dev": "dev", "project_manager": "project_manager", "end": END}
)

app = workflow.compile()
