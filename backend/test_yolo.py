import torch
from ultralytics import YOLO

print("Loading YOLO model...")

model = YOLO("yolo11n.pt")

print("Running inference on GPU...")

results = model.predict(
    source="https://ultralytics.com/images/bus.jpg",
    device=0,
    imgsz=640,
    verbose=False
)

for result in results:
    for box in result.boxes:
        class_id = int(box.cls[0])
        confidence = float(box.conf[0])

        print(
            f"Object: {model.names[class_id]}, "
            f"Confidence: {confidence:.2f}"
        )

print("YOLO GPU inference successful!")