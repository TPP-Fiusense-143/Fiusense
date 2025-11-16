from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import uuid
from emotion_result_api.db import Session, SessionLocal
from datetime import datetime

router = APIRouter(prefix="", tags=["Emotion Result"])

@router.get("/sessions")
def get_sessions():
    db = SessionLocal()
    try:
        sessions = db.query(Session).order_by(Session.start_time.desc()).all()
        if not sessions:
            raise HTTPException(status_code=404, detail="No sessions found")
        return sessions
    finally:
        db.close()


class SessionCreate(BaseModel):
    id: str | None = None
    context_video_id: int | None = None
    start_time: datetime
    end_time: datetime | None = None

@router.post("/sessions")
def create_session(session_data: SessionCreate):
    db = SessionLocal()
    try:
        # Si no se pasa un ID, generamos un UUID automáticamente
        session_id = session_data.id or str(uuid.uuid4())

        new_session = Session(
            id=session_id,
            context_video_id=session_data.context_video_id,
            start_time=session_data.start_time,
            end_time=session_data.end_time
        )

        db.add(new_session)
        db.commit()
        db.refresh(new_session)
        return new_session

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.get("/sessions/{session_id}")
def get_session_by_id(session_id: str):
    db = SessionLocal()
    try:
        session = db.query(Session).filter(Session.id == session_id).first()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        return session
    finally:
        db.close()


@router.get("/get-context-from-session/{session_id}")
def get_contexts_videos(session_id: str):
    db = SessionLocal()
    try:
        # Find the session first
        session = db.query(Session).filter(Session.id == session_id).first()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Get the associated context video
        if not session.context_video:
            raise HTTPException(status_code=404, detail="No context video associated with this session")

        return session.context_video
    finally:
        db.close()