from langgraph.graph import StateGraph, START, END
from app.agents.nodes import SupportState, route_query, retrieve_context, make_agent_node

def choose_agent(state: SupportState) -> str:
    return state.get("category", "faq")

def build_support_graph():
    graph = StateGraph(SupportState)
    graph.add_node("router", route_query)
    graph.add_node("retrieval", retrieve_context)
    for agent in ["faq", "order", "technical", "escalation"]:
        graph.add_node(f"{agent}_agent", make_agent_node(agent))
    graph.add_edge(START, "router")
    graph.add_edge("router", "retrieval")
    graph.add_conditional_edges("retrieval", choose_agent, {x: f"{x}_agent" for x in ["faq", "order", "technical", "escalation"]})
    for agent in ["faq", "order", "technical", "escalation"]:
        graph.add_edge(f"{agent}_agent", END)
    return graph.compile()

support_graph = build_support_graph()

def run_support_workflow(message: str, history: list[dict] | None = None) -> dict:
    history = history or []
    transcript = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in history[-12:]) or "No previous messages."
    result = support_graph.invoke({"user_query": message, "messages": [], "category": "faq", "context": "", "sources": [], "answer": "", "history": transcript})
    return {"answer": result.get("answer", "I could not generate a response."), "agent": result.get("category", "faq"),
            "sources": result.get("sources", []), "retrieval": result.get("retrieval", {})}
