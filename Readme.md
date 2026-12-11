# Human Monitoring System (HMS)

An AI-powered video monitoring and computer vision platform built using Python, PyTorch, YOLO11, OpenCV, Flask and ByteTrack.

The system is designed to detect and track people in live video streams, process video using GPU acceleration, and provide a foundation for intelligent surveillance across multiple camera locations.

---

## 1. Project Overview

The Human Monitoring System (HMS) is designed around a distributed architecture consisting of two primary components:

1. **AI Video Engine:** Runs on a central server and performs AI inference, object detection, person tracking and video processing.
2. **Camera Client:** Runs on remote systems, captures video from connected cameras and provides the camera-side video ingestion component.

The initial development environment uses a laptop webcam. The architecture is intended to support future integration with multiple IP cameras.

### Main Objectives

- Real-time human detection.
- Continuous person tracking.
- Live video processing and streaming.
- GPU-accelerated AI inference.
- Centralized camera management.
- Camera health monitoring.
- Foundation for multi-camera surveillance.
- Future suspicious activity and object detection.

---

## 2. Implemented Features

### AI and Computer Vision

- YOLO11n object detection using Ultralytics.
- PyTorch-based deep learning inference.
- NVIDIA CUDA GPU acceleration.
- OpenCV-based video frame capture and processing.
- Real-time person detection.
- ByteTrack-based multi-object tracking.
- Tracking ID assignment and continuity.
- Annotated video frames with detection information.

### Video Processing Engine

- Flask-based video processing service.
- Live camera capture using OpenCV.
- Continuous video frame processing.
- MJPEG video streaming.
- Camera connection monitoring.
- Video engine health endpoint.
- GPU and processing status monitoring.

### Backend and Database Foundation

- PostgreSQL database integration.
- SQLAlchemy ORM.
- Alembic database migrations.
- Camera configuration management.
- API-key-based authentication.
- Camera session registration.

### Camera Client

- Independent camera-side Python application.
- Webcam/video capture on a remote machine.
- Designed to run separately from the central AI server.
- Supports deployment on a separate Windows or Linux machine.

---

## 3. Technology Stack

| Technology  | Purpose                            |
| ----------- | ---------------------------------- |
| Python      | Core programming language          |
| PyTorch     | Deep learning and GPU computation  |
| CUDA        | NVIDIA GPU acceleration            |
| YOLO11n     | Object detection                   |
| Ultralytics | YOLO model interface and inference |
| OpenCV      | Video capture and image processing |
| ByteTrack   | Object tracking                    |
| Flask       | Video engine and HTTP endpoints    |
| PostgreSQL  | Database                           |
| SQLAlchemy  | Database ORM                       |
| Alembic     | Database migrations                |
| NVIDIA L40  | AI inference hardware              |

---

## 4. System Architecture

```text
              REMOTE CAMERA SYSTEM
             (Windows / Linux Client)
                       |
                       |
                camera_stream.py
                       |
                       |
                Network Connection
                       |
                       v
              CENTRAL AI SERVER
                 (RHEL 9.7)
                       |
                       v
               Video Processing
                OpenCV + Flask
                       |
                       v
                 AI Inference
                 PyTorch + CUDA
                       |
                       v
                    YOLO11n
                       |
                       v
                   ByteTrack
                       |
                       v
                Detection Results
                       |
             +---------+---------+
             |                   |
             v                   v
         Video Stream       Backend / DB
                             PostgreSQL
```

**Note:** The diagram represents the intended distributed architecture. The precise camera-to-server transport protocol and its configuration depend on the current `camera_stream.py` implementation.

---

## 5. Hardware Requirements

### AI Server

Recommended development configuration:

| Component  | Configuration                        |
| ---------- | ------------------------------------ |
| OS         | RHEL 9.x / Linux                     |
| GPU        | NVIDIA GPU                           |
| Tested GPU | NVIDIA L40                           |
| CUDA       | 12.8                                 |
| Python     | Python 3.x                           |
| RAM        | Depends on camera count and workload |
| Storage    | SSD recommended                      |

### Remote Camera Client

- Windows or Linux.
- Python 3.x.
- Webcam or compatible video source.
- Network connectivity to the AI server.
- Required Python packages.

The camera client does not need an NVIDIA GPU when it is only responsible for capturing and transmitting video.

---

# 6. Installation and Setup

The system has two independent installation procedures.

- Install the AI Video Engine on the central server.
- Install the Camera Client on each remote camera machine.

## 6.1 Clone the Repository

On the AI server or development machine:

```bash
git clone https://github.com/YOUR_USERNAME/human-monitoring-system.git

cd human-monitoring-system
```

Replace `YOUR_USERNAME` with your GitHub username.

## 6.2 AI Server Installation (Linux / RHEL)

### Step 1: Create a virtual environment

```bash
python3 -m venv .venv

source .venv/bin/activate
```

### Step 2: Upgrade pip

```bash
python -m pip install --upgrade pip
```

### Step 3: Install PyTorch with CUDA support

Install a PyTorch build compatible with your NVIDIA driver and CUDA environment.

For the tested environment:

- NVIDIA Driver: 570.144
- CUDA Runtime: 12.8
- PyTorch: 2.7.1+cu128
- GPU: NVIDIA L40

Refer to the official PyTorch installation selector:

