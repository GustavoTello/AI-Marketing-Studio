# AI Marketing Studio — versión inicial

Aplicación web con frontend HTML/CSS/JS y backend FastAPI.

## Estado
- Interfaz de chat y vista previa responsive: implementada.
- Adjuntar JPG/PNG/WEBP con validación en navegador: implementado.
- Conversación en memoria de la pestaña: implementada (sin localStorage ni IndexedDB).
- API FastAPI y endpoint de salud: implementados.
- Conexión a IA y generación de imagen: siguiente paso.

## Requisitos
- Python 3.10 o superior.

## Ejecutar en Windows PowerShell
```powershell
cd ai-marketing-studio\backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --no-access-log
```
Abre http://127.0.0.1:8000

## Ejecutar en Debian / Linux
```bash
cd ai-marketing-studio/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --no-access-log
```
Abre http://127.0.0.1:8000

## Privacidad actual
La aplicación no utiliza base de datos, cookies, localStorage ni sessionStorage. El archivo adjunto solo se muestra mediante una URL temporal del navegador. El endpoint de validación, cuando se use, lee el archivo en memoria y no lo escribe en disco. En producción habrá que desactivar logs de contenido, limitar tamaño/tipo, configurar HTTPS y revisar la política de retención del proveedor de IA.
