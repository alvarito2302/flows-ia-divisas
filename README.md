# FLOWS-IA - Demo de conversión de divisas con FastAPI y LangGraph

## Descripción breve

Este proyecto es una demo de agentes construida con **FastAPI** y **LangGraph**.  
Incluye ejemplos de procesamiento de instrucciones en lenguaje natural y, en particular, una **demo funcional de conversión de divisas** que consulta una API pública de tipos de cambio y expone un endpoint REST, además de un frontend HTML muy sencillo para hacer pruebas visuales.

## Arquitectura resumida

- **Backend**:
  - Framework: **FastAPI**
  - Orquestación de agentes: **LangGraph**
  - Tools: funciones especializadas (por ejemplo, `exchange_rate_tool`) que el grafo utiliza para consultar APIs externas.
- **Frontend demo**:
  - Un único HTML estático (`frontend/currency_demo.html`) con **HTML + CSS + JavaScript nativo**, sin frameworks.
  - Consume el endpoint `POST /api/currency/convert-demo`.
- **Infraestructura**:
  - Punto de entrada FastAPI en `src/api/app.py`.
  - Rutas organizadas en `src/api/routers/`.
  - Grafos de LangGraph en `src/graphs/`.
  - Tools reutilizables en `src/tools/`.

## Estructura del proyecto

Estructura principal relevante para la entrega en GitHub:

```text
.
├── .gitignore
├── README.md
├── pyproject.toml
├── requirements.txt
├── frontend/
│   └── currency_demo.html          # Frontend demo para conversión de divisas
├── src/
│   ├── api/
│   │   ├── app.py                  # Aplicación FastAPI (punto de entrada)
│   │   ├── __init__.py
│   │   └── routers/
│   │       ├── agent_graph.py      # Router para el grafo de agentes
│   │       ├── currency_router.py  # (Si existe) Router real de divisas
│   │       └── currency_demo_router.py  # Router demo de conversión de divisas
│   ├── graphs/
│   │   ├── __init__.py
│   │   ├── simple_graph.py
│   │   ├── currency_graph.py       # Grafo de agente de divisas (si aplica)
│   │   └── currency_demo_graph.py  # Grafo demo de conversión de divisas
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── simple_tools.py
│   │   └── currency_tools.py       # Tool de consulta de tipo de cambio (Frankfurter)
│   ├── providers/
│   │   ├── __init__.py
│   │   └── openai_provider.py      # Provider LLM (para otras partes del proyecto)
│   └── agent/
│       ├── __init__.py
│       └── agents.py
├── flujo_flows/
│   └── Ejemplos_v3.0.0_export.deptapp   # Exportado de FLOWS (ver sección export)
└── imagenes_ejemplo/
    ├── fruteria.jpg
    ├── kids-playground-with-slide-swing-sandbox-and-toys-cartoon-landscape-vector.jpg
    └── tienda.jpg
```

Además se crean las carpetas lógicas:

- `docs/` : documentación y capturas (ver más abajo).
- `export/` : exportados de FLOWS.

## Requisitos

- **Python 3.10+** (recomendado)
- Entorno virtual (opcional pero recomendado), por ejemplo `.venv/`
- Dependencias listadas en `pyproject.toml` o `requirements.txt`, típicamente:
  - `fastapi`
  - `uvicorn`
  - `langgraph`
  - `langchain-core`
  - `requests`
  - `python-dotenv`

Instalación típica con `pip`:

```bash
pip install -r requirements.txt
```

(o usando la gestión que definas con `pyproject.toml`).

## Cómo ejecutar el backend

Desde la raíz del proyecto:

```bash
python -m uvicorn src.api.app:app --reload
```

Esto levantará el servidor FastAPI en:

- `http://127.0.0.1:8000`

Asegúrate de que las variables de entorno necesarias (por ejemplo, modelos LLM para otras partes del proyecto) estén definidas en `.env` si son requeridas por otros módulos.  
Para la **demo de conversión de divisas**, se usa una API pública (Frankfurter) y no necesita credenciales propias.

## Cómo probar el endpoint en Swagger

