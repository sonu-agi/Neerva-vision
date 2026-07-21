import cv2
import math
import numpy as np
from ultralytics import YOLO
from lstm_model import BehaviorAnalyzer
from firebase_alerts import FirebaseAlertSystem

# Configuration
# Path to your YOLOv11 model weights
MODEL_PATH = "drowning_best.pt" 

CONFIDENCE_THRESHOLD = 0.5 
CAMERA_SOURCE = 0 
LSTM_SEQUENCE_LENGTH = 30

def preprocess_frame(frame):
    """
    OpenCV Video Preprocessing: Frame Enhancement, Noise Reduction, Normalization
    """
    # 1. Noise Reduction (Gaussian Blur)
    blurred = cv2.GaussianBlur(frame, (5, 5), 0)
    
    # 2. Frame Enhancement (Contrast Limited Adaptive Histogram Equalization - CLAHE)
    # Convert to LAB color space to apply CLAHE to the lightness channel
    lab = cv2.cvtColor(blurred, cv2.COLOR_BGR2LAB)
    l_channel, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    cl = clahe.apply(l_channel)
    merged = cv2.merge((cl, a, b))
    enhanced = cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)
    
    # 3. Normalization is typically handled internally by YOLO, but we could scale if needed.
    return enhanced

def send_buoy_coordinates(x, y):
    """
    Placeholder function to send coordinates to the NEERVA buoy via local serial/MQTT.
    """
    print(f"[LOCAL ALERT] Sending coordinates to Buoy: X={x}, Y={y}")

def main():
    print("Initializing Systems...")
    
    # 1. Initialize YOLOv11
    print("Loading YOLOv11 model...")
    model = YOLO(MODEL_PATH)
    
    # 2. Initialize LSTM Behavior Analyzer
    print("Loading LSTM Behavior Analyzer...")
    behavior_analyzer = BehaviorAnalyzer(sequence_length=LSTM_SEQUENCE_LENGTH, input_size=4)
    
    # 3. Initialize Firebase Alerts
    print("Connecting to Firebase Cloud Server...")
    firebase_alerts = FirebaseAlertSystem()

    # Track histories: dictionary mapping track_id to list of [center_x, center_y, w, h]
    track_histories = {}

    print(f"Starting video stream from source: {CAMERA_SOURCE}")
    cap = cv2.VideoCapture(CAMERA_SOURCE)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not cap.isOpened():
        print("Error: Could not open video stream.")
        return

    print("System is online and monitoring...")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame.")
            break

        # A. Video Preprocessing
        processed_frame = preprocess_frame(frame)

        # B. Human Detection & Tracking (YOLOv11 + ByteTrack/BoT-SORT)
        # using model.track instead of model.predict to get tracking IDs
        results = model.track(processed_frame, persist=True, stream=True, verbose=False, tracker="botsort.yaml")

        for r in results:
            boxes = r.boxes
            
            # Draw on original frame for display
            display_frame = frame.copy()
            
            if boxes.id is not None:
                track_ids = boxes.id.int().cpu().tolist()
                
                for box, track_id in zip(boxes, track_ids):
                    conf = math.ceil((box.conf[0] * 100)) / 100
                    
                    if conf > CONFIDENCE_THRESHOLD:
                        cls = int(box.cls[0])
                        class_name = model.names[cls].lower()
                        
                        # Assuming we are primarily looking for 'person' or related states
                        if class_name not in ['person', 'drowning', 'person out of water', 'swimming']:
                            continue
                            
                        x1, y1, x2, y2 = box.xyxy[0]
                        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                        
                        center_x = (x1 + x2) // 2
                        center_y = (y1 + y2) // 2
                        w = x2 - x1
                        h = y2 - y1

                        # Update track history
                        if track_id not in track_histories:
                            track_histories[track_id] = []
                        track_histories[track_id].append([center_x, center_y, w, h])
                        
                        # Keep only recent history
                        if len(track_histories[track_id]) > LSTM_SEQUENCE_LENGTH:
                            track_histories[track_id].pop(0)

                        # C. Drowning Behaviour Analysis (LSTM)
                        is_drowning, probability = behavior_analyzer.analyze_sequence(track_histories[track_id])
                        
                        color = (0, 255, 0) # Green for normal tracking
                        label = f"Person {track_id} (Safe)"
                        
                        if is_drowning or class_name == 'drowning':
                            color = (0, 0, 255) # Red for danger
                            label = f"DROWNING! {track_id} ({probability:.2f})"
                            
                            # D. Emergency Alert Module
                            send_buoy_coordinates(center_x, center_y)
                            firebase_alerts.send_drowning_alert(center_x, center_y, probability)
                            firebase_alerts.trigger_buzzer_led()

                        # Draw bounding box and label
                        cv2.rectangle(display_frame, (x1, y1), (x2, y2), color, 2)
                        cv2.putText(display_frame, label, (max(0, x1), max(35, y1 - 10)), 
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            # Display the frame
            cv2.imshow("NEERVA Vision - Drowning Detection", display_frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("System offline.")

if __name__ == "__main__":
    main()
