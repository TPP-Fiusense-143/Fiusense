import os
from pydantic import RootModel
from configparser import ConfigParser
from typing import Dict
from emotion_result_api.db import seed_initial_data
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from emotion_result_api.logging_config import setup_logging
from emotion_result_api.routers import emotion_result, context_video, session

# Configuración del logger
setup_logging()

# Configuracion de venvs
config = ConfigParser(os.environ)
config.read("/app/emotion_result_api/config.ini")

# Inicializar modelos de la BD
from emotion_result_api.db import Base, engine
Base.metadata.create_all(bind=engine)

# Inicializa informacion de la BD
seed_initial_data()

# Inicialización de la aplicación FastAPI
app = FastAPI(title="Emotion Result API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # podés usar ["*"] durante desarrollo
    allow_credentials=False, # Solo para dev.
    allow_methods=["*"],
    allow_headers=["*"],
)

# Modelos pydantic para los valores de los mensajes
# Diccionario de tipo {"arousal": float, "valence": float, ...}
class ProcessedValues(RootModel[Dict[str, float]]):
    pass

# Diccionario de tipo {"HeartrateArousalMessage": { ... }, ...}
class IntervalData(RootModel[Dict[str, ProcessedValues]]):
    pass

# Diccionario de tipo {"0s-3s": { ... }, ...}
class TimeSeriesData(RootModel[Dict[str, IntervalData]]):
    pass


@app.get("/")
def read_root():
    return {"Hello": "World"}

app.include_router(emotion_result.router)
app.include_router(context_video.router)
app.include_router(session.router)
