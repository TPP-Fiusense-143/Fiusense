from fastapi import APIRouter, HTTPException
from emotion_result_api.db import ContextVideo, SessionLocal

router = APIRouter(prefix="", tags=["Emotion Result"])

@router.get("/get-contexts-videos")
def get_contexts_videos():
    db = SessionLocal()
    try:
        context_videos = db.query(ContextVideo).all()
        if not context_videos:
            raise HTTPException(status_code=404, detail="No data found")

        return context_videos
    finally:
        db.close()