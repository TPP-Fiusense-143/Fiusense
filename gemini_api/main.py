import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Any, List, Optional
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv
import google.generativeai as genai
import os
import traceback
import aiohttp
import tempfile
import asyncio
import json

load_dotenv()

app = FastAPI()

# === CORS ===
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# === Health check endpoint ===
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "gemini-api",
        "video_storage_url": VIDEO_STORAGE_URL
    }

# === Configuración de Gemini ===
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise RuntimeError("⚠️ No se encontró GEMINI_API_KEY en variables de entorno")

genai.configure(api_key=api_key)

model = genai.GenerativeModel("models/gemini-2.5-flash")

VIDEO_STORAGE_URL = os.getenv("VIDEO_STORAGE_URL", "http://localhost:8003")

async def get_context_url_from_emotion_result(session_id: str) -> Optional[str]:
    """
    Retrieves context video URL from emotion result service
    """
    try:
        emotion_result_url = f"http://emotion_result_api:8000/get-context-from-session/{session_id}"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(emotion_result_url) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get("url")
                else:
                    print(f"Failed to retrieve context video URL for {session_id}: {response.status}")
                    return None
                    
    except Exception as e:
        print(f"Error retrieving context video URL for {session_id}: {str(e)}")
        return None

async def get_video_from_storage(video_uid: str, username: str) -> str | None:
    """
    Retrieves video from video storage service and saves to temp file
    Returns temp file path or None if failed
    """
    try:
        video_url = f"{VIDEO_STORAGE_URL}/get_video/{video_uid}?type=face&username={username}"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(video_url) as response:
                if response.status == 200:
                    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".webm")
                    
                    async for chunk in response.content.iter_chunked(8192):
                        temp_file.write(chunk)
                    
                    temp_file.close()
                    return temp_file.name
                else:
                    print(f"Failed to retrieve video {video_uid}: {response.status}")
                    return None
                    
    except Exception as e:
        print(f"Error retrieving video {video_uid}: {str(e)}")
        return None

# === Modelos Pydantic ===
class Message(BaseModel):
    role: str
    content: str


class SessionData(BaseModel):
    arousal: Optional[Any] = None  # puede ser float, lista o dict
    valence: Optional[Any] = None
    feelings: Optional[List[str]] = None


class AssistantRequest(BaseModel):
    messages: list[Message]
    sessionData: SessionData | None = None
    video_uid: str 
    username: str
    session_id: str


# === Utilidad para formatear los datos ===
def format_session_data(session_data: SessionData) -> str:
    """Convierte la sesión (cualquiera sea su estructura) a texto legible para Gemini."""
    def pretty(value):
        try:
            return json.dumps(value, ensure_ascii=False)
        except Exception:
            return str(value)

    arousal_str = pretty(session_data.arousal)
    valence_str = pretty(session_data.valence)
    feelings_str = ", ".join(session_data.feelings or [])

    return (
        f"Arousal: {arousal_str}\n"
        f"Valence: {valence_str}\n"
        f"Emociones detectadas: {feelings_str if feelings_str else 'Ninguna detectada'}"
    )


