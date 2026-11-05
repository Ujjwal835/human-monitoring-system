
import os
import time

# Bypass corporate proxy for direct camera communication
for key in [
    "http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY",
    "all_proxy", "ALL_PROXY", "ftp_proxy", "FTP_PROXY"
]:
    os.environ.pop(key, None)

import cv2
from ultralytics import YOLO

CAMERA_URL = "http://10.31.0.141:8081/video"
MODEL_PATH = "models/yolo11n.pt"

CONFIDENCE = 0.35
IMAGE_SIZE = 640
MAX_FRAMES = 150

def main():
    print("[INFO] Loading YOLO model...")
    model = YOLO(MODEL_PATH)

    print("[INFO] GPU:", "NVIDIA L40" if __import__(
        "torch"
    ).cuda.is_available() else "CPU")

    print("[INFO] Connecting to webcam...")
    cap = cv2.VideoCapture(CAMERA_URL, cv2.CAP_FFMPEG)

    if not cap.isOpened():
        print("[ERROR] Could not connect to webcam.")
        return

    print("[SUCCESS] Webcam connected.")
    print("[INFO] Starting ByteTrack person tracking...")

    frame_number = 0

    try:
        while frame_number < MAX_FRAMES:
            success, frame = cap.read()

            if not success:
                print("[WARNING] Could not read frame.")
                time.sleep(0.5)
                continue

            frame_number += 1

            results = model.track(
                source=frame,
                persist=True,
                tracker="bytetrack.yaml",
                classes=[0],       # COCO class 0 = person
                device=0,
                imgsz=IMAGE_SIZE,
                conf=CONFIDENCE,
                verbose=False
            )

            result = results[0]
            track_ids = []

            if result.boxes is not None and result.boxes.id is not None:
                track_ids = (
                    result.boxes.id.int().cpu().tolist()
                )

            print(
                f"[FRAME {frame_number:03d}] "
                f"Active tracked persons: {len(track_ids)} | "
                f"Track IDs: {track_ids}"
            )

        print("[SUCCESS] Tracking test completed.")

    except KeyboardInterrupt:
        print("\n[INFO] Tracking stopped by user.")

    finally:
        cap.release()
        print("[INFO] Camera connection released.")


if __name__ == "__main__":
    main()
