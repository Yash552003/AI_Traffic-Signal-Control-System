# YOLOv8 Traffic Vehicle Detection Training Guide

## Overview
This guide walks you through fine-tuning YOLOv8 for better vehicle detection accuracy in your traffic signal system.

## Prerequisites
```bash
pip install ultralytics opencv-python pyyaml
```

## Step 1: Prepare Your Dataset

### Directory Structure
```
traffic_data/
├── images/
│   ├── train/        (80% of images)
│   ├── val/          (10% of images)
│   └── test/         (10% of images)
└── labels/
    ├── train/        (YOLO format .txt files)
    ├── val/
    └── test/
```

### Creating Training Data
1. **Collect traffic videos/images** from your 4 camera feeds
2. **Extract frames** from videos (recommended: 1 frame every 5 frames)
3. **Annotate images** using tools like:
   - Roboflow (https://roboflow.com)
   - LabelImg (https://github.com/heartexlabs/labelImg)
   - Makesense.ai (https://www.makesense.ai)

### YOLO Label Format
Each .txt file should contain one line per detection:
```
<class_id> <x_center> <y_center> <width> <height>
```

Where coordinates are normalized (0-1).

Example:
```
0 0.5 0.5 0.3 0.4
1 0.7 0.3 0.2 0.3
```

Class IDs:
- 0: car
- 1: truck
- 2: motorcycle
- 3: bus

## Step 2: Train the Model

### Basic Training
```bash
python train_model.py \
    --mode train \
    --model yolov8m \
    --epochs 50 \
    --batch 16 \
    --dataset_path ./traffic_data
```

### Advanced Training Options
```bash
python train_model.py \
    --mode train \
    --model yolov8l \
    --epochs 100 \
    --batch 8 \
    --dataset_path ./traffic_data
```

### Model Size Comparison
- **yolov8n** (nano): Fastest, lower accuracy, good for real-time on CPU
- **yolov8s** (small): Balanced speed/accuracy
- **yolov8m** (medium): Default, good for most cases
- **yolov8l** (large): Higher accuracy, slower
- **yolov8x** (xlarge): Highest accuracy, slowest

**Recommended for traffic:** `yolov8m` or `yolov8l`

## Step 3: Validate the Model

```bash
python train_model.py \
    --mode validate \
    --model_path runs/detect/traffic_detection/weights/best.pt \
    --config data.yaml
```

## Step 4: Test on Single Image

```bash
python train_model.py \
    --mode detect \
    --model_path runs/detect/traffic_detection/weights/best.pt \
    --image_path ./test_image.jpg
```

## Step 5: Integrate Trained Model

Replace the model in `detector.py`:

```python
from ultralytics import YOLO

# Old line
# model = YOLO("yolov8n.pt")

# New line - use your trained model
model = YOLO("runs/detect/traffic_detection/weights/best.pt")
```

## Optimization Tips

### 1. Data Augmentation
The training script includes:
- 50% horizontal flip
- 50% vertical flip
- 15° rotation
- 20% translation
- Mosaic augmentation

### 2. Class Balancing
If one class (e.g., cars) dominates:
- Collect more samples of underrepresented classes
- Use augmentation heavily for minority classes
- Adjust class weights during training

### 3. Resolution
- Current: 640x640 (good balance)
- For more detail: 1024x1024 (slower)
- For speed: 416x416 (less accurate)

### 4. Training Hyperparameters
```python
# In train_model.py, modify the train() call:
results = model.train(
    imgsz=640,          # Input image size
    epochs=50,          # Increase for better accuracy
    batch=16,           # Increase if GPU memory allows
    patience=10,        # Early stopping patience
    lr0=0.01,          # Initial learning rate
    lrf=0.01,          # Final learning rate
    momentum=0.937,     # SGD momentum
    weight_decay=0.0005 # L2 regularization
)
```

## Monitoring Training

Training creates a `runs/detect/traffic_detection/` directory with:
- `weights/best.pt` - Best model checkpoint
- `weights/last.pt` - Last epoch checkpoint
- `results.csv` - Training metrics
- `results.png` - Loss/accuracy graphs

## Common Issues

### Issue: Low Detection Accuracy
**Solutions:**
- Collect more training data (minimum 1000 images)
- Ensure diverse lighting/weather conditions
- Verify label accuracy with visualizations
- Use larger model (yolov8l or yolov8x)
- Increase epochs (100-200)

### Issue: Slow Training
**Solutions:**
- Use smaller model (yolov8n or yolov8s)
- Reduce image size (416x416)
- Use GPU with CUDA support
- Reduce batch size if out of memory

### Issue: Overfitting
**Solutions:**
- Collect more diverse data
- Use data augmentation
- Reduce model complexity
- Lower learning rate
- Increase dropout (patience parameter)

## Performance Metrics

Check `results.csv` for:
- **mAP50**: Precision at IoU=0.5
- **mAP50-95**: Average precision across IoU thresholds
- **Precision**: True positives / (True positives + False positives)
- **Recall**: True positives / (True positives + False negatives)

**Target metrics:**
- mAP50: > 0.85
- mAP50-95: > 0.65
- Precision: > 0.90
- Recall: > 0.85

## Next Steps

1. **Collect 2000-5000 annotated traffic images**
2. **Train for 50-100 epochs with yolov8m**
3. **Validate on test set**
4. **Deploy best.pt in production**
5. **Monitor accuracy in real-world operation**
6. **Collect hard examples and retrain periodically**

## Additional Resources

- YOLO Documentation: https://docs.ultralytics.com
- Roboflow: https://roboflow.com (easy annotation)
- YOLOv8 Custom Training: https://docs.ultralytics.com/modes/train/

## Questions?

For issues or improvements, refer to the YOLOv8 GitHub:
https://github.com/ultralytics/ultralytics