# === Endpoint principal ===
@app.post("/assistant")
async def emotional_assistant(body: AssistantRequest):
    messages = body.messages
    session_data = body.sessionData or SessionData()
    video_uid = body.video_uid
    username = body.username
    session_id = body.session_id

    video_path = await get_video_from_storage(video_uid, username)
    if not video_path:
        raise HTTPException(status_code=404, detail=f"Video {video_uid} not found or could not be retrieved")
    
    context_url = await get_context_url_from_emotion_result(session_id)

    # Formatear datos
    session_text = format_session_data(session_data)

    # --- PROMPT ACTUALIZADO para indicar la entrada de 2 videos ---
    context = f"""Sos un asistente emocional experto que se comunica directamente con una persona que acaba de realizar una sesión grabada en video.

    Tu tarea es generar un mensaje empático y explicativo, en tono humano, corto pero claro. Evitá tecnicismos o valores numéricos si no son necesarios.
    Hablale directamente al usuario ("vemos que", "parece que", "durante la sesión notamos...").

    Analizá la sesión con los siguientes datos objetivos extraídos por el sistema:
    {session_text}
    
    - Video ID: {video_uid}
    - Arousal: {session_data.arousal}
    - Valence: {session_data.valence}
    - Emociones detectadas: {session_data.feelings}
    
    Además del contexto emocional, tenés acceso a **dos videos adjuntos** en la solicitud:
    1. El video de la sesión grabada (el de la persona)
    2. El video de contexto que se le mostró al usuario.
    
    Tu análisis debe centrarse en la descripción del **video de contexto (el segundo video adjunto)** y su posible influencia en la sesión grabada.

    No trates de rellenar datos del video buscando cosas por afuera. Solo centrate en las emociones y/o cambios producidos 
    en el video de contexto y su relación con las emociones obtenidas en la sesión.

    """
    # --- FIN DEL PROMPT ACTUALIZADO ---

    conversation = "\n".join([f"{m.role}: {m.content}" for m in messages])
    text_prompt = f"{context}\n\n{conversation}\n\nAsistente:"

    try:
        model = genai.GenerativeModel("models/gemini-2.5-pro")

        content_parts = [{"text": text_prompt}]

        with open(video_path, "rb") as f:
            video_data = f.read()

        # Video de sesión (binario)
        session_video_part = {
            "inline_data": {
                "mime_type": "video/webm",
                "data": video_data
            }
        }
        content_parts.append(session_video_part)

        # Video de contexto (por URL)
        if context_url:
            try:
                r = requests.get(context_url)
                r.raise_for_status()
                context_video_part = {
                    "mime_type": "video/mp4",
                    "data": r.content
                }
                content_parts.append(context_video_part)
            except Exception as e:
                print(f"Error descargando el video de contexto: {e}")

        response = model.generate_content(content_parts)

        # --- FIN NUEVA ESTRUCTURA ---

        os.unlink(video_path)

        return {"reply": response.text}
    except Exception as e:
        tb = traceback.format_exc()
        print("Exception in /assistant:\n", tb)

        if video_path and os.path.exists(video_path):
            os.unlink(video_path)

        err_msg = str(e)
        try:
            if hasattr(e, 'args') and e.args:
                err_msg = e.args[0]
        except Exception:
            pass

        return {"error": err_msg, "traceback": tb}


@app.get("/test-video/{video_uid}")
async def test_video_retrieval(video_uid: str, username: str):
    """Test endpoint to check if video can be retrieved from storage"""
    video_path = await get_video_from_storage(video_uid, username)
    if video_path:
        file_size = os.path.getsize(video_path)
        os.unlink(video_path)
        return {
            "status": "success", 
            "message": f"Video {video_uid} retrieved successfully",
            "file_size": file_size
        }
    else:
        return {
            "status": "error",
            "message": f"Could not retrieve video {video_uid} from user {username}"
        }


# === Endpoint auxiliar para listar modelos ===
@app.post("/models")
async def list_models():
    try:
        models = [m.name for m in genai.list_models()]
        return {"available_models": models}
    except Exception as e:
        return {"error": str(e)}




