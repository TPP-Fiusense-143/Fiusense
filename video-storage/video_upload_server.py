from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from uuid import uuid4
import os
import shutil
import logging
import subprocess

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # podés usar ["*"] durante desarrollo
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

print("New version 2")

SAVE_DIR = "face_videos"
os.makedirs(SAVE_DIR, exist_ok=True)

SAVE_DIR_CONTEXT = "context_videos"
os.makedirs(SAVE_DIR_CONTEXT, exist_ok=True)


@app.post("/upload_video/")
async def upload_video(file: UploadFile = File(...), username: str = Form(...), session_id: str = Form(...)):
    try:
        user_dir = os.path.join(SAVE_DIR, username)
        os.makedirs(user_dir, exist_ok=True)
        
        save_path = os.path.join(user_dir, f"{session_id}.webm")
        with open(save_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        print(f"Saved file {save_path}, size: {os.path.getsize(save_path)} bytes")
        return JSONResponse(content={"uid": session_id, "username": username}, status_code=200)
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

@app.post("/upload_context/")
async def upload_context(file: UploadFile = File(...), uid: str = Form(...), username: str = Form(...)):
    try:
        user_dir = os.path.join(SAVE_DIR_CONTEXT, username)
        os.makedirs(user_dir, exist_ok=True)
        
        save_path = os.path.join(user_dir, f"{uid}.webm")
        with open(save_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        print(f"Saved file {save_path}, size: {os.path.getsize(save_path)} bytes")
        return JSONResponse(content={"uid": uid, "username": username}, status_code=200)
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

@app.get("/get_video/{uid}")
async def get_video(uid: str, type: str = "face", username: str = None):
    """
    type=face => from face_videos/
    type=context => from context_videos/
    username => optional, if provided will look in user's folder first
    """
    if type not in ["face", "context"]:
        raise HTTPException(status_code=400, detail="Invalid type. Must be 'face' or 'context'.")

    directory = SAVE_DIR if type == "face" else SAVE_DIR_CONTEXT
    
    # If username provided, try user's folder first
    if username:
        user_video_path = os.path.join(directory, username, f"{uid}.webm")
        if os.path.exists(user_video_path):
            return FileResponse(user_video_path, media_type="video/webm", filename=f"{uid}.webm")
    
    # Fallback: search in all user directories
    if os.path.exists(directory):
        for user_folder in os.listdir(directory):
            user_path = os.path.join(directory, user_folder)
            if os.path.isdir(user_path):
                video_path = os.path.join(user_path, f"{uid}.webm")
                if os.path.exists(video_path):
                    return FileResponse(video_path, media_type="video/webm", filename=f"{uid}.webm")
    
    # Legacy: check root directory for old videos
    legacy_video_path = os.path.join(directory, f"{uid}.webm")
    if os.path.exists(legacy_video_path):
        return FileResponse(legacy_video_path, media_type="video/webm", filename=f"{uid}.webm")
    
    raise HTTPException(status_code=404, detail="Video not found.")

@app.get("/list_videos/{username}")
async def list_videos(username: str, type: str = "face"):
    """
    List all videos for a specific user
    type=face => from face_videos/{username}/
    type=context => from context_videos/{username}/
    """
    if type not in ["face", "context"]:
        raise HTTPException(status_code=400, detail="Invalid type. Must be 'face' or 'context'.")
    
    directory = SAVE_DIR if type == "face" else SAVE_DIR_CONTEXT
    user_dir = os.path.join(directory, username)
    
    if not os.path.exists(user_dir):
        return JSONResponse(content={"username": username, "videos": []}, status_code=200)
    
    videos = []
    try:
        for filename in os.listdir(user_dir):
            if filename.endswith('.webm'):
                uid = filename.replace('.webm', '')
                file_path = os.path.join(user_dir, filename)
                file_stats = os.stat(file_path)
                videos.append({
                    "uid": uid,
                    "filename": filename,
                    "size": file_stats.st_size,
                    "created": file_stats.st_ctime,
                    "modified": file_stats.st_mtime
                })
        
        videos.sort(key=lambda x: x['created'], reverse=True)
        
        return JSONResponse(content={
            "username": username,
            "video_count": len(videos),
            "videos": videos
        }, status_code=200)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing videos: {str(e)}")
