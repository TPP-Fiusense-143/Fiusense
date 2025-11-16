from typing import List, Optional, Dict
from fastapi import APIRouter, HTTPException
from sqlalchemy import func, case
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import desc
from emotion_result_api.db import EmotionResultWindowMetric, EmotionResultWindowSource, EmotionResultWindowEmotion, EmotionResultWindowSourceDetail, SessionLocal, ConfigParams
import logging
from pydantic import BaseModel
from emotion_result_api.routers.emotion_mapping import calculated_emotion
from typing import Dict
# from emotion_result_api.routers.common import ponderate

router = APIRouter(prefix="", tags=["Emotion Result"])

def ponderate(sources: list[tuple[str, float]], ponderaciones: dict[str, float], metric: str) -> float:
    """
    Calcula el promedio ponderado de las fuentes.
    sources: lista de tuplas (source_name, value)
    ponderaciones: dict con ponderaciones de cada fuente (entre 0 y 1)
    """
    total_weight = 0.0
    weighted_sum = 0.0

    for source_name, value in sources:
        w = ponderaciones.get(map(source_name, metric), 1.0)  # si no está definida, usa peso 1
        weighted_sum += value * w
        total_weight += w

    if total_weight == 0:
        return 0.0  # todas las ponderaciones en 0 → resultado neutro

    return weighted_sum / total_weight

mapper = {
    "HeartRateArousalMessage-arousal": "HeartRateArousal",
    "ValenceProcessorMessage-valence": "ValenceProcessor",
    "DeepfaceMessage-valence": "DeepfaceValence",
    "DeepfaceMessage-arousal": "DeepfaceArousal",
    "ArousalProcessorMessage-arousal": "ArousalProcessor",
}

def map(source, metric):
    key = f"{source}-{metric}"
    if (key not in mapper):
        logging.warning(f"Key no encontrada para {key}, devuelve default")
        return ""
    
    return mapper[key]

# {
#   "session_id": "9c3d1e57-1c94-4b02-bc54-6c6d08e36b20",
#   "windows": {
#     "0s-3s": {
#       "HeartrateArousalMessage": {
#         "arousal": [0.65, 0.62, 0.63, 0.61]
#       },
#       "DeepfaceMessage": {
#         "valence": [0.12, 0.14, 0.11]
#       }
#     },
#     "3s-6s": {
#       "HeartrateArousalMessage": {
#         "arousal": [0.70, 0.74, 0.72],
#         "valence": [0.10, 0.08, 0.09]
#       },
#     }
#   }
# }



# {
#   "session_id": "9c3d1e57-1c94-4b02-bc54-6c6d08e36b20",
#   "windows": {
#     "0s-3s": {
#       "DeepfaceMessage": {
#         "valence": [0.65]
#       }
#     "3s-6s": {
#       "HeartrateArousalMessage": {
#         "arousal": [0.70, 0.74, 0.72],
#         "valence": [0.10, 0.08, 0.09]
#       },
#       "DeepfaceMessage" : {
#         "valence": [0.15, 0.2, 0.3]
#        }
#     },
# }


class SourceData(BaseModel):
    valence: Optional[List[float]] = None
    arousal: Optional[List[float]] = None

class EmotionResultDTO(BaseModel):
    session_id: str
    windows: Dict[str, Dict[str, SourceData]]

class ConfigRequest(BaseModel):
    name: str
    value: float

