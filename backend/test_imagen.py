
"""Prueba de generación de imágenes con Cloudflare Workers AI."""

from pathlib import Path
import os
import sys
import base64
import httpx
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
model = os.getenv(
    "IMAGE_MODEL",
    "@cf/black-forest-labs/flux-2-klein-4b"
).strip()

if not account_id or not token:
    print("Faltan las credenciales en .env")
    sys.exit(1)

if token.lower().startswith("bearer "):
    token = token[7:].strip()

url = (
    f"https://api.cloudflare.com/client/v4/accounts/"
    f"{account_id}/ai/run/{model}"
)

headers = {
    "Authorization": f"Bearer {token}"
}

prompt = (
    "Professional commercial product photography of modern "
    "black and white athletic sneakers on a minimalist studio "
    "pedestal, dramatic soft lighting, premium advertising, "
    "realistic materials, sharp focus, no text, no watermark."
)

form_fields = [
    ("prompt", (None, prompt)),
    ("width", (None, "1024")),
    ("height", (None, "1024")),
    ("guidance", (None, "4")),
]

print(f"Generando imagen con {model}...")
print("Espera mientras Cloudflare procesa la solicitud...")

try:
    response = httpx.post(
        url,
        headers=headers,
        files=form_fields,
        timeout=180.0
    )

    if response.is_error:
        print(f"ERROR HTTP {response.status_code}")
        print(response.text[:4000])
        sys.exit(3)

    content_type = response.headers.get("content-type", "")
    print(f"Tipo de respuesta: {content_type}")

    if "image/" in content_type:
        image_bytes = response.content
    else:
        data = response.json()
        result = data.get("result", data)

        if isinstance(result, dict):
            image_base64 = result.get("image")
        elif isinstance(result, str):
            image_base64 = result
        else:
            image_base64 = None

        if not image_base64:
            print("No se encontró la imagen en la respuesta.")
            print(response.text[:4000])
            sys.exit(4)

        if image_base64.startswith("data:"):
            image_base64 = image_base64.split(",", 1)[1]

        image_bytes = base64.b64decode(image_base64)

    # Detectar el formato de la imagen.
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        extension = "png"
    elif image_bytes.startswith(b"\xff\xd8\xff"):
        extension = "jpg"
    else:
        print("La respuesta no es una imagen PNG ni JPEG válida.")
        sys.exit(5)

    # Guardar imagen.
    output_path = BASE_DIR / f"anuncio_prueba.{extension}"
    output_path.write_bytes(image_bytes)

    print("\n" + "=" * 50)
    print("IMAGEN GENERADA CORRECTAMENTE")
    print("=" * 50)
    print(f"Archivo: {output_path}")
    print(f"Tamaño: {len(image_bytes) / 1024:.2f} KB")

except httpx.RequestError as exc:
    print(f"ERROR DE RED: {exc}")
    sys.exit(2)

except (ValueError, TypeError, KeyError) as exc:
    print(f"ERROR AL PROCESAR LA RESPUESTA: {exc}")
    sys.exit(6)