[https://pytorch.org/get-started/locally/](https://pytorch.org/get-started/locally/)

Verify GPU availability:

```bash
python -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'No GPU')"
```

Expected result:

```text
2.7.1+cu128
True
NVIDIA L40
```

### Step 4: Install project dependencies

```bash
pip install ultralytics
pip install flask
pip install opencv-python-headless
pip install sqlalchemy
pip install alembic
pip install psycopg[binary]
pip install python-dotenv
```

Install any additional dependencies listed in the project's server requirements file.

### Step 5: Configure environment variables

Create the server environment file:

```bash
cp .env.example .env
```

Update the database connection, API authentication and other required configuration values.

Protect the environment file:

```bash
chmod 600 .env
```

**Important:** Never commit `.env` to GitHub.

### Step 6: Prepare the AI model

The project uses:

```text
yolo11n.pt
```

If the model is not already available, Ultralytics can download it when loading the model, provided network access is available.

Keep model weights in the configured models directory.

### Step 7: Run database migrations

If database migrations are configured:

```bash
alembic upgrade head
```

Ensure PostgreSQL is running and the configured database already exists.

### Step 8: Start the Video Engine

From the repository root:

```bash
source .venv/bin/activate

python video-engine/main.py
```

The Flask application should start and initialize the configured video-processing pipeline.

---

## 6.3 Remote Camera Client Installation

The Camera Client runs on a separate Windows or Linux machine.

### Step 1: Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/human-monitoring-system.git

cd human-monitoring-system
```

### Step 2: Navigate to the camera client

```bash
cd camera-client
```

### Step 3: Create a virtual environment

**Windows:**

```powershell
python -m venv .venv

.venv\Scripts\activate
```

**Linux:**

```bash
python3 -m venv .venv

source .venv/bin/activate
```

### Step 4: Install dependencies

```bash
pip install flask opencv-python-headless
```

Or, if the client has a requirements file:

```bash
pip install -r requirements.txt
```

If the remote system uses a corporate proxy, configure pip using your authorized proxy settings:

```bash
pip install flask opencv-python-headless --proxy=http://PROXY_HOST:PROXY_PORT
```

Do not put proxy credentials directly in committed scripts or documentation.

### Step 5: Configure the camera client

Configure the required camera source, server address, port and authentication settings in the client configuration.

Ensure that the remote machine can reach the AI server over the required network port.

### Step 6: Start the Camera Client

```bash
python camera_stream.py
```

The camera client should initialize the configured video source and establish communication with the central video engine according to the implemented transport protocol.

---

# 7. API Endpoints

The video engine provides health monitoring and video streaming endpoints.

| Endpoint  | Description                              |
| --------- | ---------------------------------------- |
| `/health` | Reports video engine and camera health   |
| `/video`  | Provides the live annotated video stream |

Example health check:

```bash
curl http://SERVER_IP:PORT/health
```

Example video stream:

```text
http://SERVER_IP:PORT/video
```

Replace `SERVER_IP` and `PORT` with the actual server address and configured Flask port.

---

# 8. Project Testing

The project includes development tests for validating individual components.

Examples:

```bash
python backend/test_gpu.py
```

GPU test verifies:

- PyTorch installation.
- CUDA availability.
- NVIDIA GPU detection.
- GPU matrix computation.

```bash
python backend/test_yolo.py
```

YOLO test verifies model loading and inference initialization.

```bash
python test_live_tracking.py
```

Live tracking test verifies:

- Model initialization.
- GPU availability.
- Webcam connection.
- ByteTrack initialization.
- Person detection and tracking.

Run the tests from the directories containing the respective scripts.

---

# 9. Troubleshooting

### CUDA is not available

Check NVIDIA driver:

```bash
nvidia-smi
```

Check PyTorch:

```bash
python -c "import torch; print(torch.cuda.is_available())"
```

Ensure that the installed PyTorch build supports the available CUDA environment.

### Camera is not connecting

Check:

- Camera is connected and accessible.
- Correct camera source is configured.
- Camera permissions are enabled.
- Remote client can reach the AI server.
- Required firewall ports are open.

### Flask server is not starting

Check:

- Virtual environment is activated.
- Dependencies are installed.
- Environment variables are configured.
- Database connectivity is working.
- Port is not already in use.

### Model loading errors

Check that `ultralytics` is installed and that the YOLO model weights are accessible.

### Missing environment configuration

Ensure `.env` exists and contains all required configuration values.

---

# 10. Development Roadmap

The following are planned enhancements, not currently completed features.

- [ ] Multi-camera IP CCTV integration.
- [ ] Centralized camera management dashboard.
- [ ] Camera-wise live monitoring.
- [ ] Camera disconnection and reconnection management.
- [ ] Restricted-area detection.
- [ ] Loitering detection.
- [ ] Suspicious activity detection.
- [ ] Suspicious object detection.
- [ ] Person re-identification.
- [ ] Cross-camera person search.
- [ ] Automated incident and alert generation.
- [ ] Video evidence storage and retrieval.
- [ ] Integration with Distributed Job Processing System.
- [ ] Monitoring analytics and reporting.

---

## 11. Security Considerations

- Never commit `.env` files.
- Never expose database credentials in source code.
- Use strong API keys.
- Restrict camera access to authorized systems.
- Use secure network communication when deploying outside a trusted network.
- Restrict access to video streams.
- Protect recorded video and monitoring data.
- Keep proxy credentials outside the repository.

---

## 12. Project Status

**Current Development Milestone:** Real-Time Video Processing and Person Tracking.

The initial AI foundation and webcam-based detection and tracking pipeline have been implemented and tested using an NVIDIA L40 GPU.

The project is being developed toward a centralized, multi-camera AI-powered human monitoring platform.

---

## 13. License

Add the appropriate project license before distributing or publishing this repository.