@router.post("/upload-emotion-data")
async def upload_emotion_data(payload: EmotionResultDTO):
    print("/upload-emotion-data\n")
    print(payload)
    print("\n\n")
    db = SessionLocal()
    session_id = payload.session_id
    try:
        rows_to_add = []

        for window_label, sources in payload.windows.items():
            for source_name, source_data in sources.items():

                # Insertamos una fila por cada valor de valence/arousal
                if source_data.valence:
                    for v in source_data.valence:
                        rows_to_add.append(
                            EmotionResultWindowSourceDetail(
                                window=window_label,
                                source=source_name,
                                metric="valence",
                                value=v,
                                session_id=session_id
                            )
                        )

                if source_data.arousal:
                    for a in source_data.arousal:
                        rows_to_add.append(
                            EmotionResultWindowSourceDetail(
                                window=window_label,
                                source=source_name,
                                metric="arousal",
                                value=a,
                                session_id=session_id
                            )
                        )

        # Bulk insert

        for row in rows_to_add:
            print("Insertando: ", row)
            print("\n")


        db.add_all(rows_to_add)
        db.commit()

        # Actualizamos EmotionResultWindowSource
        windows_affected = list(payload.windows.keys())
        aggregates = (
            db.query(
                EmotionResultWindowSourceDetail.window,
                EmotionResultWindowSourceDetail.source,
                EmotionResultWindowSourceDetail.metric,
                func.avg(EmotionResultWindowSourceDetail.value).label("avg_value")
            )
            .filter(EmotionResultWindowSourceDetail.session_id == session_id, 
                    EmotionResultWindowSourceDetail.window.in_(windows_affected))
            .group_by(
                EmotionResultWindowSourceDetail.window,
                EmotionResultWindowSourceDetail.source,
                EmotionResultWindowSourceDetail.metric
            )
            .all()
        )

        updated = 0
        inserted = 0

        print("-----Actualizando tabla EmotionResultWindowSource-----")
        for agg in aggregates:
            existing = db.query(EmotionResultWindowSource).filter_by(
                session_id=session_id,
                window=agg.window,
                source=agg.source,
                metric=agg.metric
            ).first()

            if existing:
                print("Antes de modificar: ", existing)
                existing.avg_value = agg.avg_value
                updated += 1
                print("Modificano: ", existing)
            else:
                new_row = EmotionResultWindowSource(
                    session_id=session_id,
                    window=agg.window,
                    source=agg.source,
                    metric=agg.metric,
                    avg_value=agg.avg_value,
                )
                print("Nuevo registro: ", new_row)
                db.add(new_row)
                inserted += 1

        db.commit()

        logging.info(
            f"[EmotionResultWindowSource] Upserted {inserted + updated} aggregate rows for session {session_id} "
            f"({inserted} inserted, {updated} updated)."
        )

        # Actualizamos EmotionResultWindowMetric
        # aggregates = (
        #     db.query(
        #         EmotionResultWindowSourceDetail.window,
        #         EmotionResultWindowSourceDetail.metric,
        #         func.avg(EmotionResultWindowSourceDetail.value).label("avg_value")
        #     )
        #     .filter(
        #         EmotionResultWindowSourceDetail.session_id == session_id,
        #         EmotionResultWindowSourceDetail.window.in_(windows_affected)
        #     )
        #     .group_by(
        #         EmotionResultWindowSourceDetail.window,
        #         EmotionResultWindowSourceDetail.metric
        #     )
        #     .all()
        # )

        aggregates = (
            db.query(
                EmotionResultWindowSource.window,
                EmotionResultWindowSource.metric,
                func.avg(EmotionResultWindowSource.avg_value).label("avg_value")
                # ponderado(EmotionResultWindowSource.avg_value).label("weighted_value"), ponderaciones)
            )
            .filter(
                EmotionResultWindowSource.session_id == session_id,
                EmotionResultWindowSource.window.in_(windows_affected)
            )
            .group_by(
                EmotionResultWindowSource.window,
                EmotionResultWindowSource.metric
            )
            .all()
        )


        # 🔹 Calcular weighted_value (promedio ponderado) para cada ventana y métrica
        rows = db.query(ConfigParams).all()
        ponderaciones = {}
        for row in rows:
            ponderaciones[row.name] = row.value

        print("ponderaciones: ", ponderaciones)

        weighted_values = {}
        for agg in aggregates:
            # Traer los valores por fuente para esta ventana y métrica
            source_values = (
                db.query(EmotionResultWindowSource.source, EmotionResultWindowSource.avg_value)
                .filter(
                    EmotionResultWindowSource.session_id == session_id,
                    EmotionResultWindowSource.window == agg.window,
                    EmotionResultWindowSource.metric == agg.metric
                )
                .all()
            )

            print("source_values: ", source_values)

            # Calcular el ponderado usando la función existente
            weighted_value = ponderate([(s, v) for s, v in source_values], ponderaciones, agg.metric)
            weighted_values[(agg.window, agg.metric)] = weighted_value

        # Agregar el valor ponderado a cada aggregate (simulando columna adicional)
        # for agg in aggregates:
        #     setattr(agg, "weighted_value", weighted_values.get((agg.window, agg.metric), agg.avg_value))

        # Crear una lista con los resultados agregados + weighted_value
        aggregated_results = []
        for agg in aggregates:
            weighted_value = weighted_values.get((agg.window, agg.metric), agg.avg_value)
            aggregated_results.append({
                "window": agg.window,
                "metric": agg.metric,
                "avg_value": agg.avg_value,
                "weighted_value": weighted_value
            })



        upserted = 0
        inserted = 0
        updated = 0

        print("-----Actualizando tabla EmotionResultWindowMetric-----")

        for agg in aggregated_results:
            # Buscar si ya existe
            existing = db.query(EmotionResultWindowMetric).filter_by(
                session_id=session_id,
                window=agg["window"],
                metric=agg["metric"]
            ).first()

            if existing:
                print("Antes de modificar: ", existing)
                existing.avg_value = agg["avg_value"]
                existing.weighted_value = agg["weighted_value"]
                updated += 1
                print("Modificado: ", existing)
            else:
                new_row = EmotionResultWindowMetric(
                    session_id=session_id,
                    window=agg["window"],
                    metric=agg["metric"],
                    avg_value=agg["avg_value"],
                    weighted_value=agg["weighted_value"]
                )
                print("Insertando: ", new_row)
                db.add(new_row)
                inserted += 1

            upserted += 1

        db.commit()

        logging.info(
            f"Upserted {upserted} emotion result rows for session {session_id} "
            f"({inserted} inserted, {updated} updated)."
        )


        aggregates = (
            db.query(
                EmotionResultWindowMetric.window,
                func.avg(
                    case(
                        (EmotionResultWindowMetric.metric == "valence", EmotionResultWindowMetric.weighted_value),
                        else_=None
                    )
                ).label("avg_valence"),
                func.avg(
                    case(
                        (EmotionResultWindowMetric.metric == "arousal", EmotionResultWindowMetric.weighted_value),
                        else_=None
                    )
                ).label("avg_arousal")
            )
            .filter(
                EmotionResultWindowMetric.session_id == session_id,
                EmotionResultWindowMetric.window.in_(windows_affected)
            )
            .group_by(EmotionResultWindowMetric.window)
            .all()
        )


        upserted = 0
        inserted = 0
        updated = 0

        print("-----Actualizando tabla EmotionResultWindowEmotion-----")
        # 2️⃣ Recorrer cada ventana y calcular feeling
        for agg in aggregates:
            valence_avg = agg.avg_valence or 0
            arousal_avg = agg.avg_arousal or 0

            feeling = calculated_emotion(valence_avg, arousal_avg)

            # 3️⃣ Buscar si ya existe el registro
            existing = db.query(EmotionResultWindowEmotion).filter_by(
                session_id=session_id,
                window=agg.window
            ).first()

            if existing:
                print("Antes de modificar: ", existing)
                existing.feeling = feeling
                updated += 1
                print("Modificado: ", existing)
            else:
                new_row = EmotionResultWindowEmotion(
                    session_id=session_id,
                    window=agg.window,
                    feeling=feeling
                )
                print("Insertado: ", new_row)
                db.add(new_row)
                inserted += 1

            upserted += 1

        # 4️⃣ Commit final
        db.commit()

        logging.info(
            f"Upserted {upserted} window emotion rows for session {session_id} "
            f"({inserted} inserted, {updated} updated)."
        )

        logging.info(f"Saved {len(rows_to_add)} emotion details.")
        return {"status": "saved", "rows_inserted": len(rows_to_add)}

    except SQLAlchemyError as e:
        db.rollback()
        logging.error(f"Database error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/get-emotion-data/{session_id}/{window_label}")
