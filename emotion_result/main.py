from emotion_result.logging_config import setup_logging
import logging
import signal
from common.message.message import *
from configparser import ConfigParser
import os
from middleware.service_queue import ServiceQueues
from emotion_result.message_listener_thread import MessageListenerThread
from time import sleep
from datetime import datetime, timedelta
from typing import Dict, List
import requests

# Inicializar logging
setup_logging()
logger: logging.Logger = logging.getLogger(__name__)
logging.getLogger("pika").setLevel(logging.CRITICAL)

# Configuracion de venvs
config = ConfigParser(os.environ)
config.read("/app/emotion_result/config.ini")

#Inicializar rabbitmq
CHANNEL_NAME = os.getenv('CHANNEL_NAME', config["DEFAULT"]["CHANNEL_NAME"])
QUEUE_ORIGIN_HEARTRATE = os.getenv('QUEUE_NAME_ORIGIN_HEARTRATE', config["DEFAULT"]["QUEUE_NAME_ORIGIN_HEARTRATE"])
EMOTION_RESULT_API_URL = os.getenv("EMOTION_RESULT_API_URL", config["DEFAULT"]["EMOTION_RESULT_API_URL"])

service_queue = ServiceQueues(CHANNEL_NAME)

# Variable global para controlar el loop principal
continue_receiving = True
TIME_BETWEEN_PROCESSING = 5  # Tiempo en segundos entre procesamientos de mensajes

def close_connections():
    service_queue.close_connection()
    logging.info("Closed all connections. Exiting EmotionResult.")

def handle_sigterm(signum, frame):
    global continue_receiving
    logging.info("SIGTERM received. Shutting down gracefully.")
    continue_receiving = False
    close_connections()


def main():
    logger.info("Starting EmotionResult...")
    global continue_receiving
    message_listener_thread = MessageListenerThread(service_queue, QUEUE_ORIGIN_HEARTRATE)
    message_listener_thread.start()

    signal.signal(signal.SIGTERM, handle_sigterm)
    signal.signal(signal.SIGINT, handle_sigterm)

    delta_t = None

    while continue_receiving:
        if message_listener_thread.t0 is None:
            logging.info("Waiting for first DeepfaceMessage to fix t0...")  
            sleep(1)
            continue
        
        if message_listener_thread.window_size_sec is None:
            delta_t = timedelta(seconds=3)
            logging.info("window_size_sec not set. Using default delta_t of 3 seconds.")
        else:
            delta_t = timedelta(seconds=message_listener_thread.window_size_sec)
            logging.info(f"Using configured window_size_sec. delta_t set to {delta_t.total_seconds()} seconds.")
            
        current_messages = message_listener_thread.get_current_messages()
        
        results = process_current_messages(
            current_messages, 
            message_listener_thread.t0, 
            message_listener_thread.current_session_id, 
            delta_t
        )

        if "windows" in results.keys():
            formatted_result = json.dumps(results["windows"], indent=2)
            logging.info(f"Results:\n{formatted_result}")
            
            send_results_to_api(results)

            # cutoff_time = message_listener_thread.t0 + (last_window + 1) * delta_t
            message_listener_thread.discard_old_messages()
        else:
            logging.info("No results to send.")

        sleep(TIME_BETWEEN_PROCESSING)

    message_listener_thread.join()
    close_connections()
    logging.info("Closed all connections. Exiting EmotionResult.")
    

