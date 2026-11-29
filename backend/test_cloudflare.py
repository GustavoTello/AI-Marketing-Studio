

"""Comprueba la autenticación y una respuesta de texto de Cloudflare Workers AI."""
from pathlib import Path
import json
import os
import sys
import httpx
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
model = os.getenv("TEXT_MODEL", "@cf/openai/gpt-oss-20b").strip()

if not account_id or not token:
    print("FALTAN CREDENCIALES: completa CLOUDFLARE_ACCOUNT_ID y CLOUDFLARE_API_TOKEN en backend/.env")
    sys.exit(1)

url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions"
headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


payload = {
    "model": model,
    "messages": [
        {
            "role": "system",
            "content": "Responde en español de forma breve y directa."
        },
        {
            "role": "user",
            "content": "Escribe exactamente: Conexion correcta con Cloudflare Workers AI."
        }
    ],
    "max_completion_tokens": 256,
    "temperature": 0.2,
    "chat_template_kwargs": {
        "enable_thinking": False
    }
}


print(f"Probando conexión con el modelo {model}...")
try:
    response = httpx.post(url, headers=headers, json=payload, timeout=90.0)
except httpx.RequestError as exc:
    print(f"ERROR DE RED: {exc}")
    sys.exit(2)

if response.is_error:
    print(f"ERROR HTTP {response.status_code}")
    try:
        data = response.json()
        print(data.get("errors") or data.get("error") or data)
    except ValueError:
        print(response.text[:1000])
    print("Revisa el Account ID, el token, sus permisos Workers AI Read/Edit y el modelo configurado.")
    sys.exit(3)

try:
    data = response.json()

    # Algunas respuestas vienen dentro de "result".
    result = data.get("result", data)

    # Formato OpenAI compatible (Gemma 4).
    choices = result.get("choices", [])

    if choices:
        answer = choices[0].get("message", {}).get("content", "")

    # Formato anterior de Workers AI.
    elif result.get("response"):
        answer = result["response"]

    else:
        print("La API respondió, pero no encontramos el texto generado.")
        print(json.dumps(data, indent=2, ensure_ascii=False))
        sys.exit(4)

    if not answer or not str(answer).strip():
        print("El modelo respondió, pero el contenido está vacío.")
        print(json.dumps(data, indent=2, ensure_ascii=False))
        sys.exit(4)

except (ValueError, KeyError, IndexError, TypeError) as exc:
    print(f"Error al interpretar la respuesta: {exc}")
    print(response.text[:1500])
    sys.exit(4)


print("\nCONEXIÓN CORRECTA")
print("Respuesta del modelo:")
print(answer)
print("\nNo se imprimieron ni guardaron tus credenciales.")
