import pika
import time
from common.message.message import Message
import socket

class ServiceQueues:
    def __init__(self, connection_name):
        self.connection_name = connection_name
        self.channel = None
        self.connection = None
        self._connect_with_retries()
    
    def _connect_with_retries(self, max_retries=10, delay=10):
        credentials = pika.PlainCredentials("admin", "admin")
        for attempt in range(max_retries):
            try:
                self.connection = pika.BlockingConnection(pika.ConnectionParameters(
                    host=self.connection_name,
                    port=5672,
                    credentials=credentials,
                    heartbeat=300
                ))
                self.channel = self.connection.channel()
                print(f"[ServiceQueues] Conectado exitosamente a RabbitMQ en intento {attempt+1}")
                return
            except (pika.exceptions.AMQPConnectionError, pika.exceptions.AMQPChannelError, socket.error) as e:
                print(f"Intento {attempt+1}/{max_retries} - Esperando a que RabbitMQ esté disponible... {e}")
                time.sleep(delay)
        raise ConnectionError("No se pudo conectar a RabbitMQ después de varios intentos.")

    def push(self, queue_name: str, msg: Message, max_retries=3, delay=2):
        for attempt in range(max_retries):
            try:
                # Asegurar la cola
                self.channel.queue_declare(queue=queue_name, durable=True)

                # Intentar publicar
                self.channel.basic_publish(
                    exchange='',
                    routing_key=queue_name,
                    body=msg.serialize()
                )
                
                return True  # Éxito

            except (pika.exceptions.AMQPConnectionError, pika.exceptions.AMQPChannelError, socket.error) as e:
                print(f"[push] Error publicando mensaje. Intento {attempt+1}/{max_retries}. Error: {e}")

                # Intentar reconectar
                try:
                    self._connect_with_retries()
                except Exception as err:
                    print(f"[push] Falló la reconexión: {err}")

                time.sleep(delay)

        raise ConnectionError(f"[push] No se pudo enviar el mensaje a {queue_name} después de {max_retries} intentos.")

    
    def pop(self, queue_name: str, callback):
        try:
            self.channel.queue_declare(queue=queue_name, durable=True)

            def new_callback(ch, method, properties, body):
                message = Message.deserialize(body)
                callback(ch, method, properties, message)

            self.channel.basic_consume(
                queue=queue_name, 
                on_message_callback=new_callback,
            )

            self.channel.start_consuming()
        except pika.exceptions.AMQPConnectionError:
            print("[pop] Desconectado de rabbit")
            return False
            
        except Exception as e:
            raise e
    

    def ack(self, ch, method):
        ch.basic_ack(delivery_tag = method.delivery_tag)

    def close_connection(self):
        try:
            if self.connection and not self.connection.is_closed:
                self.connection.close()
        except pika.exceptions.AMQPConnectionError:
            print("[close_connection] Desconectado de rabbit")
        except Exception as e:
            raise e

    def purge(self, queue_name):
        try:
            if self.connection and not self.connection.is_closed:
                self.channel.queue_purge(queue=queue_name)
        except pika.exceptions.AMQPConnectionError:
            print("[purge] Desconectado de rabbit")
        except Exception as e:
            raise e