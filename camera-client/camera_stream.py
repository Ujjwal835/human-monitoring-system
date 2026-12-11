
import cv2
import time
from flask import Flask, Response, jsonify

app = Flask(__name__)

CAMERA_INDEX = 0
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
FPS = 15
JPEG_QUALITY = 80

camera = None


def get_camera():
    global camera

    if camera is None or not camera.isOpened():
        camera = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_V4L2)

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
        camera.set(cv2.CAP_PROP_FPS, FPS)

        if not camera.isOpened():
            raise RuntimeError("Unable to open webcam")

    return camera


def generate_frames():
    cam = get_camera()
    frame_interval = 1.0 / FPS

    while True:
        started = time.time()

        success, frame = cam.read()

        if not success:
            time.sleep(0.1)
            continue

        _, buffer = cv2.imencode(
            ".jpg",
            frame,
            [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY]
        )

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + buffer.tobytes()
            + b"\r\n"
        )

        elapsed = time.time() - started
        time.sleep(max(0, frame_interval - elapsed))


@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "camera": "connected",
        "resolution": f"{FRAME_WIDTH}x{FRAME_HEIGHT}",
        "fps_target": FPS
    })


@app.route("/video")
def video():
    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=8081,
        threaded=True,
        debug=False
    )
