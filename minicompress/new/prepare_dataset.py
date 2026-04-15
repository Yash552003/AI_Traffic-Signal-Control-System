"""
Dataset Preparation Utilities for YOLOv8 Training

This script helps prepare traffic video data for model training:
- Extract frames from videos
- Split into train/val/test
- Visualize annotations

Usage:
    python prepare_dataset.py --video traffic_cam.mp4 --output ./traffic_data --sample_rate 5
"""

import argparse
import cv2
import os
from pathlib import Path
import random
import shutil


def extract_frames_from_video(video_path, output_dir, sample_rate=5):
    """
    Extract frames from video.
    
    Args:
        video_path: Path to input video
        output_dir: Directory to save extracted frames
        sample_rate: Extract every nth frame (e.g., 5 = every 5th frame)
    """
    
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    cap = cv2.VideoCapture(video_path)
    frame_count = 0
    saved_count = 0
    
    print(f"Extracting frames from {video_path}...")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        if frame_count % sample_rate == 0:
            output_path = output_dir / f"frame_{saved_count:05d}.jpg"
            cv2.imwrite(str(output_path), frame)
            saved_count += 1
            
            if saved_count % 100 == 0:
                print(f"  Saved {saved_count} frames...")
        
        frame_count += 1
    
    cap.release()
    print(f"Done! Extracted {saved_count} frames from {frame_count} total frames.")
    return saved_count


def split_dataset(images_dir, labels_dir, output_dir, train_ratio=0.8, val_ratio=0.1):
    """
    Split dataset into train/val/test directories.
    
    Args:
        images_dir: Directory containing all images
        labels_dir: Directory containing all labels
        output_dir: Output directory for split data
        train_ratio: Proportion for training (default 0.8)
        val_ratio: Proportion for validation (default 0.1)
    """
    
    images_dir = Path(images_dir)
    labels_dir = Path(labels_dir)
    output_dir = Path(output_dir)
    
    test_ratio = 1 - train_ratio - val_ratio
    
    # Create directory structure
    for subset in ["train", "val", "test"]:
        (output_dir / "images" / subset).mkdir(parents=True, exist_ok=True)
        (output_dir / "labels" / subset).mkdir(parents=True, exist_ok=True)
    
    # Get all image files
    image_files = sorted([f for f in images_dir.glob("*") 
                         if f.suffix.lower() in [".jpg", ".jpeg", ".png"]])
    
    # Shuffle
    random.shuffle(image_files)
    
    # Calculate split sizes
    train_size = int(len(image_files) * train_ratio)
    val_size = int(len(image_files) * val_ratio)
    
    splits = {
        "train": image_files[:train_size],
        "val": image_files[train_size:train_size + val_size],
        "test": image_files[train_size + val_size:]
    }
    
    print(f"Splitting {len(image_files)} images...")
    print(f"  Train: {len(splits['train'])}")
    print(f"  Val: {len(splits['val'])}")
    print(f"  Test: {len(splits['test'])}")
    
    for subset, files in splits.items():
        for img_file in files:
            # Copy image
            dst_img = output_dir / "images" / subset / img_file.name
            shutil.copy2(img_file, dst_img)
            
            # Copy corresponding label
            label_file = labels_dir / f"{img_file.stem}.txt"
            if label_file.exists():
                dst_label = output_dir / "labels" / subset / label_file.name
                shutil.copy2(label_file, dst_label)
    
    print("Dataset split complete!")


