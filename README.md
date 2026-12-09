<div align="center">
  <img src="assets/logo.png" alt="Neerva Logo" width="200"/>
  <h1>Neerva Vision - Drowning Detection System 🛟</h1>
</div>

<p align="center">
  <img src="assets/Neerva-Cover.jpg" alt="Neerva Cover" width="800"/>
</p>

Neerva Vision is an advanced, real-time edge AI computer vision pipeline designed for autonomous water rescue systems. This system actively monitors live video feeds (from fixed cameras, drone cameras, or Raspberry Pi modules) to identify potential drowning victims and dispatch emergency alerts to a physical rescue buoy and cloud servers.

## 🌟 System Architecture

The pipeline is designed to run efficiently on edge devices (like the Raspberry Pi 5 or NVIDIA Jetson Nano) and follows a multi-stage validation process:

1. **Video Preprocessing:** Uses OpenCV for Gaussian Noise Reduction and CLAHE (Contrast Limited Adaptive Histogram Equalization) normalization to improve visibility in challenging water lighting conditions.
2. **Object Detection & Tracking:** Utilizes a custom fine-tuned **YOLO** model (loaded via `drowning_best.pt`) combined with Ultralytics' native `BoT-SORT` tracking algorithm to classify behavior and maintain consistent identity of victims across frames.
3. **Behavioral Sequence Analysis:** Passes bounding box tracking history through a **PyTorch LSTM (Long Short-Term Memory)** neural network to validate complex physical struggling or submersion behavior over time.
4. **Emergency Telemetry & Alerts:** Upon high-confidence detection, the system simultaneously pushes real-time location data locally (via serial/MQTT to the buoy) and globally (via Firebase Cloud Messaging) to the Lifeguard mobile application, activating LEDs and Sirens.

### System Flows & Architecture Diagrams

<div align="center">
  <img src="assets/mermaid_1.png" alt="Architecture Diagram 1" width="800"/>
  <br/><br/>
  <img src="assets/mermaid_2.png" alt="Architecture Diagram 2" width="800"/>
  <br/><br/>
  <img src="assets/mermaid_3.png" alt="Architecture Diagram 3" width="800"/>
  <br/><br/>
  <img src="assets/mermaid_4.png" alt="Architecture Diagram 4" width="800"/>
</div>

## 🛠️ Hardware Requirements

*   **Compute Unit:** Raspberry Pi 5 / NVIDIA Jetson Nano / Modern PC
*   **Camera:** Raspberry Pi Camera Module V3, USB Webcam, or RTSP Video Stream
*   **Communication Module:** Wi-Fi / 4G LTE Gateway / LoRa Mesh for buoy coordination

### Hardware Prototypes & Simulation Outputs

<div align="center">
  <img src="assets/wa_1.jpeg" alt="Hardware Prototype 1" width="400"/>
  <img src="assets/wa_2.jpeg" alt="Hardware Prototype 2" width="400"/>
  <img src="assets/wa_3.jpeg" alt="Hardware Prototype 3" width="400"/>
</div>

<br/>

<div align="center">
  <img src="simulation-renders/drowning1_drowning_detect_99.jpg" alt="Drowning Detection Frame 99" width="400"/>
  <img src="simulation-renders/drowning1_drowning_detect_1585.jpg" alt="Drowning Detection Frame 1585" width="400"/>
</div>

> **Simulation Videos:** [GitHub Drowning Render (MP4)](simulation-renders/github_drowning_render.mp4) · [Drowning Simulation Render (MP4)](simulation-renders/drowning1_render.mp4)

## 📦 Installation & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/sonu-agi/Neerva-vision.git
cd Neerva-vision
```

### 2. Install Dependencies
Ensure you have Python 3.8+ installed. Install the required libraries using pip:
```bash
pip install -r requirements.txt
```

### 3. Setup Firebase Credentials (For Cloud Alerts)
To enable the system to push notifications to the Lifeguard app and activate remote Sirens/LEDs:
1. Navigate to your Firebase Console -> Project Settings -> Service Accounts.
2. Generate a new private key and download the JSON file.
3. Rename the downloaded file to `firebase-adminsdk.json` and place it in the `neerva-vision` folder.

### 4. Provide Pre-Trained Weights
Ensure the `drowning_best.pt` file (the fine-tuned YOLO model capable of classifying `Drowning`, `Person out of water`, and `Swimming`) is located in the root of this directory. 

## 🚀 Usage

Run the primary vision pipeline:
```bash
python neerva_vision.py
```

### Configuration
You can tweak the internal variables at the top of `neerva_vision.py`:
*   `CAMERA_SOURCE`: Set to `0` for your primary webcam, or insert an RTSP stream URL.
*   `CONFIDENCE_THRESHOLD`: Set between `0.0` and `1.0` (Default: `0.5`). Higher values reduce false positives.
*   `LSTM_SEQUENCE_LENGTH`: Number of frames the behavior analyzer looks back on (Default: `30`).

## 🧠 Components Overview

*   **`neerva_vision.py`**: The main execution loop. Grabs frames, processes them, runs inference, tracks bounding boxes, calls the behavior analyzer, and draws the HUD.
*   **`lstm_model.py`**: Contains the PyTorch neural network architecture for deep sequence analysis. Allows for verifying chaotic struggling movements.
*   **`firebase_alerts.py`**: Handles FCM (Firebase Cloud Messaging) payload construction and dispatching to mobile devices.
*   **`drowning_best.pt`**: Pre-trained model weights specialized in recognizing aquatic distress vs normal swimming.

## 🤝 Contributing
For contributions, please submit a Pull Request to the `main` branch. 
Ensure code adheres to standard PEP-8 style guidelines and test edge cases (low light, reflections) before merging.