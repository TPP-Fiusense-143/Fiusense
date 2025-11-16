def get_ponderaciones():
    try:
        res = requests.get("http://emotion_result_api:8004/get-config-params")  
        return res.json()["ponderaciones"]
    except Exception:
        return {
            "heartRateArousal": 1.0,
            "DeepfaceArousal": 1.0,
            "DeepfaceValence": 1.0,
            "ArousalProcessor": 1.0,
            "ValenceProcessor": 1.0
        }

def ponderate(source, metric):
    ponderaciones = get_ponderaciones()
    def ponderation_func(source, metric):
        key = ""
        if source == "HeartrateArousalMessage" and metric == "arousal":
            key = "heartRateArousal"
        elif source == "DeepfaceMessage" and metric == "arousal":
            key = "DeepfaceArousal"
        elif source == "DeepfaceMessage" and metric == "valence":
            key = "DeepfaceValence"
        elif source == "ArousalProcessor" and metric == "arousal":
            key = "ArousalProcessor"
        elif source == "ValenceProcessor" and metric == "valence":
            key = "ValenceProcessor"
        return ponderaciones.get(key, 1.0)
    return ponderation_func(source, metric)
