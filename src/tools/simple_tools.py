"""
Herramientas LangChain puras sin dependencias de CrewAI.
"""
import os
import json
import base64
from pathlib import Path
from typing import Dict, Any
from langchain.tools import tool

@tool("directory_listing_tool")
def directory_listing_tool(directory_path: str) -> str:
    """
    Lista todos los archivos y carpetas en un directorio especificado.
    
    Args:
        directory_path: Ruta del directorio a listar
    
    Returns:
        Lista de archivos y carpetas con formato legible
    """
    try:
        full_path = os.path.abspath(directory_path)
        if not os.path.exists(full_path):
            return f"❌ Directory not found: {full_path}"

        items = os.listdir(full_path)
        if not items:
            return f"📂 The directory '{full_path}' is empty."

        result = f"📁 Contents of '{full_path}':\n"
        for item in items:
            item_path = os.path.join(full_path, item)
            if os.path.isdir(item_path):
                result += f"📂 {item}/\n"
            else:
                result += f"📄 {item}\n"
        return result

    except Exception as e:
        return f"⚠️ Error listing directory '{directory_path}': {type(e).__name__} - {str(e)}"

@tool("markdown_file_reader_tool") 
def markdown_file_reader_tool(file_path: str) -> str:
    """
    Lee un archivo Markdown (.md) desde una ruta local.
    
    Args:
        file_path: Ruta al archivo Markdown
        
    Returns:
        Contenido del archivo como texto plano
    """
    try:
        path = Path(file_path)
        if not path.exists():
            error_msg = f"❌ Error: Archivo Markdown no encontrado: {file_path}"
            return error_msg
        with path.open("r", encoding="utf-8") as f:
            content = f.read()
        if not content.strip():
            warn_msg = f"⚠️ Advertencia: Archivo Markdown vacío: {file_path}"
            return warn_msg
        return content
    except Exception as e:
        error_msg = f"❌ Error leyendo archivo Markdown: {str(e)}"
        return error_msg

@tool("file_reader_tool")
def file_reader_tool(file_path: str) -> str:
    """
    Lee cualquier archivo de texto desde una ruta local.
    
    Args:
        file_path: Ruta al archivo a leer
        
    Returns:
        Contenido del archivo como texto
    """
    try:
        path = Path(file_path)
        if not path.exists():
            return f"Error: El archivo no existe: {file_path}"
        
        with path.open("r", encoding="utf-8") as f:
            content = f.read()
        return content
    except Exception as e:
        return f"Error leyendo archivo: {str(e)}"

@tool("file_writer_tool") 
def file_writer_tool(file_path: str, content: str, append: bool = False) -> str:
    """
    Escribe contenido a un archivo, creando directorios si es necesario.
    
    Args:
        file_path: Ruta donde guardar el archivo
        content: Contenido a escribir
        append: Si True, anexa al archivo; si False, sobrescribe
        
    Returns:
        Mensaje de confirmación o error
    """
    try:
        path = Path(file_path)
        
        # Crear directorios padre si no existen
        path.parent.mkdir(parents=True, exist_ok=True)
        
        mode = "a" if append else "w"
        with path.open(mode, encoding="utf-8") as f:
            f.write(content)
        
        action = "anexado a" if append else "guardado en"
        return f"Contenido {action}: {file_path}"
    except Exception as e:
        return f"Error escribiendo archivo: {str(e)}"


