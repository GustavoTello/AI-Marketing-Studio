
import base64
import io
import json
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError

# --------------------------------------------------
# CONFIGURACION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]
FRONTEND_DIR = BASE_DIR.parent / "frontend"

load_dotenv(BASE_DIR / ".env")

ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
TEXT_MODEL = os.getenv(
    "TEXT_MODEL",
    "@cf/google/gemma-4-26b-a4b-it"
).strip()
IMAGE_MODEL = os.getenv(
    "IMAGE_MODEL",
    "@cf/black-forest-labs/flux-2-klein-4b"
).strip()

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "8"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024

API_BASE = (
    f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai"
)

app = FastAPI(
    title="AI Marketing Studio",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:8000",
        "http://localhost:8000"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"]
)


# --------------------------------------------------
# VALIDACION Y PREPARACION DE IMAGEN
# --------------------------------------------------

async def prepare_image(file: UploadFile):
    allowed = {
        "image/jpeg",
        "image/png",
        "image/webp"
    }

    if file.content_type not in allowed:
        raise HTTPException(
            status_code=415,
            detail="Formato no permitido. Usa JPG, PNG o WEBP."
        )

    raw = await file.read(MAX_UPLOAD_BYTES + 1)

    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"La imagen supera el limite de {MAX_UPLOAD_MB} MB."
        )

    try:
        with Image.open(io.BytesIO(raw)) as original:
            original.verify()

        with Image.open(io.BytesIO(raw)) as original:
            original = original.convert("RGB")
            original.thumbnail((512, 512))

            output = io.BytesIO()
            original.save(
                output,
                format="JPEG",
                quality=90,
                optimize=True
            )

            return output.getvalue()

    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(
            status_code=415,
            detail="El archivo no contiene una imagen valida."
        )


# --------------------------------------------------
# GENERACION DE TEXTO CON GEMMA
# --------------------------------------------------

