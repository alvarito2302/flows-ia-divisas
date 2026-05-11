from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Any, Dict
import os
import uuid
import asyncio
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from src.providers.openai_provider import OpenAILLMProvider
from src.graphs.simple_graph import run_extraction

router = APIRouter()

# Almacenamiento en memoria de jobs (en producción usar Redis/DB)
jobs_store: Dict[str, Dict[str, Any]] = {}

# Thread pool para ejecutar procesamiento en background
executor = ThreadPoolExecutor(max_workers=4)

class RunRequest(BaseModel):
    # opcionales de LLM
    bearer_token: Optional[str] = None
    asset_id: Optional[str] = None
    llm_model: Optional[str] = None
    project_id: Optional[str] = None
    temperature: Optional[float] = 0.0


class JobStatus(BaseModel):
    run_id: str
    status: str  # "queued", "processing", "completed", "failed"
    created_at: str
    updated_at: str
    progress: Optional[str] = None
    error: Optional[str] = None


class JobResult(BaseModel):
    run_id: str
    status: str
    run_dir: str
    files: Dict[str, Any]
    result: Optional[Any] = None
    error: Optional[str] = None


def process_image_job(run_id: str, image_path: str, md_path: str, docx_path: str, 
                      pdf_path: str, llm: Any, run_dir: str):
    """Función que ejecuta el procesamiento en background."""
    try:
        # Actualizar estado a "processing"
        jobs_store[run_id]["status"] = "processing"
        jobs_store[run_id]["updated_at"] = datetime.utcnow().isoformat()
        jobs_store[run_id]["progress"] = "Analizando imagen..."
        
        # Ejecutar el grafo
        result = run_extraction(
            image_path=image_path, 
            md_path=md_path, 
            docx_path=docx_path, 
            pdf_path=pdf_path, 
            llm=llm
        )
        
        # Verificar archivos generados
        files_created = {
            "md_exists": os.path.exists(md_path),
            "docx_exists": os.path.exists(docx_path),
            "pdf_exists": os.path.exists(pdf_path),
            "md_path": md_path if os.path.exists(md_path) else None,
            "docx_path": docx_path if os.path.exists(docx_path) else None,
            "pdf_path": pdf_path if os.path.exists(pdf_path) else None,
        }
        
        # Actualizar con resultado exitoso
        jobs_store[run_id]["status"] = "completed"
        jobs_store[run_id]["updated_at"] = datetime.utcnow().isoformat()
        jobs_store[run_id]["result"] = result
        jobs_store[run_id]["files"] = files_created
        jobs_store[run_id]["run_dir"] = run_dir
        jobs_store[run_id]["progress"] = "Procesamiento completado"
        
    except Exception as e:
        # Actualizar con error
        jobs_store[run_id]["status"] = "failed"
        jobs_store[run_id]["updated_at"] = datetime.utcnow().isoformat()
        jobs_store[run_id]["error"] = str(e)
        jobs_store[run_id]["progress"] = f"Error: {str(e)}"