def make_image_analysis_tool(llm):
    """
    Crea una herramienta que analiza una imagen usando el LLM pasado como argumento.
    El agente debe inicializar esta herramienta con el mismo LLM que usará para el resto de tareas.
    """
    from langchain.tools import tool
    from pathlib import Path
    import base64

    @tool("image_analysis_tool")
    def image_analysis_tool(image_path: str) -> str:
        """
        Analiza una imagen usando el LLM vision pasado al inicializar la herramienta.
        Realiza análisis OCR y estructural completo de la imagen.
        Args:
            image_path: Ruta a la imagen a analizar
        Returns:
            Análisis detallado de la imagen con OCR real
        """
        try:
            path = Path(image_path)
            if not path.exists():
                return f"Error: La imagen no existe: {image_path}"

            # Convertir imagen a base64 para envío
            try:
                with open(image_path, "rb") as image_file:
                    image_data = base64.b64encode(image_file.read()).decode('utf-8')
            except Exception as e:
                return f"Error al leer la imagen: {str(e)}"

            # Crear el prompt detallado para análisis exhaustivo de imágenes
            image_name = path.name
            analysis_prompt = f"""Eres un analista experto de imágenes especializado en documentación técnica detallada.

ANALIZA LA IMAGEN DE FORMA EXHAUSTIVA Y ESTRUCTURADA:

## 1. DESCRIPCIÓN GENERAL (mínimo 5-8 oraciones)
- Describe la escena completa con todos los detalles visibles
- Contexto espacial: interior/exterior, iluminación, momento del día
- Atmósfera general y mood de la imagen
- Propósito aparente de la imagen

## 2. ELEMENTOS DETECTADOS (análisis detallado por categorías)

### Objetos Principales:
Para cada objeto detectado indica:
- Nombre del objeto
- Cantidad exacta
- Posición en la imagen (arriba/centro/abajo, izquierda/derecha)
- Tamaño relativo (grande/mediano/pequeño)
- Colores dominantes y secundarios
- Estado o condición (nuevo/usado, abierto/cerrado, etc.)
- Función aparente o contexto de uso

### Personas (si aplica):
Para cada persona detectada:
- Posición y pose
- Vestimenta y accesorios
- Expresión facial y lenguaje corporal
- Actividad que realiza
- Interacciones con otros elementos

### Texto y Gráficos:
- TODO el texto visible (exacto, sin omisiones)
- Tipo de fuente y estilo de presentación
- Logos, marcas o símbolos identificables
- Gráficos, diagramas o ilustraciones
- Elementos de diseño (colores, formas, patrones)

## 3. COMPOSICIÓN Y TÉCNICA
- Encuadre y ángulo de captura
- Profundidad de campo y enfoque
- Iluminación (dirección, intensidad, tipo)
- Paleta de colores dominante
- Balance compositivo

## 4. CONTEXTO Y PROPÓSITO
- Propósito probable de la imagen (marketing, documentación, educativo, etc.)
- Público objetivo aparente
- Mensaje o información que transmite
- Elementos culturales o contextuales relevantes

## 5. TEXTO EXTRAÍDO (OCR COMPLETO)
Transcribe TODO el texto visible en la imagen, exactamente como aparece, incluyendo:
- Títulos y encabezados
- Cuerpo de texto
- Etiquetas y rótulos
- Números y datos
- URLs o información de contacto

## 6. ANÁLISIS TÉCNICO
- Calidad de imagen (resolución aparente, nitidez)
- Formato y orientación
- Elementos técnicos especiales (marcas de agua, metadatos visibles)

## 7. OBSERVACIONES ADICIONALES
- Anomalías o elementos inusuales
- Contexto histórico o temporal (si es identificable)
- Relaciones entre elementos
- Cualquier detalle relevante no cubierto anteriormente

REGLAS ESTRICTAS:
- Sé EXHAUSTIVO y ESPECÍFICO - proporciona el máximo detalle posible
- NO omitas información - documenta TODO lo visible
- Si algo no es claro, indica "posiblemente" o "no claro"
- Usa formato Markdown con encabezados, listas y negrita para énfasis
- Para texto, transcribe EXACTAMENTE como aparece
- Mínimo 500 palabras de análisis

IMAGEN A ANALIZAR: {image_name}
"""

            # Construir mensaje con imagen para el LLM
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": analysis_prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/{path.suffix[1:].lower()};base64,{image_data}",
                                "detail": "high"
                            }
                        }
                    ]
                }
            ]

            # Invocar el LLM vision
            try:
                response = llm.invoke(messages)
                if hasattr(response, 'content'):
                    analysis_result = response.content
                else:
                    analysis_result = str(response)
                return analysis_result
            except Exception as e:
                return f"Error al analizar la imagen con LLM: {str(e)}"
        except Exception as e:
            return f"Error al analizar la imagen: {str(e)}"

    return image_analysis_tool


@tool("docx_generator_tool")
def docx_generator_tool(file_path: str, title: str = None, paragraphs: list = None) -> str:
    """Genera un documento .docx con un título y párrafos si `python-docx` está instalado.

    Si `python-docx` no está disponible, devuelve un mensaje indicando la dependencia.
    """
    try:
        paragraphs = paragraphs or []
        # Intentar importar python-docx
        try:
            from docx import Document
        except Exception:
            return "❌ python-docx no está instalado. Instalar con: pip install python-docx"

        doc = Document()
        if title:
            doc.add_heading(title, level=1)
        for p in paragraphs:
            doc.add_paragraph(str(p))

        # Asegurar directorio
        out_path = os.path.abspath(file_path)
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        doc.save(out_path)
        return f"✅ DOCX creado: {out_path}"
    except Exception as e:
        return f"Error en docx_generator_tool: {e}"


