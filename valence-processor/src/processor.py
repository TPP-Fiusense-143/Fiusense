from .Valence import ValenceCalculator
from .Arousal import ArousalCalculator
from .FPSTracker import FpsTracker
#from common.connection import Connection
from middleware.service_queue import ServiceQueues
import ujson as json
import signal
import logging
import numpy as np
import cv2
from .Exceptions import MissingFace
from .config.config import settings
import time
import os
from configparser import ConfigParser
from common.message.message import Message,ImageUploadMessage,ValenceProcessorMessage
import base64


# Configuracion de venvs
config = ConfigParser(os.environ)
config.read("/app/valence-processor/config.ini")

#Inicializar rabbitmq
CHANNEL_NAME = os.getenv('CHANNEL_NAME', config["DEFAULT"]["CHANNEL_NAME"])
QUEUE_ORIGIN = os.getenv('QUEUE_NAME_ORIGIN', config["DEFAULT"]["QUEUE_NAME_ORIGIN"])
QUEUE_DESTINY = os.getenv('QUEUE_NAME_DESTINY', config["DEFAULT"]["QUEUE_NAME_DESTINY"])
service_queue = ServiceQueues(CHANNEL_NAME)


class Processor():
    def __init__(self):
        self.running = True
        signal.signal(signal.SIGTERM, self._handle_sigterm)

        self.counter = 0
        self.valenceCalculator = ValenceCalculator(settings.VALENCE_MODEL)
        self.arousalCalculator = ArousalCalculator()
        self.fps_tracker = FpsTracker()
        self.connection = service_queue
        #self.init_conn()

    
    # def init_conn(self, retries = 10, delay = 5):
    #     for attempt in range(retries):
    #         try:
    #             remote_rabbit = settings.REMOTE_RABBIT
    #             if remote_rabbit:
    #                 self.connection = Connection(host=settings.RABBIT_HOST, 
    #                                         port=settings.RABBIT_PORT,
    #                                         virtual_host=settings.RABBIT_VHOST, 
    #                                         user=settings.RABBIT_USER, 
    #                                         password=settings.RABBIT_PASSWORD)
    #             else:
    #                 self.connection = Connection(host="rabbitmq", port=5672)

    #             self.input_queue = self.connection.Subscriber("frames", "fanout", "valence_frames")
    #             self.output_queue = self.connection.Producer(queue_name="processed")
    #             break

    #         except Exception as e:
    #             print(f"RabbitMQ connection attempt {attempt + 1} failed: {e}")
    #             if attempt < retries - 1:
    #                 time.sleep(delay)
    #             else:
    #                 raise e

    def _handle_sigterm(self, *args):
        """
        Handles SIGTERM signal
        """
        logging.info('SIGTERM received - Shutting server down')
        self.connection.close_connection()

    def process_img(self, img_bytes):
        #image_bytes = img_body["img"]["0"]
        image_reply = {}
        nparr = np.frombuffer(bytes(img_bytes), np.uint8)

        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        image_bytes = cv2.imencode('.jpg', image)[1].tobytes()

        valence, emotions = self.valenceCalculator.predict_valence(image_bytes)
        image_reply[0] = {"valence": valence, "emotions": emotions}

        # output_json = {}
        # output_json["user_id"] = img_body["user_id"]
        # output_json["img_name"] = img_body["img_name"]
        # output_json["file_name"] = img_body["file_name"]
        # output_json["upload"] = img_body["upload"]
        # output_json["origin"] = "valence"
        # output_json["reply"] = image_reply
        
        return valence
    
    def get_valence_message(self,valence, message: ImageUploadMessage) -> ValenceProcessorMessage:
    
        return ValenceProcessorMessage(
            session_id=message.session_id,
            timestamp=message.timestamp,
            valence_value=float(valence)
        )
    
    def forward_message(self, message_to_forward: ValenceProcessorMessage):
        service_queue.push(QUEUE_DESTINY, message_to_forward)
        logging.info(f"Forwarded message to queue {QUEUE_DESTINY}: {message_to_forward.serialize()}")


    def process_message(self, ch, method, properties, message: Message):
        logging.info(f"Received message")
        #imprimo el largo del mensaje
        logging.info(f"Message length: {len(message.serialize())} bytes")
        global continue_receiving

        if not isinstance(message, ImageUploadMessage):
            logging.warning(f"Received message of type {type(message)}. Expected ImageUploadMessage.")
            service_queue.ack(ch, method)
            return

        imagen_str = message.content_base64
        image_bytes = base64.b64decode(imagen_str)


        valence32 = self.process_img(image_bytes)
        valence = float(np.float32(valence32))

        logging.info(f"Valence: {valence}, session_id: {message.session_id}")
    
        # Crear el mensaje de arousal y enviarlo a la cola de destino
        message_to_forward = self.get_valence_message(valence, message)
        self.forward_message(message_to_forward)

        # Confirmar el procesamiento del mensaje
        service_queue.ack(ch, method)

    
    def calculate_quadrant(self, arousal, valence):
        if valence >= 0 and arousal >= 0.5:
            # primer cuadrante 
            return 1
        elif valence < 0 and arousal > 0.5:
            #segundo cuadrante
            return 2
        elif valence < 0 and arousal < 0.5:
            #Tercer cuadrante 
            return 3
        else:
            #cuarto cuadrante 
            return 4  
    
    def run(self):
        while self.running:
            service_queue.pop(QUEUE_ORIGIN, self.process_message)
        #elf.input_queue.receive(self._callback)
        self.connection.close()
        logging.info("Closed all connections. Exiting valence processor.")        