def get_emotion_data(session_id: str, window_label: str):
    db = SessionLocal()
    try:
        # Traer todos los resultados por ventana y sesión
        results = db.query(EmotionResultWindowSource).filter(
            EmotionResultWindowSource.window == window_label,
            EmotionResultWindowSource.session_id == session_id
        ).all()

        if not results:
            raise HTTPException(status_code=404, detail="No data found for given window")

        # Construir diccionario: {source: {metric: avg_value}}
        data = {}
        for row in results:
            if row.source not in data:
                data[row.source] = {}
            data[row.source][row.metric] = row.avg_value

        # Obtener el feeling de la ventana desde EmotionResultWindowEmotion
        feeling_row = db.query(EmotionResultWindowEmotion).filter(
            EmotionResultWindowEmotion.window == window_label,
            EmotionResultWindowEmotion.session_id == session_id
        ).first()
        feeling = feeling_row.feeling if feeling_row else None

        return {
            "window": window_label,
            "data": data,
            "feeling": feeling
        }
    finally:
        db.close()


@router.get("/get-last-window/{session_id}")
def get_last_window(session_id: str):
    db = SessionLocal()
    try:
        last_entry = db.query(EmotionResultWindowEmotion
            ).filter(EmotionResultWindowEmotion.session_id == session_id
            ).order_by(desc(EmotionResultWindowEmotion.id)).first()
        if not last_entry:
            raise HTTPException(status_code=404, detail="No data found")
        return {"last_window": last_entry.window}
    finally:
        db.close()


@router.post("/save-config-params")
def save_config_params(config: List[ConfigRequest]):
    db = SessionLocal()
    try:
        #Borrar la config anterior
        db.query(ConfigParams).delete()
        db.commit()

        for config_param in config:
            new_config = ConfigParams(
                name=config_param.name,
                value=config_param.value
            )
            db.add(new_config)

        db.commit()
        return {"status": "config saved"}

    except SQLAlchemyError as e:
        db.rollback()
        logging.error(f"Database error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.get("/get-config-params")
def get_config_params():
    db = SessionLocal()
    try:
        rows = db.query(ConfigParams).all()

        if not rows:
            return {
                "HeartRateArousal": 1,
                "DeepfaceArousal": 0.01,
                "DeepfaceValence": 1,
                "ArousalProcessor": 1,
                "ValenceProcessor": 1,
                "windowSizeSec": 3,
                "fps": 1
            }

        result = {row.name: row.value for row in rows}
        return result


    finally:
        db.close()