Con el backend arrancado:

1. Abre en el navegador:

   ```text
   http://127.0.0.1:8000/docs
   ```

2. Localiza el endpoint:

   ```text
   POST /api/currency/convert-demo
   ```

3. Usa como body de ejemplo:

   ```json
   {
     "user_input": "convierte 120 euros a yenes y dime el tipo aplicado"
   }
   ```

4. Ejecuta la petición desde Swagger y revisa la respuesta, que incluirá:
   - `ok`
   - `result` (texto claro en español)
   - `amount`
   - `from_currency`
   - `to_currency`
   - `rate`
   - `converted_amount`
   - `error` (si aplica)

## Cómo abrir el frontend demo

1. Asegúrate de que el backend está ejecutándose en:

   ```text
   http://127.0.0.1:8000
   ```

2. Abre el archivo HTML:

   ```text
   frontend/currency_demo.html
   ```

   Opciones:
   - Doble click desde el explorador de archivos.
   - Desde VS Code: botón derecho sobre `frontend/currency_demo.html` → “Reveal in File Explorer” y luego abrir con el navegador.

3. En la página verás:
   - Un título “Demo conversor de divisas”.
   - Un campo de texto con el valor por defecto:
     ```text
     convierte 120 euros a yenes y dime el tipo aplicado
     ```
   - Un botón **Convertir**.
   - Zona de resultado y zona de error.

4. Al pulsar **Convertir**:
   - Se realiza un `fetch` a `POST http://127.0.0.1:8000/api/currency/convert-demo`.
   - Se muestra:
     - Resultado textual.
     - Cantidad original.
     - Moneda origen.
     - Moneda destino.
     - Tipo aplicado.
     - Cantidad convertida.
   - Si hay errores (por ejemplo, de red o extracción), se muestran claramente en la zona de error.

## Archivos principales creados/modificados

- **Backend / lógica de demo de divisas**
  - `src/tools/currency_tools.py`  
    Tool `exchange_rate_tool` que consulta la API pública de Frankfurter.
  - `src/graphs/currency_demo_graph.py`  
    Grafo `CurrencyDemoState` con nodos:
    - `extract_data` (regex y reglas simples para extraer cantidad y monedas).
    - `get_rate` (llama al tool de tipo de cambio).
    - `build_response` (construye respuesta en español).
  - `src/api/routers/currency_demo_router.py`  
    Router FastAPI con `POST /api/currency/convert-demo`.

- **Backend / configuración de aplicación**
  - `src/api/app.py`  
    - Registro de routers existentes (incluyendo el router demo de divisas).
    - Middleware CORS para permitir llamadas desde el frontend HTML en local.

- **Frontend demo**
  - `frontend/currency_demo.html`  
    - HTML + CSS + JavaScript nativo.
    - Interfaz mínima en español para probar el flujo completo.

- **Organización para Git**
  - `.gitignore`  
    Exclusión de entornos virtuales, cachés, archivos de entorno y configuración de IDE.
  - `README.md` (este archivo).  
  - `docs/README_docs.md` (si se ha creado) para centralizar documentación/capturas.
  - `export/README_export.md` (si se ha creado) para centralizar exportados de FLOWS.

## Demo funcional de conversión de divisas

La demo de conversión de divisas implementa un flujo realista:

- Entrada: frase en español, por ejemplo:
  ```text
  convierte 120 euros a yenes y dime el tipo aplicado
  ```
- El grafo:
  - Extrae cantidad, moneda origen y moneda destino.
  - Llama a la API pública de tipos de cambio (Frankfurter) mediante un tool (`exchange_rate_tool`).
  - Calcula la cantidad convertida.
  - Devuelve un mensaje claro en español y los valores numéricos asociados.
- Exposición:
  - Endpoint REST en FastAPI (`POST /api/currency/convert-demo`).
  - Frontend HTML de prueba (`frontend/currency_demo.html`).

Esta estructura permite enseñar, con capturas de Swagger y del frontend, una **demo completa de agente + grafo + tools externos** lista para ser publicada en GitHub.