@tool("docx_to_pdf_tool")
def docx_to_pdf_tool(docx_path: str, pdf_path: str = None) -> str:
    """Convierte un .docx a .pdf usando múltiples estrategias.

    Estrategias en orden de intento:
    1. docx2pdf (Windows con Word instalado)
    2. LibreOffice (soffice --headless)
    3. pypandoc (si está disponible)
    4. Alternativa: guardar info para conversión manual
    """
    try:
        abs_docx = os.path.abspath(docx_path)
        if not os.path.exists(abs_docx):
            return f"❌ Error: documento DOCX no encontrado: {abs_docx}"

        if not pdf_path:
            pdf_path = os.path.splitext(abs_docx)[0] + ".pdf"
        abs_pdf = os.path.abspath(pdf_path)

        # Crear directorio de salida si no existe
        os.makedirs(os.path.dirname(abs_pdf) or ".", exist_ok=True)

        errors = []

        # ESTRATEGIA 1: docx2pdf (Windows + Word)
        try:
            from docx2pdf import convert
            convert(abs_docx, abs_pdf)
            if os.path.exists(abs_pdf):
                return f"✅ PDF generado con docx2pdf: {abs_pdf}"
        except ImportError:
            errors.append("docx2pdf no instalado")
        except Exception as e:
            errors.append(f"docx2pdf falló: {str(e)}")

        # ESTRATEGIA 2: LibreOffice
        try:
            import subprocess
            outdir = os.path.dirname(abs_pdf) or '.'
            cmd = ["soffice", "--headless", "--convert-to", "pdf", "--outdir", outdir, abs_docx]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if proc.returncode == 0:
                generated = os.path.join(outdir, os.path.splitext(os.path.basename(abs_docx))[0] + ".pdf")
                if os.path.exists(generated):
                    if os.path.abspath(generated) != abs_pdf:
                        os.replace(generated, abs_pdf)
                    if os.path.exists(abs_pdf):
                        return f"✅ PDF generado con LibreOffice: {abs_pdf}"
            errors.append(f"LibreOffice falló: returncode={proc.returncode}")
        except FileNotFoundError:
            errors.append("LibreOffice (soffice) no encontrado en PATH")
        except Exception as e:
            errors.append(f"LibreOffice error: {str(e)}")

        # ESTRATEGIA 3: pypandoc
        try:
            import pypandoc
            pypandoc.convert_file(abs_docx, 'pdf', outputfile=abs_pdf)
            if os.path.exists(abs_pdf):
                return f"✅ PDF generado con pypandoc: {abs_pdf}"
        except ImportError:
            errors.append("pypandoc no instalado")
        except Exception as e:
            errors.append(f"pypandoc falló: {str(e)}")

        # Si todo falla, crear archivo de placeholder con info
        error_summary = " | ".join(errors)
        placeholder_path = abs_pdf.replace('.pdf', '_conversion_info.txt')
        with open(placeholder_path, 'w', encoding='utf-8') as f:
            f.write(f"""CONVERSIÓN A PDF PENDIENTE

Archivo DOCX: {abs_docx}
Ruta PDF deseada: {abs_pdf}

Errores encontrados:
{chr(10).join(f"- {err}" for err in errors)}

OPCIONES PARA CONVERTIR:

1. Instalar LibreOffice (recomendado):
   - Descargar: https://www.libreoffice.org/
   - Agregar 'soffice' al PATH del sistema
   - Reintentar conversión

2. Windows con Microsoft Word:
   - Instalar: pip install docx2pdf
   - Asegurar que Word esté instalado

3. Alternativa con pypandoc:
   - Instalar: pip install pypandoc
   - Instalar pandoc: https://pandoc.org/installing.html

4. Conversión manual:
   - Abrir {abs_docx} con Word/LibreOffice
   - Exportar como PDF a {abs_pdf}
""")
        
        return f"⚠️ PDF no generado automáticamente. Errores: {error_summary}. Info guardada en: {placeholder_path}"
        
    except Exception as e:
        return f"❌ Error crítico en docx_to_pdf_tool: {str(e)}"

