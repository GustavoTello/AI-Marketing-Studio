
"""Prueba de generación de anuncios con Cloudflare Workers AI."""

from pathlib import Path
import os
import sys
import httpx
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
model = os.getenv("TEXT_MODEL", "@cf/google/gemma-4-26b-a4b-it").strip()

if not account_id or not token:
    print("Faltan las credenciales en el archivo .env")
    sys.exit(1)

# Evita duplicar Bearer si está presente en .env.
if token.lower().startswith("bearer "):
    token = token[7:].strip()

url = (
    f"https://api.cloudflare.com/client/v4/accounts/"
    f"{account_id}/ai/v1/chat/completions"
)

headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}

payload = {
    "model": model,
    "messages": [
        {
            "role": "system",
            "content": (
                "Eres un experto en marketing digital. "
                "Creas anuncios atractivos en español. "
                "No inventes precios, descuentos ni características "
                "que el usuario no haya proporcionado."
            )
        },
        {
            "role": "user",
            "content": (
                "Crea un anuncio publicitario para vender zapatillas "
                "deportivas dirigido a jóvenes. Incluye: "
                "un título atractivo, una descripción, tres beneficios "
                "y una llamada a la acción. Usa emojis moderadamente."
            )
        }
    ],
    "max_completion_tokens": 1024,
    "temperature": 0.7,
    "chat_template_kwargs": {
        "enable_thinking": False
    }
}

print(f"Generando anuncio con {model}...")

try:
    response = httpx.post(
        url,
        headers=headers,
        json=payload,
        timeout=120.0
    )
except httpx.RequestError as exc:
    print(f"Error de conexión: {exc}")
    sys.exit(2)

if response.is_error:
    print(f"ERROR HTTP {response.status_code}")
    try:
        print(response.json())
    except ValueError:
        print(response.text[:1000])
    sys.exit(3)

try:
    data = response.json()
    result = data.get("result", data)
    choices = result.get("choices", [])

    if not choices:
        print("No se encontró una respuesta del modelo.")
        print(response.text[:1500])
        sys.exit(4)

    message = choices[0].get("message", {})
    answer = message.get("content", "")

    if not answer and message.get("reasoning_content"):
        answer = message["reasoning_content"]

    if not answer or not answer.strip():
        print("El modelo no devolvió contenido.")
        print(response.text[:1500])
        sys.exit(4)

except (ValueError, KeyError, IndexError, TypeError) as exc:
    print(f"Error interpretando la respuesta: {exc}")
    print(response.text[:1500])
    sys.exit(4)

print("\n" + "=" * 55)
print("ANUNCIO PUBLICITARIO GENERADO")
print("=" * 55)
print(answer)
print("=" * 55)
print("\nPrueba finalizada.")
