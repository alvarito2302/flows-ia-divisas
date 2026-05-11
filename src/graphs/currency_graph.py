from typing import TypedDict, Any
from langgraph.graph import StateGraph, START, END
from src.agent.agents import get_currency_agent


class CurrencyGraphState(TypedDict):
    user_input: str
    llm: Any
    result: str


def currency_agent_node(state: CurrencyGraphState) -> dict:
    user_input = state.get("user_input")
    llm = state.get("llm")

    if not user_input:
        return {"result": "Error: falta la petición del usuario."}

    if llm is None:
        return {"result": "Error: no se ha configurado el modelo LLM."}

    try:
        agent = get_currency_agent(llm)
        response = agent.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": user_input
                    }
                ]
            }
        )

        if isinstance(response, dict):
            messages = response.get("messages", [])
            if messages:
                last_message = messages[-1]
                content = getattr(last_message, "content", None)
                if content:
                    return {"result": content}

        return {"result": str(response)}

    except Exception as e:
        return {"result": f"Error: {str(e)}"}


def create_currency_graph():
    graph = StateGraph(CurrencyGraphState)
    graph.add_node("currency_agent", currency_agent_node)
    graph.add_edge(START, "currency_agent")
    graph.add_edge("currency_agent", END)
    return graph.compile()


def run_currency_graph(user_input: str, llm: Any):
    initial_state = {
        "user_input": user_input,
        "llm": llm,
        "result": "",
    }

    graph = create_currency_graph()
    return graph.invoke(initial_state)
