import math

emotion_map = {
    "happy":      (0.8, 0.7 * 2 - 1),
    "sad":        (-0.6, 0.3 * 2 - 1),
    "angry":      (-0.7, 0.8 * 2 - 1),
    "fear":       (-0.8, 0.9 * 2 - 1),
    "surprise":   (0.4, 0.9 * 2 - 1),
    "disgust":    (-0.6, 0.6 * 2 - 1),
    "neutral":    (0.0, 0.2 * 2 - 1),
}


def distancia_euclidea(val1, arous1, val2, arous2):
    return math.sqrt((val1 - val2)**2 + (arous1 - arous2)**2)


def calculated_emotion(valence, arousal):
    emocion_cercana = "neutral"
    min_distancia = float('inf')

    for emocion, (val_ref, arous_ref) in emotion_map.items():
        dist = distancia_euclidea(valence, arousal, val_ref, arous_ref)
        if dist < min_distancia:
            min_distancia = dist
            emocion_cercana = emocion

    return emocion_cercana