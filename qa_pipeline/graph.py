from langgraph.graph import END, START, StateGraph

from . import nodes
from .config import max_reviews
from .state import QAState


def after_analysis(state: QAState) -> str:
    return "map_selectors" if state["test_cases"] else END


def after_check(state: QAState) -> str:
    if state["pass_rate"] == 100 or state["attempt"] > max_reviews():
        return "build_metrics_report"
    return "review_scripts"


builder = StateGraph(QAState)
for name in ("analyze_azure", "map_selectors", "create_playwright_scripts", "execute_tests",
             "check_pass_rate", "review_scripts", "build_metrics_report", "success_message"):
    builder.add_node(name, getattr(nodes, name))
builder.add_edge(START, "analyze_azure")
builder.add_conditional_edges("analyze_azure", after_analysis, ["map_selectors", END])
builder.add_edge("map_selectors", "create_playwright_scripts")
builder.add_edge("create_playwright_scripts", "execute_tests")
builder.add_edge("execute_tests", "check_pass_rate")
builder.add_conditional_edges("check_pass_rate", after_check,
                              ["build_metrics_report", "review_scripts"])
builder.add_edge("review_scripts", "execute_tests")
builder.add_edge("build_metrics_report", "success_message")
builder.add_edge("success_message", END)
graph = builder.compile()