async def generate_ad_text(message, history):
    if not ACCOUNT_ID or not API_TOKEN:
        raise HTTPException(
            status_code=500,
            detail="Falta configurar la conexion con Cloudflare en el archivo .env."
        )
    system_prompt = """
Eres un experto profesional en marketing digital y publicidad.

Tu trabajo es crear anuncios atractivos para redes sociales.

Responde siempre en espanol.

Devuelve exclusivamente un objeto JSON valido, sin Markdown ni explicaciones fuera del JSON.

Utiliza exactamente estas propiedades:

{
  "title": "Titulo publicitario",
  "description": "Texto atractivo para publicar",
  "benefits": [
    "Beneficio respaldado por informacion real"
  ],
  "cta": "Llamada a la accion",
  "image_prompt": "Descripcion visual detallada para generar una imagen publicitaria"
}

REGLAS OBLIGATORIAS:

1. No inventes precios, descuentos, promociones, marcas ni datos del producto.
2. No inventes materiales, ingredientes, componentes, calidad, durabilidad, garantia, certificaciones ni resultados.
3. No afirmes que el producto esta disponible, tiene envio o entrega inmediata si el usuario no lo confirma.
4. Utiliza unicamente informacion proporcionada por el usuario o caracteristicas claramente identificables en la fotografia.
5. Una fotografia permite describir aspectos visuales, como color, forma y presentacion. No permite confirmar materiales, calidad ni funcionamiento.
6. Si no existen tres beneficios comprobables, devuelve solamente los beneficios que puedas respaldar. Si no hay ninguno, utiliza una lista vacia.
7. Puedes utilizar lenguaje creativo y emocional, pero no conviertas opiniones en afirmaciones factuales.
8. Adapta el estilo al canal solicitado: Instagram visual y emocional, Facebook descriptivo y comercial, WhatsApp directo y cercano.
9. Conserva la identidad visual del producto en image_prompt. No agregues marcas, etiquetas, accesorios ni caracteristicas inexistentes.
10. No incluyas textos, precios ni logotipos inventados dentro de la imagen.
11. El anuncio debe ser profesional, claro y natural.
12. No solicites datos sensibles.

Devuelve siempre JSON valido con todas las propiedades indicadas.

"""

    messages = [
        {"role": "system", "content": system_prompt}
    ]

    for item in history[-12:]:
        if not isinstance(item, dict):
            continue

        role = item.get("role")
        content = item.get("content")

        if role in ("user", "assistant") and isinstance(content, str):
            messages.append({
                "role": role,
                "content": content[:4000]
            })

    messages.append({
        "role": "user",
        "content": message
    })

    payload = {
        "model": TEXT_MODEL,
        "messages": messages,
        "max_completion_tokens": 1024,
        "temperature": 0.7,
        "chat_template_kwargs": {
            "enable_thinking": False
        }
    }

    headers = {
        "Authorization": f"Bearer {API_TOKEN}",
        "Content-Type": "application/json"
    }

    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(
                f"{API_BASE}/v1/chat/completions",
                headers=headers,
                json=payload
            )

        response.raise_for_status()
        result = response.json()

        content = result["choices"][0]["message"]["content"]

        if not content:
            raise ValueError("La IA no devolvio contenido.")

        cleaned = content.strip()

        if cleaned.startswith("```"):
            cleaned = cleaned.replace("```json", "", 1)
            cleaned = cleaned.replace("```", "").strip()

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            data = {
                "title": "Tu nuevo anuncio",
                "description": content,
                "benefits": [],
                "cta": "Conoce mas",
                "image_prompt": message
            }

        if not isinstance(data, dict):
            raise ValueError("Formato de respuesta incorrecto.")

        title = str(data.get("title", "Tu nuevo anuncio"))
        description = str(data.get("description", ""))
        benefits = data.get("benefits", [])
        cta = str(data.get("cta", "Conoce mas"))
        image_prompt = str(data.get("image_prompt", message))

        if not isinstance(benefits, list):
            benefits = []

        benefits = [
            str(item)[:300]
            for item in benefits[:5]
        ]

        ad_copy = (
            f"{title}\n\n"
            f"{description}\n\n"
            + (
                "Beneficios:\n"
                + "\n".join(f"• {item}" for item in benefits)
                + "\n\n"
                if benefits else ""
            )
            + f"{cta}"
        )

        return {
            "title": title,
            "ad_copy": ad_copy,
            "image_prompt": image_prompt
        }

    except httpx.HTTPStatusError as error:
        try:
            cloudflare_error = error.response.json()
            error_message = cloudflare_error.get("errors", [])
            error_message = str(error_message)[:500]
        except (ValueError, TypeError):
            error_message = "Respuesta de error no disponible."

        raise HTTPException(
            status_code=502,
            detail=(
                f"Error de Cloudflare HTTP "
                f"{error.response.status_code}: "
                f"{error_message}"
            )
        )

    except (httpx.RequestError, ValueError, TypeError) as error:
        raise HTTPException(
            status_code=502,
            detail=(
                "No se pudo procesar la imagen: "
                f"{type(error).__name__}"
            )
        )


# --------------------------------------------------
# GENERACION DE IMAGEN CON FLUX
# --------------------------------------------------

async def generate_image(prompt, reference_image=None):
    fields = {
        "prompt": (
            prompt
            + ". Professional commercial advertising photography, "
              "high quality composition, realistic product presentation."
        ),
        "width": "1024",
        "height": "1024",
        "guidance": "4"
    }

    files = {
        key: (None, value)
        for key, value in fields.items()
    }

    if reference_image:
        files["input_image_0"] = (
            "producto.jpg",
            reference_image,
            "image/jpeg"
        )

    headers = {
        "Authorization": f"Bearer {API_TOKEN}"
    }

    try:
        async with httpx.AsyncClient(timeout=240) as client:
            response = await client.post(
                f"{API_BASE}/run/{IMAGE_MODEL}",
                headers=headers,
                files=files
            )

        response.raise_for_status()
        result = response.json()

        encoded_image = result.get("result", {}).get("image")

        if not encoded_image:
            raise ValueError("No se recibio una imagen.")

        image_bytes = base64.b64decode(
            encoded_image,
            validate=True
        )

        if image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
            mime = "image/png"
            extension = "png"
        elif image_bytes.startswith(b"\xff\xd8"):
            mime = "image/jpeg"
            extension = "jpg"
        else:
            raise ValueError("Formato de imagen generado desconocido.")

        return {
            "image_data": (
                f"data:{mime};base64,{encoded_image}"
            ),
            "image_filename": f"anuncio.{extension}"
        }

    except httpx.HTTPStatusError:
        raise HTTPException(
            status_code=502,
            detail="Cloudflare no pudo generar la imagen publicitaria."
        )
    except (httpx.RequestError, ValueError, TypeError):
        raise HTTPException(
            status_code=502,
            detail="No se pudo procesar la imagen generada."
        )


