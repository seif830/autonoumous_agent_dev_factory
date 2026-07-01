from langgraph.graph import StateGraph, END

from agents.product_manager_agent import product_manager_node
from agents.architect_agent import architect_node
from agents.project_manager_agent import project_manager_node
from agents.dev_agent import dev_node
from agents.qa_agent import qa_node
from agents.architecture_review_agent import architecture_review_node
from agents.security_agent import security_node
from agents.merge_agent import merge_node
from agents.documentation_agent import documentation_node
from agents.process_improvement_agent import process_improvement_node
from agents.benchmark_agent import benchmark_node
from core.router import route

workflow = StateGraph(dict)

workflow.add_node("product_manager", product_manager_node)
workflow.add_node("architect", architect_node)
workflow.add_node("project_manager", project_manager_node)
workflow.add_node("dev", dev_node)
workflow.add_node("security", security_node)
workflow.add_node("architecture_review", architecture_review_node)
workflow.add_node("qa", qa_node)
workflow.add_node("merge", merge_node)
workflow.add_node("documentation", documentation_node)
workflow.add_node("process_improvement", process_improvement_node)
workflow.add_node("benchmark", benchmark_node)

# Execution starts at Product Manager
workflow.set_entry_point("product_manager")

workflow.add_conditional_edges(
    "product_manager",
    route,
    {"architect": "architect", "end": END}
)

workflow.add_conditional_edges(
    "architect",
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
    {"security": "security", "end": END}
)

workflow.add_conditional_edges(
    "security",
    route,
    {"architecture_review": "architecture_review", "dev": "dev", "end": END}
)

workflow.add_conditional_edges(
    "architecture_review",
    route,
    {"qa": "qa", "dev": "dev", "end": END}
)

workflow.add_conditional_edges(
    "qa",
    route,
    {"merge": "merge", "dev": "dev", "end": END}
)

workflow.add_conditional_edges(
    "merge",
    route,
    {"documentation": "documentation", "dev": "dev", "end": END}
)

workflow.add_conditional_edges(
    "documentation",
    route,
    {"dev": "dev", "process_improvement": "process_improvement", "end": END}
)

workflow.add_conditional_edges(
    "process_improvement",
    route,
    {"benchmark": "benchmark", "end": END}
)

workflow.add_conditional_edges(
    "benchmark",
    route,
    {"end": END}
)

app = workflow.compile()
