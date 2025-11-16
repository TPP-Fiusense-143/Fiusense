from deepface_converter.logging_config import  setup_logging
import logging
import os
from common.message.message import Message, HeartrateMessage, DeepfaceMessage,ImageUploadMessage
from typing import cast
from configparser import ConfigParser
from DeepfaceEmotionAnalyzer import DeepfaceEmotionAnalyzer
from middleware.service_queue import ServiceQueues
import base64

# Inicializar logging
setup_logging()
logger: logging.Logger = logging.getLogger(__name__)
logging.getLogger("pika").setLevel(logging.CRITICAL)

# Configuracion de venvs
config = ConfigParser(os.environ)
config.read("/app/deepface_converter/config.ini")

#Inicializar rabbitmq
CHANNEL_NAME = os.getenv('CHANNEL_NAME', config["DEFAULT"]["CHANNEL_NAME"])
QUEUE_NAME_ORIGIN = os.getenv('QUEUE_NAME_ORIGIN', config["DEFAULT"]["QUEUE_NAME_ORIGIN"])
QUEUE_DESTINY = os.getenv('QUEUE_NAME_DESTINY', config["DEFAULT"]["QUEUE_NAME_DESTINY"])
service_queue = ServiceQueues(CHANNEL_NAME)

continue_receiving = True

deepface_converter = DeepfaceEmotionAnalyzer()


def get_new_deepface_data():
    service_queue.pop(QUEUE_NAME_ORIGIN, process_message)


def process_message(ch, method, properties, message: Message):
    logging.info(f"Received message")
    #imprimo el largo del mensaje
    logging.info(f"Message length: {len(message.serialize())} bytes")
    global continue_receiving

    #Asegurarse que el mensaje es tipo Deepface Message
    if not isinstance(message, ImageUploadMessage):
        logging.warning(f"Received message of type {type(message)}. Expected ImageUploadMessage.")
        service_queue.ack(ch, method)
        return

    # Asegurarse de que el mensaje es del tipo Deepface Message
    message = cast(ImageUploadMessage, message)


     # Convertir la imagen a arousal - valencia
    imagen_str = message.content_base64

    image_bytes = base64.b64decode(imagen_str)  # imagen_str es el string base64 recibido
    values = deepface_converter.analyze(image_bytes)

    #imprimo valores
    logging.info(f"Values from Deepface: {values}")
    if values.emotion is None or values.valence is None or values.arousal is None:
        logging.error("Error processing image: Emotion, valence, or arousal is None.")
        service_queue.ack(ch, method)
        return
    
    logging.info(f"Dominant emotion: {values.emotion}, Valence: {values.valence}, Arousal: {values.arousal}, session_id: {message.session_id}")
    
    # Crear el mensaje de arousal y enviarlo a la cola de destino
    message_to_forward = get_deepface_message(values.arousal, values.valence, message)
    forward_message(message_to_forward)


    # Confirmar el procesamiento del mensaje
    service_queue.ack(ch, method)

def get_deepface_message(arousal, valence, message: ImageUploadMessage) -> DeepfaceMessage:
    """
    Crea un mensaje de arousal a partir de los valores de arousal y valencia.
    """

    return DeepfaceMessage(
        session_id=message.session_id,
        timestamp=message.timestamp,
        arousal_value=arousal,
        valence_value=valence
    )

def forward_message(message_to_forward: DeepfaceMessage):
    service_queue.push(QUEUE_DESTINY, message_to_forward)
    logger.info(f"Forwarded message to queue {QUEUE_DESTINY}: {message_to_forward.serialize()}")


def close_connections():
    service_queue.close_connection()
    logging.info("Closed all connections. Exiting HeartRateToArousalConverter.")

def main():
    while continue_receiving:
        get_new_deepface_data()

    close_connections()
    logging.info("Closed all connections. Exiting Deepface Converter.")                        
            
if __name__ == "__main__":
    main()

