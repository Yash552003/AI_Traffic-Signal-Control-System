"""
YOLOv8 Fine-tuning Script for Traffic Vehicle Detection

This script fine-tunes YOLOv8 on a custom traffic dataset.
It supports multiple model sizes and training configurations.

Usage:
    python train_model.py --model yolov8m --epochs 50 --batch 16 --dataset_path ./traffic_data
"""

import argparse
from pathlib import Path
from ultralytics import YOLO
import yaml


def create_dataset_config(dataset_path, output_path="data.yaml"):
    """
    Creates a dataset configuration file for YOLO training.
    
    Expected directory structure:
    dataset_path/
        images/
            train/
            val/
            test/
        labels/
            train/
            val/
            test/
    
    Args:
        dataset_path: Path to the dataset
        output_path: Path to save the YAML config
    """
    
    dataset_path = Path(dataset_path)
    
    config = {
        'path': str(dataset_path),
        'train': 'images/train',
        'val': 'images/val',
        'test': 'images/test',
        'nc': 4,
        'names': {
            0: 'car',
            1: 'truck',
            2: 'motorcycle',
            3: 'bus'
        }
    }
    
    with open(output_path, 'w') as f:
        yaml.dump(config, f)
    
    print(f"Dataset config saved to {output_path}")
    return output_path


def train_model(model_name="yolov8m", epochs=50, batch_size=16, dataset_config="data.yaml"):
    """
    Fine-tune YOLOv8 model on traffic dataset.
    
    Args:
        model_name: YOLOv8 model size (nano, small, medium, large, xlarge)
                   nano=yolov8n, small=yolov8s, medium=yolov8m, large=yolov8l
        epochs: Number of training epochs
        batch_size: Batch size for training
        dataset_config: Path to YAML dataset configuration
    """
    
    print(f"Loading {model_name} model...")
    model = YOLO(f"{model_name}.pt")
    
    print(f"Starting training with {epochs} epochs and batch size {batch_size}...")
    results = model.train(
        data=dataset_config,
        epochs=epochs,
        imgsz=640,
        batch=batch_size,
        patience=10,
        device=0,
        save=True,
        augment=True,
        mosaic=1.0,
        flipud=0.5,
        fliplr=0.5,
        degrees=15,
        translate=0.2,
        scale=0.5,
        hsv_h=0.015,
        hsv_s=0.7,
        hsv_v=0.4,
        conf=0.5,
        name="traffic_detection"
    )
    
    print("Training completed!")
    print(f"Best model saved to: runs/detect/traffic_detection/weights/best.pt")
    
    return results


def validate_model(model_path, dataset_config="data.yaml"):
    """
    Validate the trained model on test dataset.
    
    Args:
        model_path: Path to the trained model
        dataset_config: Path to YAML dataset configuration
    """
    
    print(f"Loading model from {model_path}...")
    model = YOLO(model_path)
    
    print("Running validation...")
    metrics = model.val(data=dataset_config)
    
    print(f"\nValidation Results:")
    print(f"mAP50: {metrics.box.map50:.4f}")
    print(f"mAP50-95: {metrics.box.map:.4f}")
    
    return metrics


def detect_with_model(model_path, image_path):
    """
    Test the trained model on a single image.
    
    Args:
        model_path: Path to the trained model
        image_path: Path to test image
    """
    
    print(f"Loading model from {model_path}...")
    model = YOLO(model_path)
    
    print(f"Running detection on {image_path}...")
    results = model.predict(image_path, conf=0.5)
    
    print(f"Detection results:")
    for result in results:
        print(f"  Detections: {len(result.boxes)}")
        for box in result.boxes:
            class_name = result.names[int(box.cls[0])]
            confidence = box.conf[0].item()
            print(f"    - {class_name}: {confidence:.2%}")
    
    return results


def main():
    parser = argparse.ArgumentParser(
        description="YOLOv8 Traffic Vehicle Detection Training"
    )
    parser.add_argument(
        "--mode",
        choices=["train", "validate", "detect"],
        default="train",
        help="Mode: train, validate, or detect"
    )
    parser.add_argument(
        "--model",
        choices=["yolov8n", "yolov8s", "yolov8m", "yolov8l", "yolov8x"],
        default="yolov8m",
        help="YOLOv8 model size"
    )
    parser.add_argument(
        "--epochs",
        type=int,
        default=50,
        help="Number of training epochs"
    )
    parser.add_argument(
        "--batch",
        type=int,
        default=16,
        help="Batch size for training"
    )
    parser.add_argument(
        "--dataset_path",
        default="./traffic_data",
        help="Path to dataset directory"
    )
    parser.add_argument(
        "--config",
        default="data.yaml",
        help="Path to dataset YAML config"
    )
    parser.add_argument(
        "--model_path",
        help="Path to trained model (for validate/detect modes)"
    )
    parser.add_argument(
        "--image_path",
        help="Path to image for detection"
    )
    
    args = parser.parse_args()
    
    if args.mode == "train":
        config_path = create_dataset_config(args.dataset_path, args.config)
        train_model(
            model_name=args.model,
            epochs=args.epochs,
            batch_size=args.batch,
            dataset_config=config_path
        )
    
    elif args.mode == "validate":
        if not args.model_path:
            print("Error: --model_path required for validation mode")
            return
        validate_model(args.model_path, args.config)
    
    elif args.mode == "detect":
        if not args.model_path or not args.image_path:
            print("Error: --model_path and --image_path required for detect mode")
            return
        detect_with_model(args.model_path, args.image_path)


if __name__ == "__main__":
    main()
