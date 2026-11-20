from typing import TypedDict, Literal
from pydantic import BaseModel
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command
from app.agents.classifier import classify
from app.rag.retriever import search_advanced
from app.mcp_tools.client import call_tool
from app.llm import llm, groq, gemini

THRESHOLD = 1.1
MAX_REWRITES = 3                    # 1 mudhal try + 2 retries
RISKY = {"reset_password"}          # human approval venum


class State(TypedDict, total=False):
    issue: str
    category: str
    severity: str
    query: str
    attempts: int
    context: str
    score: float
    answer: str
    status: str
    action: str
    action_arg: str
    approval: str
    ticket_id: str


class Action(BaseModel):
    tool: Literal["none", "check_server_status", "reset_password"]
    arg: str = ""


class Decision(BaseModel):
    route: Literal["kb", "chat"]


planner = groq.with_structured_output(Action).with_fallbacks(
    [gemini.with_structured_output(Action)])
decider = groq.with_structured_output(Decision).with_fallbacks(
    [gemini.with_structured_output(Decision)])


def classify_node(s):
    c = classify(s["issue"])
    return {"category": c.category, "severity": c.severity}


def decide_node(s):
    d = decider.invoke(
        "Reply 'chat' ONLY if the message is a greeting, thanks, or small talk with no IT problem "
        "or IT question. Otherwise reply 'kb'.\nMessage: " + s["issue"][:500])
    return {"status": "chat" if d.route == "chat" else "kb"}


def after_decide(s):
    return "chat" if s["status"] == "chat" else "rewrite"


def chat_node(s):
    msg = ("You are a friendly IT helpdesk bot. Reply in one short sentence to this message "
           "and ask what IT issue they need help with: " + s["issue"][:500])
    return {"answer": llm.invoke(msg).text, "status": "suggested_fix"}


def rewrite_node(s):
    n = s.get("attempts", 0)
    if n == 0:
        prompt = ("Rewrite this user message as a short search query (max 12 words) for an IT "
                  "troubleshooting knowledge base. Output ONLY the query.\nMessage: " + s["issue"][:500])
    else:
        prompt = (f"The query '{s['query']}' did not find good results. Write a DIFFERENT short search "
                  "query (max 12 words) with other keywords or a more general topic. "
                  "Output ONLY the query.\nOriginal message: " + s["issue"][:500])
    q = llm.invoke(prompt).text.strip().strip('"')[:200]
    return {"query": q or s["issue"], "attempts": n + 1}


def retrieve_node(s):
    category = s["category"] if s["attempts"] == 1 else None   # retry la filter illa
    results = search_advanced(s["query"], k=2, category=category)
    context = "\n\n".join(doc.page_content for doc, _ in results)
    return {"context": context, "score": min(score for _, score in results)}


def route(s):
    if s["severity"] == "Critical":
        return "escalate"
    if s["score"] <= THRESHOLD:
        return "answer"
    return "rewrite" if s["attempts"] < MAX_REWRITES else "escalate"


def answer_node(s):
    msg = f"Using only this knowledge base:\n{s['context']}\n\nGive short troubleshooting steps for: {s['issue']}"
    return {"answer": llm.invoke(msg).text, "status": "suggested_fix"}


def escalate_node(s):
    t = call_tool("create_ticket", {"title": s["issue"][:80],
                                    "category": s["category"], "severity": s["severity"]})
    return {"answer": f"Escalated to a human engineer. Ticket: {t}",
            "status": "escalated", "ticket_id": t}


def plan_node(s):
    a = planner.invoke(
        "Pick ONE tool for this IT issue. reset_password if the user forgot or needs a password reset "
        "(arg = username if given, else 'unknown'). check_server_status if a service like vpn/email/wifi "
        "is not working (arg = service name). Otherwise none.\nIssue: " + s["issue"])
    return {"action": a.tool, "action_arg": a.arg}


def after_plan(s):
    if s["action"] == "none":
        return END
    return "approval" if s["action"] in RISKY else "execute"


def approval_node(s):
    decision = interrupt({"action": s["action"], "arg": s["action_arg"]})   # pause here
    return {"approval": decision}


def execute_node(s):
    if s["action"] in RISKY and s.get("approval") != "yes":
        return {"status": "action_rejected", "answer": s["answer"] + "\n\nAction rejected by human."}
    key = "username" if s["action"] == "reset_password" else "service"
    result = call_tool(s["action"], {key: s["action_arg"]})
    return {"status": "action_done", "answer": s["answer"] + f"\n\nTool result: {result}"}


g = StateGraph(State)
for name, fn in [("classify", classify_node), ("decide", decide_node), ("chat", chat_node),
                 ("rewrite", rewrite_node), ("retrieve", retrieve_node), ("answer", answer_node),
                 ("escalate", escalate_node), ("plan", plan_node),
                 ("approval", approval_node), ("execute", execute_node)]:
    g.add_node(name, fn)

g.add_edge(START, "classify")
g.add_edge("classify", "decide")
g.add_conditional_edges("decide", after_decide, {"chat": "chat", "rewrite": "rewrite"})
g.add_edge("chat", END)
g.add_edge("rewrite", "retrieve")
g.add_conditional_edges("retrieve", route,
                        {"answer": "answer", "rewrite": "rewrite", "escalate": "escalate"})
g.add_edge("answer", "plan")
g.add_conditional_edges("plan", after_plan, {"approval": "approval", "execute": "execute", END: END})
g.add_edge("approval", "execute")
g.add_edge("execute", END)
g.add_edge("escalate", END)

agent = g.compile(checkpointer=MemorySaver())

if __name__ == "__main__":
    tests = ["I forgot my password, my username is devi",
             "my wifi has no internet",
             "entire company VPN is down, nobody can work",
             "hi, thanks for the help",
             "my coffee machine in the pantry is making noise"]
    for i, q in enumerate(tests):
        cfg = {"configurable": {"thread_id": f"t{i}"}}
        r = agent.invoke({"issue": q}, cfg)
        if "__interrupt__" in r:                                   # agent paused
            req = r["__interrupt__"][0].value
            print(f"\n⚠️ APPROVAL NEEDED: {req['action']}({req['arg']})")
            ans = input("Approve? (yes/no): ").strip().lower()
            r = agent.invoke(Command(resume=ans), cfg)             # resume
        print(f"\n{q}\n -> {r['category']} | {r['severity']} | {r['status']}"
              f" | attempts={r.get('attempts', 0)} | query={r.get('query')}")
        print(r["answer"])