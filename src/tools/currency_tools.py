import requests
import urllib3
from typing import Dict, Any
from langchain_core.tools import tool

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


@tool
def exchange_rate_tool(from_currency: str, to_currency: str) -> Dict[str, Any]:
    """
    Tool para obtener el tipo de cambio entre dos divisas usando la API pública de Frankfurter.

    Args:
        from_currency: Código ISO de la divisa origen (por ejemplo, "EUR").
        to_currency: Código ISO de la divisa destino (por ejemplo, "JPY").

    Returns:
        Un diccionario con:
            - from_currency
            - to_currency
            - rate

    Raises:
        Exception: Si la llamada a la API falla o la respuesta no es válida.
    """
    url = "https://api.frankfurter.app/latest"
    params = {"from": from_currency, "to": to_currency}

    try:
        response = requests.get(url, params=params, timeout=10, verify=False)
        response.raise_for_status()
        data = response.json()

        rates = data.get("rates") or {}
        rate = rates.get(to_currency)
        if rate is None:
            raise Exception(
                f"No se encontró tipo de cambio de {from_currency} a {to_currency} en la respuesta de la API."
            )

        return {
            "from_currency": from_currency,
            "to_currency": to_currency,
            "rate": float(rate),
        }
    except Exception as e:
        raise Exception(f"Error al obtener el tipo de cambio: {str(e)}")
