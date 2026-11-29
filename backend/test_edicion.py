
"""Prueba de edición de imágenes con FLUX.2 Klein 4B."""

from pathlib import Path
import os
import sys
import base64
import httpx
from PIL import Image
from io import BytesIO
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
model = os.getenv(
    "IMAGE_MODEL",
    "@cf/black-forest-labs/flux-2-klein-4b"
).strip()

input_path = BASE_DIR / "producto_prueba.jpg"

if not account_id or not token:
    print("Faltan las credenciales en .env")
    sys.exit(1)

if not input_path.exists():
    print(f"No se encuentra la imagen: {input_path}")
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
    "Create a premium luxury perfume advertisement using "
    "the exact perfume bottle from reference image 0. "
    "Preserve the original bottle shape, glass, liquid color "
    "and golden cap. Place it on an elegant reflective surface "
    "with a sophisticated warm golden studio background, "
    "soft cinematic lighting, subtle golden reflections, "
    "luxury commercial product photography, photorealistic. "
    "Do not change the product design. No text, no watermark."
)

print("Preparando fotografía del perfume...")

try:
    # Adaptar la imagen de referencia a máximo 512x512.
    with Image.open(input_path) as original:
        image = original.convert("RGB")
        image.thumbnail((512, 512))

        buffer = BytesIO()
        image.save(buffer, format="JPEG", quality=90)
        image_bytes = buffer.getvalue()

    print(f"Imagen preparada: {image.width}x{image.height}")
    print(f"Tamaño enviado: {len(image_bytes) / 1024:.2f} KB")

    files = [
        ("prompt", (None, prompt)),
        ("width", (None, "1024")),
        ("height", (None, "1024")),
        ("guidance", (None, "4")),
        (
            "input_image_0",
            ("producto_prueba.jpg", image_bytes, "image/jpeg")
        )
    ]

    print(f"\nGenerando anuncio con {model}...")
    print("Enviando fotografía de referencia a Cloudflare...")

    response = httpx.post(
        url,
        headers=headers,
        files=files,
        timeout=180.0
    )

    if response.is_error:
        print(f"ERROR HTTP {response.status_code}")
        print(response.text[:4000])
        sys.exit(2)

    content_type = response.headers.get("content-type", "")
    print(f"Tipo de respuesta: {content_type}")

    if "image/" in content_type:
        image_result = response.content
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
            print("No se encontró la imagen generada.")
            print(response.text[:4000])
            sys.exit(3)

        if image_base64.startswith("data:"):
            image_base64 = image_base64.split(",", 1)[1]

        image_result = base64.b64decode(image_base64)

    if image_result.startswith(b"\x89PNG\r\n\x1a\n"):
        extension = "png"
    elif image_result.startswith(b"\xff\xd8\xff"):
        extension = "jpg"
    else:
        print("Formato de imagen desconocido.")
        sys.exit(4)

    output_path = BASE_DIR / f"perfume_publicidad.{extension}"
    output_path.write_bytes(image_result)

    print("\n" + "=" * 50)
    print("EDICIÓN CON IMAGEN DE REFERENCIA EXITOSA")
    print("=" * 50)
    print(f"Archivo: {output_path}")
    print(f"Tamaño: {len(image_result) / 1024:.2f} KB")

except httpx.RequestError as exc:
    print(f"ERROR DE RED: {exc}")
    sys.exit(5)

except Exception as exc:
    print(f"ERROR: {type(exc).__name__}: {exc}")
    sys.exit(6)