def visualize_annotations(images_dir, labels_dir, output_dir=None, max_images=10):
    """
    Visualize bounding boxes on images.
    
    Args:
        images_dir: Directory containing images
        labels_dir: Directory containing YOLO format labels
        output_dir: Optional directory to save visualized images
        max_images: Maximum number of images to visualize
    """
    
    images_dir = Path(images_dir)
    labels_dir = Path(labels_dir)
    
    class_names = {0: "car", 1: "truck", 2: "motorcycle", 3: "bus"}
    
    image_files = sorted([f for f in images_dir.glob("*") 
                         if f.suffix.lower() in [".jpg", ".jpeg", ".png"]])[:max_images]
    
    print(f"Visualizing annotations for {len(image_files)} images...")
    
    for img_file in image_files:
        img = cv2.imread(str(img_file))
        if img is None:
            continue
        
        height, width = img.shape[:2]
        label_file = labels_dir / f"{img_file.stem}.txt"
        
        if label_file.exists():
            with open(label_file, 'r') as f:
                for line in f:
                    parts = line.strip().split()
                    if len(parts) < 5:
                        continue
                    
                    class_id = int(parts[0])
                    x_center = float(parts[1]) * width
                    y_center = float(parts[2]) * height
                    box_width = float(parts[3]) * width
                    box_height = float(parts[4]) * height
                    
                    x1 = int(x_center - box_width / 2)
                    y1 = int(y_center - box_height / 2)
                    x2 = int(x_center + box_width / 2)
                    y2 = int(y_center + box_height / 2)
                    
                    color = (0, 255, 0)
                    cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
                    
                    label = class_names.get(class_id, f"Class {class_id}")
                    cv2.putText(img, label, (x1, y1 - 5), 
                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        if output_dir:
            output_dir = Path(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / f"annotated_{img_file.name}"
            cv2.imwrite(str(output_path), img)
            print(f"  Saved annotated image to {output_path}")
        else:
            cv2.imshow(f"{img_file.name}", img)
            cv2.waitKey(2000)
            cv2.destroyAllWindows()
    
    print("Visualization complete!")


def create_sample_annotations(images_dir, output_dir):
    """
    Create sample YOLO format annotations for verification.
    
    Args:
        images_dir: Directory containing images
        output_dir: Directory to save sample label files
    """
    
    images_dir = Path(images_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    image_files = list(images_dir.glob("*"))[:5]
    
    print(f"Creating sample annotations for {len(image_files)} images...")
    
    for img_file in image_files:
        label_file = output_dir / f"{img_file.stem}.txt"
        
        # Create dummy annotations (center car)
        with open(label_file, 'w') as f:
            f.write("0 0.5 0.5 0.3 0.4\n")  # Car in center
            f.write("1 0.3 0.6 0.2 0.3\n")  # Truck on left
        
        print(f"  Created {label_file}")
    
    print("Sample annotations created! Please replace with actual annotations.")


def main():
    parser = argparse.ArgumentParser(
        description="Traffic Dataset Preparation Utilities"
    )
    parser.add_argument(
        "--mode",
        choices=["extract", "split", "visualize", "sample"],
        default="extract",
        help="Mode: extract frames, split dataset, visualize, or create samples"
    )
    parser.add_argument(
        "--video",
        help="Path to input video file"
    )
    parser.add_argument(
        "--sample_rate",
        type=int,
        default=5,
        help="Extract every nth frame"
    )
    parser.add_argument(
        "--images_dir",
        help="Directory containing images"
    )
    parser.add_argument(
        "--labels_dir",
        help="Directory containing YOLO format labels"
    )
    parser.add_argument(
        "--output",
        default="./traffic_data",
        help="Output directory"
    )
    parser.add_argument(
        "--train_ratio",
        type=float,
        default=0.8,
        help="Training data ratio"
    )
    parser.add_argument(
        "--val_ratio",
        type=float,
        default=0.1,
        help="Validation data ratio"
    )
    parser.add_argument(
        "--max_images",
        type=int,
        default=10,
        help="Maximum images to visualize"
    )
    
    args = parser.parse_args()
    
    if args.mode == "extract":
        if not args.video:
            print("Error: --video required for extract mode")
            return
        extract_frames_from_video(args.video, args.output, args.sample_rate)
    
    elif args.mode == "split":
        if not args.images_dir or not args.labels_dir:
            print("Error: --images_dir and --labels_dir required for split mode")
            return
        split_dataset(args.images_dir, args.labels_dir, args.output,
                     args.train_ratio, args.val_ratio)
    
    elif args.mode == "visualize":
        if not args.images_dir or not args.labels_dir:
            print("Error: --images_dir and --labels_dir required for visualize mode")
            return
        visualize_annotations(args.images_dir, args.labels_dir, args.output,
                            args.max_images)
    
    elif args.mode == "sample":
        if not args.images_dir:
            print("Error: --images_dir required for sample mode")
            return
        create_sample_annotations(args.images_dir, args.output)


if __name__ == "__main__":
    main()
