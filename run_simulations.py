import cv2
import math
import numpy as np
from ultralytics import YOLO
from lstm_model import BehaviorAnalyzer
import os
import glob

# Configuration
MODEL_PATH = "drowning_best.pt" 
CONFIDENCE_THRESHOLD = 0.5 
LSTM_SEQUENCE_LENGTH = 30
OUTPUT_DIR = "simulation-renders"

def preprocess_frame(frame):
    blurred = cv2.GaussianBlur(frame, (5, 5), 0)
    lab = cv2.cvtColor(blurred, cv2.COLOR_BGR2LAB)
    l_channel, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    cl = clahe.apply(l_channel)
    merged = cv2.merge((cl, a, b))
    enhanced = cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)
    return enhanced

def process_video(video_path, behavior_analyzer):
    print(f"Loading YOLOv11 model for {video_path}...")
    model = YOLO(MODEL_PATH)
    
    video_name = os.path.basename(video_path).split('.')[0]
    output_video_path = os.path.join(OUTPUT_DIR, f"{video_name}_render.mp4")
    
    print(f"Processing video: {video_path}")
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print(f"Error: Could not open video {video_path}.")
        return

    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps == 0:
        fps = 30.0 # Default if unknown
    
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_video_path, fourcc, fps, (width, height))
    
    track_histories = {}
    frame_count = 0
    drowning_events = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        frame_count += 1
        processed_frame = preprocess_frame(frame)
        
        # We need results to process
        results = model.track(processed_frame, persist=True, stream=True, verbose=False, tracker="botsort.yaml")
        
        display_frame = frame.copy()
        drowning_detected_in_frame = False
        
        for r in results:
            boxes = r.boxes
            if boxes.id is not None:
                track_ids = boxes.id.int().cpu().tolist()
                
                for box, track_id in zip(boxes, track_ids):
                    conf = math.ceil((box.conf[0] * 100)) / 100
                    
                    if conf > CONFIDENCE_THRESHOLD:
                        cls = int(box.cls[0])
                        class_name = model.names[cls].lower()
                        
                        if class_name not in ['person', 'drowning', 'person out of water', 'swimming']:
                            continue
                            
                        x1, y1, x2, y2 = box.xyxy[0]
                        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                        
                        center_x = (x1 + x2) // 2
                        center_y = (y1 + y2) // 2
                        w = x2 - x1
                        h = y2 - y1

                        if track_id not in track_histories:
                            track_histories[track_id] = []
                        track_histories[track_id].append([center_x, center_y, w, h])
                        
                        if len(track_histories[track_id]) > LSTM_SEQUENCE_LENGTH:
                            track_histories[track_id].pop(0)

                        is_drowning, probability = behavior_analyzer.analyze_sequence(track_histories[track_id])
                        
                        color = (0, 255, 0)
                        label = f"Person {track_id} (Safe)"
                        
                        if is_drowning or class_name == 'drowning':
                            color = (0, 0, 255)
                            label = f"DROWNING! {track_id} ({probability:.2f})"
                            drowning_detected_in_frame = True
                        
                        cv2.rectangle(display_frame, (x1, y1), (x2, y2), color, 2)
                        cv2.putText(display_frame, label, (max(0, x1), max(35, y1 - 10)), 
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        out.write(display_frame)
        
        if drowning_detected_in_frame:
            # Save an image every 30 frames of a drowning event to avoid too many images
            if drowning_events % 30 == 0:
                img_path = os.path.join(OUTPUT_DIR, f"{video_name}_drowning_detect_{frame_count}.jpg")
                cv2.imwrite(img_path, display_frame)
            drowning_events += 1

    cap.release()
    out.release()
    print(f"Finished {video_name}. Output saved to {output_video_path}")

def main():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    print("Loading LSTM Behavior Analyzer...")
    behavior_analyzer = BehaviorAnalyzer(sequence_length=LSTM_SEQUENCE_LENGTH, input_size=4)
    
    video_dir = os.path.join("scratch-repo", "videos")
    video_files = glob.glob(os.path.join(video_dir, "*.mp4")) + glob.glob(os.path.join(video_dir, "*.avi"))
    
    if not video_files:
        print(f"No video files found in {video_dir}")
        return
        
    for video_file in video_files:
        process_video(video_file, behavior_analyzer)
        
    print("All simulations complete.")

if __name__ == "__main__":
    main()
