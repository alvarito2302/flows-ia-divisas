from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from src.graphs.currency_demo_graph import run_currency_demo_graph


router = APIRouter()


class CurrencyDemoRequest(BaseModel):
    """
    Petición de demo de conversión de divisas.
    Recibe una instrucción en texto natural en español.
    """
    user_input: str


@router.post("/convert-demo")
def convert_currency_demo(request: CurrencyDemoRequest):
    """
    Endpoint de demo para conversión de divisas.

    Ejemplo de body:
    {
      "user_input": "convierte 120 euros a yenes y dime el tipo aplicado"
    }
    """
    try:
        state = run_currency_demo_graph(request.user_input)

        return {
            "ok": True,
            "result": state.get("result"),
            "amount": state.get("amount"),
            "from_currency": state.get("from_currency"),
            "to_currency": state.get("to_currency"),
            "rate": state.get("rate"),
            "converted_amount": state.get("converted_amount"),
            "error": state.get("error"),
        }
    except HTTPException:
        # Repropagar HTTPException si se lanza explícitamente
        raise
    except Exception as e:
        # Cualquier otro error se devuelve como 500
        raise HTTPException(status_code=500, detail=str(e))
