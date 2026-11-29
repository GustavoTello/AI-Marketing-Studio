
import httpx
from pathlib import Path

foto = Path(__file__).parent / "producto_prueba.jpg"

mensaje = """
Crea una campaña publicitaria para promocionar el producto de la fotografía.
Cada plataforma debe tener un anuncio independiente:
- Instagram: atractivo, visual y emocional.
- Facebook: comercial, descriptivo y persuasivo.
- WhatsApp: directo, cercano y breve.

Mantén el producto original reconocible.
No inventes marcas, precios, descuentos ni características.
Genera un título y un texto publicitario para cada plataforma.
"""

print("Iniciando prueba de campaña...")
print("Fotografia:", foto.name)

try:
    with foto.open("rb") as archivo:
        respuesta = httpx.post(
            "http://127.0.0.1:8000/api/campaign",
            data={"message": mensaje},
            files={"file": (foto.name, archivo, "image/jpeg")},
            timeout=900
        )

    print("\nHTTP:", respuesta.status_code)
    resultado = respuesta.json()

    if respuesta.is_success:
        print("Campaña exitosa:", resultado.get("success"))
        print("\nANUNCIOS GENERADOS:")

        for anuncio in resultado.get("ads", []):
            imagen = anuncio.get("image_data", "")
            print("\nPlataforma:", anuncio.get("platform_name"))
            print("Título:", anuncio.get("title"))
            print("Texto:", anuncio.get("ad_copy"))
            print("Imagen:", "SI" if imagen.startswith("data:image/") else "NO")
            print("Archivo:", anuncio.get("image_filename"))

        print("\nERRORES PARCIALES:")
        for error in resultado.get("errors", []):
            print(error.get("platform"), "-", error.get("message"))

        print("\nTotal de anuncios:", len(resultado.get("ads", [])))

    else:
        print("DETALLE DEL ERROR:")
        print(resultado.get("detail", "Error desconocido"))

except httpx.TimeoutException:
    print("Tiempo de espera agotado. Revisa el servidor.")
except httpx.RequestError as error:
    print("Error de conexion:", type(error).__name__)
