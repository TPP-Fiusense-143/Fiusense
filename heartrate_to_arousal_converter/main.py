from heartrate_to_arousal_converter.logging_config import setup_logging
import logging
from converter import Converter
import signal
from common.message.message import Message, HeartrateMessage, HeartrateArousalMessage
from configparser import ConfigParser
import os
from middleware.service_queue import ServiceQueues
from typing import cast

# Inicializar logging
setup_logging()
logger: logging.Logger = logging.getLogger(__name__)
logging.getLogger("pika").setLevel(logging.CRITICAL)

# Configuracion de venvs
config = ConfigParser(os.environ)
config.read("/app/heartrate_to_arousal_converter/config.ini")

#Inicializar rabbitmq
CHANNEL_NAME = os.getenv('CHANNEL_NAME', config["DEFAULT"]["CHANNEL_NAME"])
QUEUE_ORIGIN = os.getenv('QUEUE_NAME_ORIGIN', config["DEFAULT"]["QUEUE_NAME_ORIGIN"])
QUEUE_DESTINY = os.getenv('QUEUE_NAME_DESTINY', config["DEFAULT"]["QUEUE_NAME_DESTINY"])
service_queue = ServiceQueues(CHANNEL_NAME)

# Variable global para controlar el loop principal
continue_receiving = True
converter = Converter()

def close_connections():
    service_queue.close_connection()
    logging.info("Closed all connections. Exiting HeartRateToArousalConverter.")

def handle_sigterm(signum, frame):
    global continue_receiving
    logging.info("SIGTERM received. Shutting down gracefully.")
    continue_receiving = False
    close_connections()
    

def get_new_heart_rate_data():
    service_queue.pop(QUEUE_ORIGIN, process_message)

def process_message(ch, method, properties, message: Message):
    global continue_receiving

    # Asegurarse de que el mensaje es del tipo HeartrateMessage
    if not isinstance(message, HeartrateMessage):
        logging.warning(f"Received message of type {type(message)}. Expected HeartrateMessage.")
        service_queue.ack(ch, method)
        return

    # Asegurarse de que el mensaje es del tipo HeartrateMessage
    message = cast(HeartrateMessage, message)

    heart_rate = message.heart_rate_value
    logging.info(f"Received heart rate data: {heart_rate}")

    # Convertir el heart rate a arousal
    arousal = converter.convert(heart_rate)

    # Si la conversión no devuelve un valor válido, se ignora el mensaje
    if arousal == None:
        logging.info(f"Heart rate {heart_rate} does not map to any arousal level, skipping.")
        service_queue.ack(ch, method)
        return

    logging.info(f"Converted arousal: {arousal}")

    # Crear el mensaje de arousal y enviarlo a la cola de destino
    message_to_forward = get_arousal_message(arousal, message)
    forward_message(message_to_forward)


    # Confirmar el procesamiento del mensaje
    service_queue.ack(ch, method)



def get_arousal_message(arousal: float, message: HeartrateMessage) -> HeartrateArousalMessage:
    return HeartrateArousalMessage(
        arousal_value=arousal,
        username=message.username,
        timestamp=message.timestamp,
        session_id=message.session_id
    )

def forward_message(message_to_forward: HeartrateArousalMessage):
    service_queue.push(QUEUE_DESTINY, message_to_forward)
    logger.info(f"Forwarded message to queue {QUEUE_DESTINY}: {message_to_forward.serialize()}")


def main():
    logger.info("Starting HeartRateToArousalConverter...")


    global continue_receiving
    

    # Configurar el handler de SIGTERM
    signal.signal(signal.SIGTERM, handle_sigterm)
    signal.signal(signal.SIGINT, handle_sigterm)

    while continue_receiving:
        get_new_heart_rate_data()


    close_connections()
    logging.info("Closed all connections. Exiting HeartRateToArousalConverter.")


if __name__ == "__main__":
    main()

