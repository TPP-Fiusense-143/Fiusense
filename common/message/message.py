from dataclasses import dataclass, asdict
import json
from typing import Type, Dict

class Message:
    message_type: str

    def serialize(self) -> str:
        data = asdict(self)  # Funciona porque las subclases son dataclasses
        data['message_type'] = self.message_type
        return json.dumps(data)

    @classmethod
    def deserialize(cls, data: str) -> "Message":
        parsed = json.loads(data)
        msg_type = parsed.pop("message_type")
        if msg_type not in MESSAGE_TYPES:
            raise ValueError(f"Tipo de mensaje desconocido: {msg_type}")
        message_cls = MESSAGE_TYPES[msg_type]
        return message_cls(**parsed)

@dataclass
class HeartrateMessage(Message):
    username: str
    timestamp: str
    session_id: str = ""
    heart_rate_value: float = None
    message_type: str = "HeartrateMessage"

@dataclass
class HeartrateArousalMessage(Message):
    username: str
    timestamp: str
    session_id: str = ""
    arousal_value: float = None
    message_type: str = "HeartrateArousalMessage"

@dataclass
class DeepfaceMessage(Message):
    timestamp: str
    session_id: str = ""
    arousal_value: float = None
    valence_value: float = None
    message_type: str = "DeepfaceMessage"

@dataclass
class ArousalProcessorMessage(Message):
    timestamp: str
    session_id: str = ""
    arousal_value: float = None
    message_type: str = "ArousalProcessorMessage"


@dataclass
class ValenceProcessorMessage(Message):
    timestamp: str
    session_id: str = ""
    valence_value: float = None
    message_type: str = "ValenceProcessorMessage"

@dataclass
class ImageUploadMessage(Message):
    filename: str
    content_type: str
    content_base64: str
    username: str
    timestamp: str
    session_id: str = ""
    message_type: str = "ImageUploadMessage"


MESSAGE_TYPES: Dict[str, Type[Message]] = {
    "HeartrateMessage": HeartrateMessage,
    "HeartrateArousalMessage": HeartrateArousalMessage,
    "DeepfaceMessage": DeepfaceMessage,
    "ImageUploadMessage": ImageUploadMessage,
    "ArousalProcessorMessage": ArousalProcessorMessage,
    "ValenceProcessorMessage": ValenceProcessorMessage,
}