@router.post("/run", response_model=JobStatus)
async def run_graph(image: UploadFile = File(...),
                    bearer_token: Optional[str] = Form(None),
                    asset_id: Optional[str] = Form(None),
                    llm_model: Optional[str] = Form(None),
                    project_id: Optional[str] = Form(None),
                    temperature: Optional[float] = Form(0.0)):
    """
    Endpoint ASÍNCRONO - Recibe una imagen y retorna inmediatamente con run_id.
    
    El procesamiento se ejecuta en background.
    Usa /api/agent/status/{run_id} para consultar el estado.
    Usa /api/agent/result/{run_id} para obtener los resultados cuando esté listo.
    """
    # Generar run_id único
    run_id = str(uuid.uuid4())
    
    # Preparar directorios y rutas
    base_dir = os.getenv("BASE_OUTPUT_DIR", "output")
    os.makedirs(base_dir, exist_ok=True)
    run_dir = os.path.join(base_dir, f"run_{run_id}")
    os.makedirs(run_dir, exist_ok=True)

    image_path = os.path.join(run_dir, image.filename)
    
    # Guardar imagen
    try:
        contents = await image.read()
        with open(image_path, "wb") as f:
            f.write(contents)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error saving image: {e}")

    md_path = os.path.join(run_dir, os.path.splitext(image.filename)[0] + ".md")
    docx_path = os.path.join(run_dir, os.path.splitext(image.filename)[0] + ".docx")
    pdf_path = os.path.join(run_dir, os.path.splitext(image.filename)[0] + ".pdf")

    # Inicializar LLM
    llm = None
    if bearer_token and asset_id:
        try:
            provider = OpenAILLMProvider(
                bearer_token=bearer_token,
                asset_id=asset_id,
                llm_model=llm_model,
                project_id=project_id,
            )
            llm = provider.get_llm(temperature=temperature)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"LLM init error: {e}")

    # Crear registro del job
    now = datetime.utcnow().isoformat()
    jobs_store[run_id] = {
        "run_id": run_id,
        "status": "queued",
        "created_at": now,
        "updated_at": now,
        "progress": "En cola...",
        "run_dir": run_dir,
        "image_filename": image.filename,
    }
    
    # Ejecutar procesamiento en background
    loop = asyncio.get_event_loop()
    loop.run_in_executor(
        executor,
        process_image_job,
        run_id, image_path, md_path, docx_path, pdf_path, llm, run_dir
    )
    
    # Retornar inmediatamente con run_id
    return JobStatus(
        run_id=run_id,
        status="queued",
        created_at=now,
        updated_at=now,
        progress="Procesamiento iniciado en background"
    )


@router.get("/status/{run_id}", response_model=JobStatus)
async def get_job_status(run_id: str):
    """
    Consulta el estado de un job en ejecución.
    
    Estados posibles:
    - queued: En cola, aún no comenzó
    - processing: Procesando actualmente
    - completed: Completado exitosamente
    - failed: Falló con error
    """
    if run_id not in jobs_store:
        raise HTTPException(status_code=404, detail=f"Job {run_id} not found")
    
    job = jobs_store[run_id]
    return JobStatus(
        run_id=job["run_id"],
        status=job["status"],
        created_at=job["created_at"],
        updated_at=job["updated_at"],
        progress=job.get("progress"),
        error=job.get("error")
    )


@router.get("/result/{run_id}", response_model=JobResult)
async def get_job_result(run_id: str):
    """
    Obtiene el resultado completo de un job.
    
    Solo retorna datos cuando el status es "completed".
    Si aún está procesando, retorna 202 Accepted.
    Si falló, retorna 500 con el error.
    """
    if run_id not in jobs_store:
        raise HTTPException(status_code=404, detail=f"Job {run_id} not found")
    
    job = jobs_store[run_id]
    status = job["status"]
    
    if status == "failed":
        return JSONResponse(
            status_code=500,
            content={
                "run_id": run_id,
                "status": "failed",
                "error": job.get("error", "Unknown error"),
                "run_dir": job.get("run_dir")
            }
        )
    
    if status in ["queued", "processing"]:
        return JSONResponse(
            status_code=202,
            content={
                "run_id": run_id,
                "status": status,
                "progress": job.get("progress", "Processing..."),
                "message": "Job still processing. Poll again in a few seconds."
            }
        )
    
    # Status == "completed"
    return JobResult(
        run_id=run_id,
        status="completed",
        run_dir=job.get("run_dir", ""),
        files=job.get("files", {}),
        result=job.get("result")
    )


@router.get("/jobs")
async def list_jobs(limit: int = 50):
    """Lista todos los jobs recientes (útil para debugging)."""
    jobs_list = list(jobs_store.values())
    # Ordenar por created_at descendente
    jobs_list.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return {"total": len(jobs_list), "jobs": jobs_list[:limit]}


@router.delete("/job/{run_id}")
async def delete_job(run_id: str):
    """Elimina un job del almacenamiento (no borra archivos del disco)."""
    if run_id not in jobs_store:
        raise HTTPException(status_code=404, detail=f"Job {run_id} not found")
    
    del jobs_store[run_id]
    return {"message": f"Job {run_id} deleted", "run_id": run_id}


@router.get("/health")
def health():
    return {
        "status": "ok", 
        "time": datetime.utcnow().isoformat(),
        "active_jobs": len([j for j in jobs_store.values() if j["status"] in ["queued", "processing"]]),
        "total_jobs": len(jobs_store)
    }