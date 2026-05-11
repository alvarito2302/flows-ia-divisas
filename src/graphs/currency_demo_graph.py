import re
from typing import TypedDict, Optional

from langgraph.graph import StateGraph, START, END

from src.tools.currency_tools import exchange_rate_tool


class CurrencyDemoState(TypedDict):
    """
    Estado del grafo de demo de conversión de divisas.
    """
    user_input: str
    amount: Optional[float]
    from_currency: Optional[str]
    to_currency: Optional[str]
    rate: Optional[float]
    converted_amount: Optional[float]
    result: str
    error: Optional[str]


def _normalize_currency(token: str) -> Optional[str]:
    """
    Normaliza nombres de divisas en español o códigos ISO a códigos ISO.

    Reglas:
    - euro, euros, eur -> EUR
    - yen, yenes, jpy -> JPY
    - dólar, dolares, dólares, usd -> USD
    - libra, libras, gbp -> GBP
    - franco suizo, chf -> CHF
    """
    t = token.strip().lower()

    if t in {"euro", "euros", "eur"}:
        return "EUR"
    if t in {"yen", "yenes", "jpy"}:
        return "JPY"
    if t in {"dolar", "dolares", "dólar", "dólares", "usd"}:
        return "USD"
    if t in {"libra", "libras", "gbp"}:
        return "GBP"
    if t in {"franco suizo", "francos suizos", "chf"}:
        return "CHF"

    # También permitir directamente códigos ISO de 3 letras
    if len(t) == 3 and t.isalpha():
        return t.upper()

    return None


def extract_data(state: CurrencyDemoState) -> CurrencyDemoState:
    """
    Nodo que extrae cantidad, moneda origen y destino a partir de texto natural en español.
    Usa regex y reglas simples.
    """
    text = state.get("user_input", "") or ""
    amount: Optional[float] = None
    from_currency: Optional[str] = None
    to_currency: Optional[str] = None
    error: Optional[str] = None

    # Buscar cantidad numérica (entero o decimal con punto o coma)
    amount_match = re.search(r"(\d+[.,]?\d*)", text)
    if amount_match:
        raw_amount = amount_match.group(1).replace(",", ".")
        try:
            amount = float(raw_amount)
        except ValueError:
            error = "No se ha podido interpretar la cantidad numérica."

    # Normalizar texto para patrones de moneda
    normalized_text = text.lower()

    # Patrones comunes tipo: "convierte 120 euros a yenes"
    # Intentamos detectar "X [moneda_origen] a [moneda_destino]"
    moneda_origen_token = None
    moneda_destino_token = None

    # Buscar patrón simple "moneda1 a moneda2"
    m = re.search(
        r"(euro[s]?|yen(?:es)?|d[oó]lar(?:es)?|libra[s]?|franco suizo|chf|eur|jpy|usd|gbp)\s+a\s+(euro[s]?|yen(?:es)?|d[oó]lar(?:es)?|libra[s]?|franco suizo|chf|eur|jpy|usd|gbp)",
        normalized_text,
    )
    if m:
        moneda_origen_token = m.group(1)
        moneda_destino_token = m.group(2)
    else:
        # Si no encontramos el patrón completo, intentamos encontrar al menos una moneda
        monedas = re.findall(
            r"(euro[s]?|yen(?:es)?|d[oó]lar(?:es)?|libra[s]?|franco suizo|chf|eur|jpy|usd|gbp)",
            normalized_text,
        )
        if len(monedas) >= 2:
            moneda_origen_token = monedas[0]
            moneda_destino_token = monedas[1]
        elif len(monedas) == 1:
            moneda_origen_token = monedas[0]

    if moneda_origen_token:
        from_currency = _normalize_currency(moneda_origen_token)
    if moneda_destino_token:
        to_currency = _normalize_currency(moneda_destino_token)

    # Validaciones básicas
    if amount is None:
        error = error or "No se ha encontrado una cantidad numérica en el texto."
    if not from_currency:
        error = error or "No se ha podido identificar la moneda de origen."
    if not to_currency:
        error = error or "No se ha podido identificar la moneda de destino."

    new_state: CurrencyDemoState = {
        **state,
        "amount": amount,
        "from_currency": from_currency,
        "to_currency": to_currency,
        "error": error,
    }
    return new_state


def get_rate(state: CurrencyDemoState) -> CurrencyDemoState:
    """
    Nodo que obtiene el tipo de cambio usando el tool exchange_rate_tool.
    Si ya existe un error previo, solo propaga el estado.
    """
    if state.get("error"):
        # Si ya hay error, no intentamos llamar al tool
        return state

    from_currency = state.get("from_currency")
    to_currency = state.get("to_currency")
    amount = state.get("amount")

    if not from_currency or not to_currency or amount is None:
        new_error = (
            state.get("error")
            or "Faltan datos para obtener el tipo de cambio (moneda origen/destino o cantidad)."
        )
        return {**state, "error": new_error}

    try:
        tool_result = exchange_rate_tool.invoke(
            {"from_currency": from_currency, "to_currency": to_currency}
        )
        rate = float(tool_result.get("rate"))
        converted_amount = amount * rate

        new_state: CurrencyDemoState = {
            **state,
            "rate": rate,
            "converted_amount": converted_amount,
        }
        return new_state
    except Exception as e:
        return {**state, "error": f"Error al obtener el tipo de cambio: {str(e)}"}


def build_response(state: CurrencyDemoState) -> CurrencyDemoState:
    """
    Nodo que construye una respuesta final clara en español.
    Siempre rellena el campo 'result' con un mensaje entendible.
    """
    amount = state.get("amount")
    from_currency = state.get("from_currency")
    to_currency = state.get("to_currency")
    rate = state.get("rate")
    converted_amount = state.get("converted_amount")
    error = state.get("error")

    if error:
        result_text = f"No se ha podido completar la conversión: {error}"
    elif (
        amount is not None
        and from_currency
        and to_currency
        and rate is not None
        and converted_amount is not None
    ):
        result_text = (
            f"Conversión realizada:\n"
            f"- Cantidad original: {amount:.2f} {from_currency}\n"
            f"- Moneda origen: {from_currency}\n"
            f"- Moneda destino: {to_currency}\n"
            f"- Tipo aplicado: {rate:.6f}\n"
            f"- Cantidad convertida: {converted_amount:.2f} {to_currency}"
        )
    else:
        result_text = (
            "No se ha podido completar la conversión por falta de datos suficientes."
        )

    new_state: CurrencyDemoState = {
        **state,
        "result": result_text,
    }
    return new_state


def create_currency_demo_graph():
    """
    Crea y compila el grafo de demo de conversión de divisas.
    """
    graph = StateGraph(CurrencyDemoState)
    graph.add_node("extract_data", extract_data)
    graph.add_node("get_rate", get_rate)
    graph.add_node("build_response", build_response)

    graph.add_edge(START, "extract_data")
    graph.add_edge("extract_data", "get_rate")
    graph.add_edge("get_rate", "build_response")
    graph.add_edge("build_response", END)

    return graph.compile()


def run_currency_demo_graph(user_input: str) -> CurrencyDemoState:
    """
    Ejecuta el grafo de demo de conversión de divisas a partir de un texto de usuario.
    """
    initial_state: CurrencyDemoState = {
        "user_input": user_input,
        "amount": None,
        "from_currency": None,
        "to_currency": None,
        "rate": None,
        "converted_amount": None,
        "result": "",
        "error": None,
    }

    graph = create_currency_demo_graph()
    final_state = graph.invoke(initial_state)
    return final_state