# --------------------------------------------------
# ENDPOINTS
# --------------------------------------------------

@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "app": "AI Marketing Studio",
        "version": "1.0.0"
    }


@app.post("/api/chat")
async def chat(
    message: str = Form(...),
    history: str = Form("[]"),
    file: UploadFile | None = File(None)
):
    message = message.strip()

    if not message and not file:
        raise HTTPException(
            status_code=400,
            detail="Escribe un mensaje o adjunta una fotografia."
        )

    if len(message) > 4000:
        raise HTTPException(
            status_code=400,
            detail="El mensaje supera el limite permitido."
        )

    try:
        conversation = json.loads(history)
        if not isinstance(conversation, list):
            conversation = []
    except (json.JSONDecodeError, TypeError):
        conversation = []

    reference_image = None

    if file:
        reference_image = await prepare_image(file)

    ad = await generate_ad_text(message, conversation)

    image = await generate_image(
        ad["image_prompt"],
        reference_image
    )

    return {
        "success": True,
        "title": ad["title"],
        "ad_copy": ad["ad_copy"],
        "image_data": image["image_data"],
        "image_filename": image["image_filename"]
    }




# --------------------------------------------------
# CAMPAÑA MULTIPLATAFORMA
# --------------------------------------------------

@app.post("/api/campaign")
async def campaign(
    message: str = Form(...),
    file: UploadFile = File(...)
):
    message = message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Escribe una descripcion para la campaña."
        )

    if len(message) > 4000:
        raise HTTPException(
            status_code=400,
            detail="El mensaje supera el limite permitido."
        )

    if not ACCOUNT_ID or not API_TOKEN:
        raise HTTPException(
            status_code=500,
            detail="Falta configurar Cloudflare."
        )

    # Procesar una sola vez la fotografia original.
    reference_image = await prepare_image(file)

    platforms = [
        {
            "id": "instagram",
            "name": "Instagram",
            "style": (
                "Crea un anuncio visual, atractivo, emocional "
                "y breve para Instagram."
            )
        },
        {
            "id": "facebook",
            "name": "Facebook",
            "style": (
                "Crea un anuncio comercial, descriptivo y "
                "persuasivo para Facebook."
            )
        },
        {
            "id": "whatsapp",
            "name": "WhatsApp",
            "style": (
                "Crea un anuncio directo, cercano y conciso "
                "para compartir por WhatsApp."
            )
        }
    ]

    ads = []
    errors = []

    # Generar cada anuncio de forma independiente.
    for platform in platforms:
        try:
            platform_message = (
                f"{message}\n\n"
                f"PLATAFORMA: {platform['name']}.\n"
                f"{platform['style']}\n"
                "Genera un anuncio propio para esta plataforma. "
                "No reutilices textos de otras plataformas."
            )

            ad = await generate_ad_text(
                platform_message,
                []
            )

            image = await generate_image(
                ad["image_prompt"],
                reference_image
            )

            image["image_filename"] = (
                f"anuncio_{platform['id']}."
                + image["image_filename"].rsplit(".", 1)[-1]
            )

            ads.append({
                "platform": platform["id"],
                "platform_name": platform["name"],
                "title": ad["title"],
                "ad_copy": ad["ad_copy"],
                "image_data": image["image_data"],
                "image_filename": image["image_filename"]
            })

        except HTTPException as error:
            errors.append({
                "platform": platform["id"],
                "message": error.detail
            })

    if not ads:
        raise HTTPException(
            status_code=502,
            detail="No se pudo generar ningun anuncio de la campaña."
        )

    return {
        "success": True,
        "campaign": True,
        "ads": ads,
        "errors": errors
    }


# --------------------------------------------------
# FRONTEND
# --------------------------------------------------

if FRONTEND_DIR.exists():
    app.mount(
        "/",
        StaticFiles(directory=FRONTEND_DIR, html=True),
        name="frontend"
    )