def process_current_messages(messages: Dict[str, List["Message"]], t0: datetime, current_session_id: str, delta_t: timedelta) -> Dict[str, Dict[str, Dict[str, float]]]:
    """
    Procesa mensajes agrupados por tipo (fuente), dividiéndolos en ventanas de tiempo consecutivas de 3 segundos.

    - El procesamiento comienza desde un `t0` fijo (primer mensaje Deepface recibido).
    - Para cada ventana:
        - Se agrupan los mensajes por tipo y se promedian sus valores de arousal y/o valence.
        - Se registra la información por ventana, aunque esta esté parcialmente vacía.
    - Al finalizar, se retorna el índice de la última ventana procesada, para poder descartar mensajes viejos.

    Args:
        messages: Dict con clave el tipo de mensaje (ej. "HeartrateArousalMessage") y valor una lista de instancias de Message.
        t0: Timestamp fijo que representa el inicio del procesamiento (no varía con el tiempo).

    Returns:
        - Un diccionario con resultados promedio por ventana y por fuente.
        - El índice (entero) de la última ventana procesada (para saber hasta dónde descartar mensajes).
    """
    # Paso 1: Validación básica, si no hay mensajes, no hay nada que procesar
    if not messages:
        print("No hay mensajes para procesar.")
        return {}
    
    if not current_session_id:
        print("El parametro current_session_id no esta instanciado")
        return {}

    if not t0:
        print("El parametro t0 no esta instanciado")
        return {}

    if not delta_t:
        print("El parametro delta_t no esta instanciado")

    # Paso 1.5: Si la session del mensaje entrante es distitna a la current_session, significa que todavia no llego el primer
    # Mensaje de DeepfaceMessage de la neuva sesion, por lo que el t0 actual no es el correspondiente a esta session. Hasta que no llegue,
    # No se procesa.
    for source, msgs in messages.items():
        for msg in msgs:
            if msg.session_id != current_session_id:
                print("Sali porque no tenia session id asociada")
                return {}

    # Paso 2: Convertimos todos los timestamps (que vienen como string) a objetos datetime
    # Creamos un nuevo diccionario con cada mensaje asociado a su timestamp parseado
    parsed_messages: Dict[str, List[tuple["Message", datetime]]] = {}
    for source, msgs in messages.items():
        parsed = []
        for m in msgs:
            try:
                ts = datetime.fromisoformat(m.timestamp)  # Convierte string a datetime
                parsed.append((m, ts))
            except Exception as e:
                logging.warning(f"Invalid timestamp in message: {m.timestamp} -> {e}")
        parsed_messages[source] = parsed

    # Paso 3: Obtenemos todos los mensajes de tipo DeepfaceMessage
    # Este tipo define el inicio de las ventanas y si una ventana es válida
    deepface_msgs = parsed_messages.get("DeepfaceMessage", [])
    if not deepface_msgs:
        logging.info("No DeepfaceMessage found. Nothing to process.")
        return {}

    # Paso 4: Validamos que t0 esté definido (ya debería estarlo por el hilo receptor)
    if t0 is None:
        logging.warning("t0 is None. Cannot process without initial reference time.")
        return {}

    # Paso 5: Creamos el diccionario final de resultados
    results = {}
    results["session_id"] = current_session_id
    results["windows"] = {}

    # Inicializamos el índice de ventana (0s-3s, 3s-6s, etc.)
    window_index = 0

    # Paso 6: Encontramos el timestamp más reciente entre todos los mensajes posteriores a t0
    latest_ts = max(
        ts for msgs in parsed_messages.values() for _, ts in msgs if ts >= t0
    )

    print(f"Usando delta_t de {delta_t.total_seconds()}")

    # Paso 7: Procesamos ventanas sucesivas mientras haya mensajes dentro del rango
    while True:
        # Definimos el inicio y fin de la ventana actual
        start = t0 + window_index * delta_t
        end = start + delta_t
        logging.info(f"Processing window: [{start.isoformat()} - {end.isoformat()})")

        # Si el inicio de la ventana supera el último mensaje, terminamos
        if start > latest_ts:
            logging.info("All messages processed. Stopping.")
            break

        # Diccionario temporal para guardar resultados de esta ventana
        window_result = {}

        # Paso 7.1: Procesamos cada fuente de mensajes (ej. "HeartrateArousalMessage", etc.)
        for source_name, msg_list in parsed_messages.items():
            # Filtramos solo los mensajes que caen dentro de la ventana actual
            filtered_msgs = [m for m, ts in msg_list if start <= ts < end]
            if not filtered_msgs:
                continue

            result = {}

            # Si los mensajes tienen arousal, lo promediamos
            if hasattr(filtered_msgs[0], "arousal_value"):
                result["arousal"] = [m.arousal_value for m in filtered_msgs]

            # Si tienen valence, también lo promediamos
            if hasattr(filtered_msgs[0], "valence_value"):
                result["valence"] = [m.valence_value for m in filtered_msgs]

            # Si calculamos algún resultado, lo guardamos en la ventana
            if result:
                window_result[source_name] = result

        # Paso 7.2: Generamos el nombre de la ventana (ej. "0s-3s", "3s-6s", etc.)
        label = f"{int(window_index * delta_t.total_seconds())}s-{int((window_index + 1) * delta_t.total_seconds())}s"

        # Paso 7.3: Guardamos los resultados de esta ventana solo si no está vacía
        if window_result:
            results["windows"][label] = window_result

        # Paso 7.4: Avanzamos a la siguiente ventana
        window_index += 1

    # Paso 8: Retornamos resultados + el índice de la última ventana procesada
    return results

def send_results_to_api(results):
    try:
        response = requests.post(f"{EMOTION_RESULT_API_URL}/upload-emotion-data", json=results)
        if response.status_code == 200:
            logging.info(f"Successfully posted results to API: {response.json()}")
        else:
            logging.warning(f"Failed to post results. Status: {response.status_code}, Body: {response.text}")
    except Exception as e:
        logging.error(f"Error sending results to API: {e}")


if __name__ == "__main__":
    main()

