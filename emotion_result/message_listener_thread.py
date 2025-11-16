from threading import Thread
from common.message.message import *
import logging
from typing import cast
import threading
from datetime import datetime
from configparser import ConfigParser
import requests
import os

config = ConfigParser(os.environ)
config.read("/app/emotion_result/config.ini")
EMOTION_RESULT_API_URL = os.getenv("EMOTION_RESULT_API_URL", config["DEFAULT"]["EMOTION_RESULT_API_URL"])

class MessageListenerThread():
    def __init__(self, service_queue, queue_origin):
        self.service_queue = service_queue
        self.queue_origin = queue_origin
        self.continue_receiving = True
        self.thread = Thread(target=self.run, name="MessageListenerThread")
        self.messages_lock = threading.Lock()
        self.messages = {}
        self.t0 = None
        self.current_session_id = None
        self.window_size_sec = None

    def start(self):
        self.thread.start()
        logging.info(f"MessageListenerThread started")

    def run(self):
        while self.continue_receiving:
            self.get_new_heart_rate_data()

    def join(self):
        self.thread.join()
    
    def get_new_heart_rate_data(self):
        self.service_queue.pop(self.queue_origin, self.process_message)


    def fetch_window_size_sec(self):
        try:
            url = f"{EMOTION_RESULT_API_URL}/get-config-params"
            logging.info(f"Fetching config params from {url}...")
            res = requests.get(url, timeout=5)

            if res.status_code != 200:
                logging.warning(f"Config endpoint returned {res.status_code}: {res.text}")
                return None
            
            data = res.json()
            logging.info(f"Config params received: {data}")

            # Si existe el windowSizeSec en la tabla/config
            if "windowSizeSec" in data:
                return float(data["windowSizeSec"])

            return None

        except Exception as e:
            logging.error(f"Error fetching window size: {e}")
            return None

    def process_message(self, ch, method, properties, message: Message):
        global continue_receiving

        # Asegurarse de que el mensaje es de un tipo conocido
        if not message.message_type in MESSAGE_TYPES:
            logging.warning(f"Received message of type {message.message_type}. Expected one of {list(MESSAGE_TYPES.keys())}.")
            self.service_queue.ack(ch, method)
            return

        logging.info(f"Received message of type {message.message_type}: {message.serialize()}")
        
        # Ahora se chequea cuando llega un nuevo DeepfaceMessage, si t0 era None o si la current_session es distinta a la sesion que llega ahora
        # Cualquiera de esas dos que se cumpla, significan que una nueva sesion comienza, por lo que se resetea el t0
        # Tambien seteamos la nueva current_session_id
        if message.message_type == "DeepfaceMessage" and (self.t0 is None or message.session_id != self.current_session_id):
            try:
                self.t0 = datetime.fromisoformat(message.timestamp)
                self.current_session_id = message.session_id
                # En cada iteracion de sessions, va a buscar el delta_ de ventanas por si se ajusto.
                self.window_size_sec = self.fetch_window_size_sec()
                logging.info(f"New session: {message.session_id}.  t0 fixed to: {self.t0}")
            except Exception as e:
                logging.warning(f"Invalid timestamp to fix t0: {message.timestamp} -> {e}")

        # Guardar el mensaje entrante
        with self.messages_lock:
            logging.info(f"Storing message: {message.serialize()}")
            if message.message_type not in self.messages:
                self.messages[message.message_type] = []
            self.messages[message.message_type].append(message)

        # Confirmar el procesamiento del mensaje
        self.service_queue.ack(ch, method)

    def get_current_messages(self) -> dict[str, list[Message]]:
        with self.messages_lock:
            return self.messages.copy()
    
    def discard_old_messages(self):
        with self.messages_lock:
            for key in list(self.messages.keys()):
                self.messages[key] = []