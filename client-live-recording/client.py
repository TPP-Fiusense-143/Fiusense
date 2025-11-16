import cv2
import requests
import base64
import json
from datetime import datetime
from time import sleep

def main():
    print("[INFO] Starting client...")
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("[ERROR] Could not open webcam.")
        return

    gateway_url = "http://localhost:8001/upload_image"
    username = "usertest1"

    print("[INFO] Sending frames to gateway. Press Ctrl+C to stop.")
    try:
        while True:
            sleep(5)
            ret, frame = cap.read()
            if not ret:
                print("[ERROR] Failed to read frame.")
                break

            # Save frame to a temporary file
            temp_filename = "frame.jpg"
            cv2.imwrite(temp_filename, frame)

            with open(temp_filename, "rb") as file:
                files = {"file": (temp_filename, file, "image/jpeg")}
                data = {"username": username, "timestamp": datetime.now().isoformat(), "uid": "AAAAAAAAAAAAAAAAA" }

                response = requests.post(gateway_url, files=files, data=data)
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")

                if response.status_code == 200:
                    print(f"[INFO] Frame sent successfully. Timestamp: {now}")
                else:
                    print(f"[ERROR] Failed to send frame: {response.text}")

    except KeyboardInterrupt:
        print("[INFO] Stopped by user.")
    finally:
        cap.release()
        print("[INFO] Webcam closed.")

main()
