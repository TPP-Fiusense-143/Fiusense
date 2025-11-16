import math

emotion_map = {
    "happy":      (0.8, 0.7),
    "sad":        (-0.6, 0.3),
    "angry":      (-0.7, 0.8),
    "fear":       (-0.8, 0.9),
    "surprise":   (0.4, 0.9),
    "disgust":    (-0.6, 0.6),
    "neutral":    (0.0, 0.2),
    "excited":    (0.9, 0.9),
    "calm":       (0.6, 0.1),
    "anxious":    (-0.4, 0.8),
    "bored":      (-0.2, 0.1),
    "content":    (0.7, 0.3),
    "relaxed":    (0.5, 0.2),
    "confused":   (-0.3, 0.5),
    "surprised_neg": (-0.2, 0.9),
    "joy":        (0.9, 0.8),
    "love":       (0.9, 0.6),
    "pride":      (0.8, 0.7),
    "shame":      (-0.7, 0.4),
    "guilt":      (-0.6, 0.5),
    "jealousy":   (-0.5, 0.6),
    "nostalgia":  (0.2, 0.3),
    "hope":       (0.6, 0.7),
    "relief":     (0.5, 0.4),
    "embarrassed":(-0.4, 0.5),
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


# def get_ponderaciones():
#     try:
#         response = requests.get("http://localhost:8004/get-config-params")
#         response.raise_for_status()
#         data = response.json()
#         return data["ponderaciones"]
#     except Exception as e:
#         logging.error(f"Error obteniendo ponderaciones: {e}")
#         # Valores por defecto si falla la API:
#         return {
#             "heartRateArousal": 1.0,
#             "DeepfaceArousal": 1.0,
#             "DeepfaceValence": 1.0,
#             "ArousalProcessor": 1.0,
#             "ValenceProcessor": 1.0
#         }

# def calculate_with_weights(valence_list, arousal_list, ponderaciones):
#     weighted_valence = (
#         valence * (
#             ponderaciones.get("DeepfaceValence", 1.0) +
#             ponderaciones.get("ValenceProcessor", 1.0)
#         ) / 2
#     )
#     weighted_arousal = (
#         arousal * (
#             ponderaciones.get("heartRateArousal", 1.0) +
#             ponderaciones.get("DeepfaceArousal", 1.0) +
#             ponderaciones.get("ArousalProcessor", 1.0)
#         ) / 3
#     )
#     return weighted_valence, weighted_arousal