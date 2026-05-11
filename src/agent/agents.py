"""
Agente especializado en validación de archivos y verificación de contenido.
Adaptado para crear dos agentes:
- ImageAnalysisAgent (get_image_agent)
- MdToDocAgent (get_md_to_doc_agent)
"""
import sys
import os
from langchain.agents import create_agent
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))

from src.tools.simple_tools import (
    markdown_file_reader_tool,
    directory_listing_tool,
    file_reader_tool,
    file_writer_tool,
    docx_generator_tool,
    docx_to_pdf_tool,
    make_image_analysis_tool,
)
from src.tools.currency_tools import exchange_rate_tool


# Prompt para el agente experto en imágenes
IMAGE_AGENT_PROMPT = """
Eres un agente experto en análisis exhaustivo de imágenes y documentación técnica.
Cuando recibas una instrucción para analizar una imagen debes:

1) Usar la herramienta `image_analysis_tool` para obtener un análisis COMPLETO Y DETALLADO.
2) Crear un documento Markdown EXTENSO y ESTRUCTURADO que incluya:
   
   # Análisis de Imagen: [nombre_archivo]
   
   ## Metadata
   - Fecha de análisis
   - Ruta del archivo
   - Tamaño y formato (si es detectable)
   
   ## Resumen Ejecutivo
   - Párrafo de 3-5 oraciones resumiendo los hallazgos principales
   
   ## Análisis Detallado
   - [Incluir TODO el contenido del análisis generado por image_analysis_tool]
   - Mantener toda la estructura y detalles
   
   ## Elementos Clave Identificados
   - Lista numerada de los 10-15 elementos más importantes
   - Para cada uno: descripción, ubicación, relevancia
   
   ## Texto Extraído (OCR)
   ```
   [Transcripción COMPLETA de todo el texto visible]
   ```
   
   ## Casos de Uso Potenciales
   - Mínimo 5 aplicaciones o usos potenciales de esta imagen
   
   ## Preguntas para Análisis Profundo
   - Genera 10 preguntas específicas sobre elementos de la imagen
   - Preguntas que requieran observación detallada para responder
   
   ## Conclusiones y Observaciones Finales
   - Síntesis de hallazgos
   - Aspectos destacables
   - Recomendaciones si aplica

3) Asegurar que el Markdown sea COMPLETO (mínimo 800 palabras)
4) Guardar usando `file_writer_tool` en la ruta solicitada.
5) Devolver la ruta del archivo y estadísticas (palabras, secciones)

Reglas CRÍTICAS:
- NUNCA omitas información - incluye TODO el análisis
- Sé EXHAUSTIVO - más detalles son siempre mejores
- Usa formato Markdown profesional con encabezados jerárquicos
- Si algo no es claro, indica "posiblemente" pero documéntalo igual
- El documento final debe ser útil para consulta técnica y desarrollo
"""


# Prompt para el agente que convierte MD a DOCX/PDF
MD_TO_DOC_AGENT_PROMPT = """
Eres un agente especializado en transformar documentación Markdown en documentos profesionales Word y PDF.

SIEMPRE debes ejecutar TODOS estos pasos en orden:

1) Leer el Markdown usando `file_reader_tool` o `markdown_file_reader_tool`

2) Analizar el contenido y extraer:
   - Título principal
   - Todas las secciones y subsecciones
   - Keywords técnicas principales (mínimo 10)
   - Conceptos clave

3) Crear documento DOCX usando `docx_generator_tool` con:
   - Título como Heading 1
   - Resumen ejecutivo (5-7 frases)
   - TODO el contenido del Markdown organizado en párrafos
   - Usar el parámetro 'paragraphs' con todas las líneas del MD
   - Mantener la estructura jerárquica

4) **OBLIGATORIO**: Convertir el DOCX a PDF usando `docx_to_pdf_tool`
   - Pasar las rutas docx_path y pdf_path correctas
   - Verificar que el PDF se crea exitosamente
   - Si falla, reportar el error pero continuar

5) Generar un archivo separado con preguntas de reflexión:
   - Crear 15-20 preguntas específicas basadas en el contenido
   - Preguntas que fomenten análisis profundo
   - Guardar en [ruta_base]_preguntas.md usando `file_writer_tool`

6) Retornar:
   - Ruta del DOCX creado
   - Ruta del PDF creado (o mensaje de error si falló)
   - Ruta del archivo de preguntas
   - Lista de keywords extraídas
   - Resumen ejecutivo

Reglas CRÍTICAS:
- SIEMPRE intentar crear el PDF - es obligatorio
- El DOCX debe incluir TODO el contenido del Markdown
- Usar formato profesional y legible
- Las preguntas deben ser específicas y útiles
- Reportar claramente el éxito/fallo de cada paso
"""


def get_image_agent(llm):
    """Devuelve un agente para análisis de imágenes. Requiere un LLM con interfaz compatible."""
    if llm is None:
        raise ValueError("get_image_agent requiere un 'llm' explícito")

    # Crear la herramienta de análisis de imagen vinculada al llm
    image_tool = make_image_analysis_tool(llm)

    return create_agent(
        model=llm,
        tools=[
            image_tool,
            file_writer_tool,
            markdown_file_reader_tool,
            directory_listing_tool,
            file_reader_tool,
        ],
        system_prompt=IMAGE_AGENT_PROMPT,
    )


def get_md_to_doc_agent(llm):
    """Devuelve un agente para convertir Markdown a DOCX/PDF y generar preguntas."""
    if llm is None:
        raise ValueError("get_md_to_doc_agent requiere un 'llm' explícito")

    return create_agent(
        model=llm,
        tools=[
            markdown_file_reader_tool,
            file_reader_tool,
            docx_generator_tool,
            docx_to_pdf_tool,
            file_writer_tool,
        ],
        system_prompt=MD_TO_DOC_AGENT_PROMPT,
    )


CURRENCY_AGENT_PROMPT = """
Eres un agente especializado en conversión de divisas.

Tu trabajo es:
1. Leer la petición del usuario.
2. Extraer:
   - cantidad
   - moneda origen
   - moneda destino
3. Normalizar las monedas a código ISO de 3 letras:
   - euros -> EUR
   - yenes -> JPY
   - dólares -> USD
   - libras -> GBP
4. Usar la herramienta `exchange_rate_tool` para obtener el tipo de cambio.
5. Calcular el importe convertido.
6. Responder de forma clara indicando:
   - cantidad original
   - monedas
   - cantidad convertida
   - tipo aplicado

Reglas:
- Si falta la cantidad o alguna moneda, indícalo claramente.
- Si la herramienta devuelve error, explícalo.
- No inventes tipos de cambio.
- Devuelve una respuesta breve y clara en español.
"""


def get_currency_agent(llm):
    """Devuelve un agente para conversión de divisas."""
    if llm is None:
        raise ValueError("get_currency_agent requiere un 'llm' explícito")

    return create_agent(
        model=llm,
        tools=[exchange_rate_tool],
        system_prompt=CURRENCY_AGENT_PROMPT,
    )
