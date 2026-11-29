from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import os

BASE_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = BASE_DIR.parent / "frontend"
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "8"))

app = FastAPI(title="AI Marketing Studio", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8000", "http://localhost:8000"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[dict] = Field(default_factory=list, max_length=20)
    product_details: dict = Field(default_factory=dict)

@app.get("/api/health")
async def health():
    return {"status": "ok", "app": "AI Marketing Studio", "version": "0.1.0"}

@app.post("/api/chat")
async def chat(payload: ChatRequest):
    # La integración con el proveedor de IA se añade en el paso 2.
    # No guardamos el mensaje ni el historial en archivos o base de datos.
    raise HTTPException(status_code=503, detail="IA aún no configurada. Continuaremos con la integración de Cloudflare Workers AI.")

@app.post("/api/validate-image")
async def validate_image(file: UploadFile = File(...)):
    allowed = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed:
        raise HTTPException(status_code=415, detail="Formato no permitido. Usa JPG, PNG o WEBP.")
    data = await file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"La imagen supera {MAX_UPLOAD_MB} MB.")
    # Solo validamos en memoria; no escribimos el archivo en disco.
    return {"valid": True, "filename": file.filename, "content_type": file.content_type, "size": len(data)}

if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
