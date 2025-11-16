from gateway_image.logging_config import setup_logging
from fastapi import FastAPI, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import base64
from datetime import datetime
from common.message.message import ImageUploadMessage
from configparser import ConfigParser
from middleware.service_queue import ServiceQueues
import logging
import os


# Configuración del logger
setup_logging()
logger: logging.Logger = logging.getLogger(__name__)
logging.getLogger("pika").setLevel(logging.CRITICAL)

# Configuracion de venvs
config = ConfigParser(os.environ)
config.read("/app/gateway_image/config.ini")


# Inicializar cola de servicios
CHANNEL_NAME =  os.getenv('CHANNEL_NAME', config["DEFAULT"]["CHANNEL_NAME"])
QUEUE_DESTINY = os.getenv('QUEUE_NAME_DESTINY', config["DEFAULT"]["QUEUE_NAME_DESTINY"])

app = FastAPI(title="Image Upload Gateway API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
service_queue = ServiceQueues(CHANNEL_NAME)

# Asumimos que ya tenés un objeto `service_queue` y `QUEUE_DESTINY`

@app.post("/upload_image/")
async def upload_image(
    file: UploadFile = File(...),
    username: str = Form(...),
    timestamp: str = Form(...),
    session_id: str = Form(...)
):
    if not file.content_type.startswith("image/"):
        return JSONResponse(content={"error": "No es un archivo de imagen"}, status_code=400)

    # Leer contenido como bytes
    content_bytes = await file.read()
    content_base64 = base64.b64encode(content_bytes).decode("utf-8")
    #timestamp = datetime.utcnow().isoformat()

    # Crear el mensaje
    message = ImageUploadMessage(
        filename=file.filename,
        content_type=file.content_type,
        content_base64=content_base64,
        username=username,
        timestamp=timestamp,
        session_id=session_id,
    )

    # Enviar a la cola
    for queue_name in QUEUE_DESTINY.split(","):
        queue_name = queue_name.strip()
        service_queue.push(queue_name, message)
        logging.info(f"Imagen subida por {username} enviada a la cola: {queue_name}")

    return {"message": "Imagen recibida y enviada por RabbitMQ"}