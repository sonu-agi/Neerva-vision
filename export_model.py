from ultralytics import YOLO

def export_model():
    print("Loading YOLOv8n model...")
    # Load the YOLOv8 nano model (the smallest and fastest for Raspberry Pi)
    model = YOLO('yolov8n.pt')

    print("Exporting model to TFLite format...")
    # Export the model to TFLite format. 
    # This format runs much faster on ARM CPUs like the Raspberry Pi.
    # int8 quantization can be added for even more speed: optimize=True, int8=True
    model.export(format='tflite', optimize=True)

    print("Export complete!")
    print("Update the MODEL_PATH in neerva_vision.py to the new .tflite file.")

if __name__ == "__main__":
    export_model()
