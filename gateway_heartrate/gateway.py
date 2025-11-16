from gateway_heartrate.logging_config import setup_logging
import logging
from fastapi import FastAPI, Request
from pydantic import BaseModel
from datetime import datetime
from middleware.service_queue import ServiceQueues
from common.message.message import HeartrateMessage
import os
from configparser import ConfigParser

from threading import Lock
from datetime import datetime, timedelta

# Estado global
last_heartrate_timestamp: datetime | None = None
listo_para_transmitir: bool = False
global_session_id = None
state_lock = Lock()


# Configuración del logger
setup_logging()
logger: logging.Logger = logging.getLogger(__name__)
logging.getLogger("pika").setLevel(logging.CRITICAL)

# Configuracion de venvs
config = ConfigParser(os.environ)
config.read("/app/gateway_heartrate/config.ini")




# Inicializar cola de servicios
CHANNEL_NAME =  os.getenv('CHANNEL_NAME', config["DEFAULT"]["CHANNEL_NAME"])
QUEUE_DESTINY = os.getenv('QUEUE_NAME_DESTINY', config["DEFAULT"]["QUEUE_NAME_DESTINY"])


service_queue = ServiceQueues(CHANNEL_NAME)


# Inicialización de la aplicación FastAPI
app = FastAPI(title="Gateway API", version="1.0.0")

from fastapi.middleware.cors import CORSMiddleware

origins = [
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class HeartRateData(BaseModel):
    username: str
    heartrate: float
    timestamp: datetime

class EstadoTransmision(BaseModel):
    listo: bool

@app.get("/")
def read_root():
    return {"Hello": "World"}

"""
@app.post("/heartrate")
def receive_heartrate(data: HeartRateData, request: Request):
    logger.info(f"Received heartrate from {data.username} at {data.timestamp}: {data.heartrate} bpm")

    service_queue.push(QUEUE_DESTINY, HeartrateMessage(heart_rate_value=data.heartrate, timestamp=data.timestamp.isoformat(), username=data.username))
    logging.info(f"Heart rate data pushed to queue: {QUEUE_DESTINY}")
    return {"message": "Heart rate data received"}

"""
@app.post("/heartrate")
def receive_heartrate(data: HeartRateData, request: Request):
    global last_heartrate_timestamp, listo_para_transmitir

    with state_lock:
        last_heartrate_timestamp = datetime.utcnow()

    # logger.info(f"Received heartrate from {data.username} at {data.timestamp}: {data.heartrate} bpm")

    # Solo push a la cola si estamos listos para transmitir
    if listo_para_transmitir:
        service_queue.push(
            QUEUE_DESTINY,
            HeartrateMessage(
                heart_rate_value=data.heartrate,
                timestamp=data.timestamp.isoformat(),
                username=data.username,
                session_id=global_session_id

            ),
        )
        logger.info(f"Heart rate data pushed: {data.heartrate}")
    else:
        # logger.info("Heart rate received but not transmitting (listo_para_transmitir = False)")
        pass

    return {"message": "Heart rate data received"}

@app.put("/updateListoParaTransmitir/{session_id}")
def update_listo_para_transmitir(session_id: str, estado: EstadoTransmision):
    global listo_para_transmitir
    global global_session_id
    with state_lock:
        listo_para_transmitir = estado.listo
        global_session_id = session_id

    logger.info(f"Estado de transmisión actualizado: {listo_para_transmitir}")
    return {"listo_para_transmitir": listo_para_transmitir}

@app.get("/relojConectado")
def reloj_conectado():
    global last_heartrate_timestamp

    with state_lock:
        if last_heartrate_timestamp is None:
            return {"connected": False}

        ahora = datetime.utcnow()
        diferencia = ahora - last_heartrate_timestamp

        # Considerar conectado si hubo una señal en los últimos 2 segundos
        conectado = diferencia < timedelta(seconds=2)

    return {"connected": conectado}

@app.get("/estado")
def estado_actual():
    global listo_para_transmitir, global_session_id
    return {
        "listo_para_transmitir": listo_para_transmitir,
        "session_id": global_session_id
    }
