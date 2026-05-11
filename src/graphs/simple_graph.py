"""
Grafo simplificado que usa los agentes implementados en `src/agent/agents.py`.

Este grafo tiene dos nodos principales:
- `analyze_image`: invoca el agente de análisis de imagen para generar un Markdown.
- `md_to_doc`: invoca el agente que convierte el Markdown en DOCX/PDF y genera preguntas.

El grafo es intencionalmente básico y no realiza logging en ficheros.
"""
import os
import sys
from typing import TypedDict, Any, Optional

# Asegurar que el paquete src esté en el path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from langgraph.graph import StateGraph, START, END
from src.agent.agents import get_image_agent, get_md_to_doc_agent


class GraphState(TypedDict):
    image_path: str
    md_path: str
    docx_path: str
    pdf_path: Optional[str]
    llm: Any


def _call_agent(agent, messages):
    try:
        if hasattr(agent, "invoke"):
            return agent.invoke({"messages": messages})
        if hasattr(agent, "run"):
            # Some agents accept a plain string
            return agent.run(messages[-1]["content"] if messages else "")
        # fallback: call directly
        return agent(messages)
    except Exception as e:
        return {"error": str(e)}


def analyze_image_node(state: GraphState) -> dict:
    image_path = state.get("image_path")
    md_path = state.get("md_path")
    llm = state.get("llm")

    if not image_path or not md_path:
        return {"error": "image_path and md_path are required", "current_task": "md_to_doc"}

    if llm is None:
        return {"error": "llm is required for image analysis", "current_task": "md_to_doc"}

    agent = get_image_agent(llm)
    task_message = {"role": "user", "content": f"Analiza la imagen {image_path} y guarda un informe markdown en {md_path}."}
    resp = _call_agent(agent, [task_message])

    return {"analysis_result": resp, "current_task": "md_to_doc"}


def md_to_doc_node(state: GraphState) -> dict:
    md_path = state.get("md_path")
    docx_path = state.get("docx_path")
    pdf_path = state.get("pdf_path")
    llm = state.get("llm")

    if not md_path or not docx_path:
        return {"error": "md_path and docx_path are required", "current_task": "completed"}

    if llm is None:
        return {"error": "llm is required for md to doc", "current_task": "completed"}

    agent = get_md_to_doc_agent(llm)
    
    # Mensaje explícito con instrucciones claras
    if pdf_path:
        task_message = {
            "role": "user", 
            "content": f"""INSTRUCCIONES COMPLETAS:
1. Lee el archivo Markdown: {md_path}
2. Crea un documento Word (DOCX) en: {docx_path}
3. OBLIGATORIO: Convierte el DOCX a PDF en: {pdf_path}
4. Genera archivo de preguntas de reflexión
5. Reporta el estado de cada paso (éxito/error)

IMPORTANTE: Debes crear tanto el DOCX como el PDF. No omitas ningún paso."""
        }
    else:
        task_message = {
            "role": "user",
            "content": f"""INSTRUCCIONES:
1. Lee el archivo Markdown: {md_path}
2. Crea un documento Word (DOCX) en: {docx_path}
3. Genera archivo de preguntas de reflexión
4. Reporta el estado de cada paso"""
        }
    
    resp = _call_agent(agent, [task_message])

    return {"md_to_doc_result": resp, "current_task": "completed"}


def create_extraction_graph():
    graph = StateGraph(GraphState)
    graph.add_node("analyze_image", analyze_image_node)
    graph.add_node("md_to_doc", md_to_doc_node)
    graph.add_edge(START, "analyze_image")
    graph.add_edge("analyze_image", "md_to_doc")
    graph.add_edge("md_to_doc", END)
    return graph.compile()


def run_extraction(image_path: str, md_path: str, docx_path: str, pdf_path: Optional[str] = None, llm: Any = None):
    if not image_path or not md_path or not docx_path:
        return {"error": "image_path, md_path and docx_path are required"}

    initial_state = {
        "image_path": image_path,
        "md_path": md_path,
        "docx_path": docx_path,
        "pdf_path": pdf_path,
        "llm": llm,
    }

    try:
        graph = create_extraction_graph()
        result = graph.invoke(initial_state)
        return result
    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":
    # Ejemplo de uso (requiere llm configurado)
    print(run_extraction("input/example.jpg", "output/example.md", "output/example.docx", "output/example.pdf", llm=None))