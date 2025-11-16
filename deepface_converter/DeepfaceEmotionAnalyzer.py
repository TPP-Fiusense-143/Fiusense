from deepface import DeepFace
import numpy as np
import cv2

class DeepfaceResult:
    def __init__(self, emotion, valence, arousal, details):
        self.emotion = emotion
        self.valence = valence
        self.arousal = arousal
        self.details = details


class DeepfaceEmotionAnalyzer:
    def __init__(self):
        # Mapeo emoción → (valencia, arousal)
        self.emotion_map = {
            "happy":     (0.8, 0.05),   # Original: 0.4
            "sad":       (-0.6, -0.75),  # Original: -0.4
            "angry":     (-0.7, 0.25),   # Original: 0.6
            "fear":      (-0.8, 0.45),   # Original: 0.8
            "surprise":  (0.4, 0.45),   # Original: 0.8
            "disgust":   (-0.6, -0.15),  # Original: 0.2
            "neutral":   (0.0, -0.95)    # Original: -0.6
        }

    def analyze(self, image_bytes) -> DeepfaceResult:
        nparr = np.frombuffer(image_bytes, np.uint8)
        img_np = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if img_np is None:
            raise ValueError("La imagen no pudo ser decodificada desde bytes.")

        result = DeepFace.analyze(img_path=img_np, actions=['emotion'], enforce_detection=False)

        emotions = result[0]["emotion"]
        dominant_emotion = result[0]["dominant_emotion"]

        # Normalizar probabilidades
        total = sum(emotions.values())
        if total == 0:
            probs = {e: 0 for e in emotions}
        else:
            probs = {e: v / total for e, v in emotions.items()}

        # Calcular valencia y arousal ponderados
        valence = sum(probs[e] * self.emotion_map[e][0] for e in probs)
        arousal = sum(probs[e] * self.emotion_map[e][1] for e in probs)

        print(f"Dominant emotion: {dominant_emotion}")
        print(f"Weighted Valence: {valence:.3f}, Weighted Arousal: {arousal:.3f}")

        return DeepfaceResult(
            emotion=dominant_emotion,
            valence=float(valence),
            arousal=float(arousal),
            details=result[0]
        )

