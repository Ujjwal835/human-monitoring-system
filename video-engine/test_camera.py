
import cv2
import os

camera_url = "http://10.31.0.141:8081/video"

# Avoid sending this private network request through the corporate proxy.
for key in [
    "http_proxy", "https_proxy",
    "HTTP_PROXY", "HTTPS_PROXY",
    "all_proxy", "ALL_PROXY"
]:
    os.environ.pop(key, None)

print("[TEST] Opening webcam stream...")

cap = cv2.VideoCapture(camera_url, cv2.CAP_FFMPEG)

print("[TEST] Camera opened:", cap.isOpened())

if cap.isOpened():
    for i in range(10):
        success, frame = cap.read()

        if success:
            print(
                f"[SUCCESS] Frame {i + 1}: "
                f"{frame.shape}"
            )
        else:
            print(f"[FAILED] Frame {i + 1}")

cap.release()
