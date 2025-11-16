import time
from datetime import datetime
from sqlalchemy import create_engine, Column, DateTime, String, Float, Integer, ForeignKey ,JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.exc import OperationalError, IntegrityError
from typing import Dict


DATABASE_URL = "postgresql://user:password@emotion_result_api_db:5432/emotion_result_api_db"

# Retry logic
for i in range(50):
    try:
        engine = create_engine(DATABASE_URL)
        conn = engine.connect()
        conn.close()
        break
    except OperationalError as e:
        print(f"[INFO] Intento {i+1}/50: No se pudo conectar a la base de datos. Retentando en 3s...")
        time.sleep(3)
else:
    raise Exception("No se pudo establecer conexión con la base de datos después de 50 intentos.")

SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

# Modelos
class EmotionResultWindowEmotion(Base):
    __tablename__ = "emotion_results_window_emotion"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String, ForeignKey("sessions.id"))
    window = Column(String)
    feeling = Column(String)
    session = relationship("Session", back_populates="emotion_results_window_emotion")

class EmotionResultWindowMetric(Base):
    __tablename__ = "emotion_results_window_metric"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String, ForeignKey("sessions.id"))
    window = Column(String)
    metric = Column(String)
    avg_value = Column(Float)
    weighted_value = Column(Float)
    session = relationship("Session", back_populates="emotion_results_window_metric")

class EmotionResultWindowSource(Base):
    __tablename__ = "emotion_results_window_source"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String, ForeignKey("sessions.id"))
    window = Column(String)
    source = Column(String)
    metric = Column(String)
    avg_value = Column(Float)
    session = relationship("Session", back_populates="emotion_results_window_source")

class EmotionResultWindowSourceDetail(Base):
    __tablename__ = "emotion_results_window_source_detail"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String, ForeignKey("sessions.id"))
    window = Column(String)
    source = Column(String)
    metric = Column(String)
    value = Column(Float)
    session = relationship("Session", back_populates="emotion_results_window_source_detail")
    
class Session(Base):
    __tablename__ = "sessions"

    id = Column(String, primary_key=True)
    context_video_id = Column(Integer, ForeignKey("contexts_videos.id"), nullable=True)
    start_time = Column(DateTime, nullable=False, default=datetime.utcnow)
    end_time = Column(DateTime, nullable=True)
    valence = Column(Float, nullable=True)
    arousal = Column(Float, nullable=True)
    feeling = Column(String, nullable=True)
    context_video = relationship("ContextVideo", back_populates="sessions")
    emotion_results_window_emotion = relationship("EmotionResultWindowEmotion", back_populates="session")
    emotion_results_window_metric = relationship("EmotionResultWindowMetric", back_populates="session")
    emotion_results_window_source = relationship("EmotionResultWindowSource", back_populates="session")
    emotion_results_window_source_detail = relationship("EmotionResultWindowSourceDetail", back_populates="session")
    

class ContextVideo(Base):
    __tablename__ = "contexts_videos"

    id = Column(Integer, primary_key=True, autoincrement=True)
    description = Column(String, nullable=False)
    url = Column(String, nullable=False)
    sessions = relationship("Session", back_populates="context_video")


class ConfigParams(Base):
    __tablename__ = "config_request"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    value = Column(Float)

    #id = Column(Integer, primary_key=True, index=True)
    #ponderaciones = Column(JSON)
    #windowSizeSec = Column(Integer)
    #fps = Column(Integer)

# Seeds
def seed_initial_data():
    """Inserta los contextos iniciales si la tabla está vacía."""
    session = SessionLocal()
    Base.metadata.create_all(bind=engine)


    if session.query(ContextVideo).first():
        print("[INFO] Contextos ya existen, no se insertan duplicados.")
        session.close()
        return
    else:
        data = [
            ContextVideo(description="Argentina campeón del mundo", url="https://www.youtube.com/embed/0tcpQWppC7s"),
            ContextVideo(description="Choque Avión", url="https://www.youtube.com/embed/J6_z6FWoKFk"),
            ContextVideo(description="Conejo", url="https://www.w3schools.com/html/mov_bbb.mp4"),
            ContextVideo(description="flor", url="https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4"),
            ContextVideo(description="Bebe", url="https://storage.googleapis.com/videos_fiusense/28.1.mp4")
        ]
        try:
            session.add_all(data)
            session.commit()
            print("[INFO] Datos iniciales insertados correctamente")
        except IntegrityError:
            session.rollback()
            print("[WARN] Error al insertar los datos iniciales.")
        finally:
            session.close()


    if session.query(ConfigParams).first():
        print("[INFO] ConfigParams ya existen, no se insertan duplicados.")
        session.close()
        return
    else:
        data = [
            ConfigParams(name="HeartRateArousal", value=1.0),
            ConfigParams(name="DeepfaceArousal", value=0.01),
            ConfigParams(name="DeepfaceValence", value=1.0),
            ConfigParams(name="ArousalProcessor", value=1.0),
            ConfigParams(name="ValenceProcessor", value=1.0),
            ConfigParams(name="windowSizeSec", value=3.0),
            ConfigParams(name="fps", value=1.0)
        ]
        try:
            session.add_all(data)
            session.commit()
            print("[INFO] Datos iniciales insertados correctamente")
        except IntegrityError:
            session.rollback()
            print("[WARN] Error al insertar los datos iniciales.")
        finally:
            session.close()

