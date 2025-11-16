import cv2
import requests
import os
from datetime import timedelta, datetime
import time

def upload_video(video_path, upload_url, username):

    with open(video_path, "rb") as file:
        files = {"file": (os.path.basename(video_path), file, "video/mp4")}
        data = {"username": username}
        response = requests.post(upload_url, files=files, data=data)

        if response.status_code == 200:
            uid = response.json().get("uid")
            print(f"[INFO] Video uploaded successfully. UID: {uid}")
            return uid
        else:
            print(f"[ERROR] Failed to upload video: {response.text}")
            return None

def main():
    time.sleep(20)
    print("[INFO] Starting client...")

    video_path = os.getenv("VIDEO_PATH", "example.mp4")
    video_upload_url = os.getenv("VIDEO_UPLOAD_URL", "http://video-storage:8002/upload_video/")
    frame_upload_url = os.getenv("GATEWAY_URL", "http://0.0.0.0:8001/upload_image/")
    username = os.getenv("USERNAME", "user1")
    delta_seconds = int(os.getenv("TIMEDELTA", "1"))

    if not os.path.exists(video_path):
        print(f"[ERROR] Video file {video_path} not found.")
        return

    # Upload video first
    uid = upload_video(video_path, video_upload_url, username)
    if not uid:
        return

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print("[ERROR] Could not open video.")
        return

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    video_duration = total_frames / fps
    computer_time = datetime.now()

    try:
        current_time = 0
        while current_time < video_duration:
            frame_index = int(current_time * fps)
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)

            ret, frame = cap.read()
            if not ret:
                print("[INFO] End of video reached.")
                break

            temp_filename = "frame.jpg"
            cv2.imwrite(temp_filename, frame)

            timestamp = timedelta(seconds=current_time) + computer_time
            with open(temp_filename, "rb") as file:
                files = {"file": (temp_filename, file, "image/jpeg")}
                data = {"username": username, "timestamp": str(timestamp), "uid": uid}

                response = requests.post(frame_upload_url, files=files, data=data)

                if response.status_code == 200:
                    print(f"[INFO] Frame sent successfully. Timestamp: {timestamp}")
                else:
                    print(f"[ERROR] Failed to send frame: {response.text}")

            current_time += delta_seconds
            time.sleep(delta_seconds)

    except KeyboardInterrupt:
        print("[INFO] Stopped by user.")
    finally:
        cap.release()
        print("[INFO] Video closed.")

main()