@app.get("/assistant/chat_stream")
@app.post("/assistant/chat_stream")
async def chat_stream(request: Request):
    body = {}

    # ✅ leer data cuando viene por POST
    if request.method == "POST":
        try:
            body = await request.json()
        except:
            body = {}

    # ✅ leer data cuando viene por GET (?data=...)
    if request.method == "GET":
        raw = request.query_params.get("data")
        if raw:
            try:
                body = json.loads(raw)
            except:
                body = {}

    print("📩 Chat payload recibido:")
    print(json.dumps(body, indent=2, ensure_ascii=False))

    raw_messages = body.get("messages", [])
    sessionData = body.get("sessionData", {})
    username = body.get("username", None)
    video_uid = body.get("video_uid", None)

    context_url = await get_context_url_from_emotion_result(video_uid)

    # Convertir historial a formato Gemini
    def convert_messages(messages):
        formatted = []
        for m in messages:
            role = m["role"]
            # mapear roles al formato Gemini 2.x
            if role == "assistant":
                role = "model"
            elif role not in ["user", "model"]:
                role = "user"
            formatted.append({
                "role": role,
                "parts": [{"text": m["content"]}]
            })
        return formatted

    # ✅ prompt inicial (sin URL)
    system_prompt = """
Eres un analista emocional empático y experto en lectura temporal de emociones.
Tu tarea es analizar una sesión grabada en video, donde una persona reacciona frente a un video de contexto que también se te proporciona como archivo adjunto.
Ambos videos fueron enviados como parte de esta conversación: 
- El primero corresponde a la grabación del rostro del usuario durante la sesión.
- El segundo corresponde al video de contexto que se le mostró.

Tu análisis debe centrarse en cómo los eventos del video de contexto pudieron influir en las emociones detectadas en la sesión grabada.
Responde con tono humano, empático y claro, sin tecnicismos innecesarios.
Si se mencionan tiempos o intervalos (por ejemplo, "hasta 10 segundos"), analiza lo que ocurre en esa franja temporal.
Evita inventar información que no esté presente en los videos o en los datos emocionales provistos.
"""

    gemini_messages = [
        {"role": "user", "parts": [{"text": system_prompt}]}
    ]

    # ✅ agregar timeline emocional por ventana
    if sessionData:
        window_labels = sessionData.get("windowLabels", [])
        arousal = sessionData.get("arousalData", {})
        valence = sessionData.get("valenceData", {})
        feelings = sessionData.get("feelingData", [])

        timeline = []
        for i, w in enumerate(window_labels):
            timeline.append({
                "window": w,
                "emotion": feelings[i] if i < len(feelings) else None,
                "arousal": {src: arousal[src][i] for src in arousal if i < len(arousal[src])},
                "valence": {src: valence[src][i] for src in valence if i < len(valence[src])}
            })

        gemini_messages.append({
            "role": "user",
            "parts": [{
                "text": f"""
Datos emocionales sesión ventana por ventana:

{json.dumps(timeline, indent=2, ensure_ascii=False)}

Instrucciones:
- Responde usando estos datos reales.
- Identifica picos, transiciones y tendencias emocionales.
- Relaciona las emociones detectadas con los eventos del video de contexto.
- No inventes información.
                """
            }]
        })

    # ✅ historial del chat
    gemini_messages += convert_messages(raw_messages)

    # Asegurar turno final del usuario
    if gemini_messages[-1]["role"] != "user":
        gemini_messages.append({
            "role": "user",
            "parts": [{"text": "Por favor continuá con el análisis basado en los datos."}]
        })

    # ✅ Descargar y adjuntar video de contexto
    if context_url:
        try:
            print(f"🎬 Descargando video de contexto desde: {context_url}")
            r = requests.get(context_url)
            r.raise_for_status()
            gemini_messages.append({
                "role": "user",
                "parts": [{
                    "inline_data": {
                        "mime_type": "video/mp4",
                        "data": r.content
                    }
                }]
            })
            print("✅ Video de contexto agregado correctamente")
        except Exception as e:
            print(f"⚠️ Error descargando el video de contexto: {e}")

    # ✅ Streaming Gemini
    stream = model.generate_content(
        gemini_messages,
        stream=True
    )

    async def event_generator():
        for chunk in stream:
            if hasattr(chunk, "text") and chunk.text:
                yield f"data: {json.dumps({'token': chunk.text})}\n\n"
                await asyncio.sleep(0.01)
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream"
    )
