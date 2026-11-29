from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages
from langchain_core.messages import HumanMessage, SystemMessage
from app.llm import get_llm
from app.rag.knowledge import KnowledgeBase
from app.agents.prompts import ROUTER_PROMPT, AGENT_PROMPTS

class SupportState(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    user_query: str
    category: str
    context: str
    sources: list[str]
    answer: str
    history: str
    retrieval: dict

knowledge_base = KnowledgeBase()

def _latest_text(state: SupportState) -> str:
    if state.get("user_query"):
        return state["user_query"]
    messages = state.get("messages", [])
    return str(messages[-1].content) if messages else ""

def route_query(state: SupportState):
    query = _latest_text(state)
    try:
        result = get_llm().invoke(ROUTER_PROMPT.format(message=query))
        category = str(result.content).strip().lower().split()[0].strip(".,:;")
        if category not in AGENT_PROMPTS:
            category = "faq"
    except Exception as exc:
        q = query.lower()
        if any(word in q for word in ["angry", "complaint", "lawyer", "unsafe", "again", "manager"]):
            category = "escalation"
        elif any(word in q for word in ["order", "delivery", "shipping", "refund", "return", "tracking"]):
            category = "order"
        elif any(word in q for word in ["error", "crash", "bug", "login", "not working"]):
            category = "technical"
        else:
            category = "faq"
        print(f"[Router] LLM routing fallback used: {exc}")
    return {"category": category}

def retrieve_context(state: SupportState):
    result = knowledge_base.search(_latest_text(state), top_k=4)
    matches = result.get("matches", [])
    context = "\n\n".join(f"Source: {x['source']}\n{x['content']}" for x in matches)
    if not context:
        context = "No sufficiently relevant knowledge-base evidence was retrieved. Do not invent company policies."
    return {"context": context, "sources": list(dict.fromkeys(x["source"] for x in matches)), "retrieval": result}

def make_agent_node(agent_name: str):
    def agent_node(state: SupportState):
        query = _latest_text(state)
        response = get_llm().invoke([
            SystemMessage(content=AGENT_PROMPTS[agent_name]),
            HumanMessage(content=(
                f"Recent conversation history:\n{state.get('history', 'No previous messages.')}\n\n"
                f"Customer question:\n{query}\n\nRetrieved knowledge context:\n{state.get('context', '')}\n\n"
                "Answer the latest question in context. Use only retrieved evidence for company-specific policies. "
                "If evidence is missing, say so plainly. Never imply access to live order systems."
            )),
        ])
        return {"answer": response.content, "messages": [HumanMessage(content=query), response]}
    return agent_node
