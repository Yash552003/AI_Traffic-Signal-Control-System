# 🚦 AI Traffic Signal Control System

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![OpenCV](https://img.shields.io/badge/OpenCV-4.5%2B-green)
![YOLO](https://img.shields.io/badge/Model-YOLOv8-yellow)
![License: MIT](https://img.shields.io/badge/License-MIT-darkgreen)

## 📌 Overview
The **AI Traffic Signal Control System** is an intelligent, computer-vision-based solution designed to alleviate urban traffic congestion. Instead of relying on traditional, fixed-timer traffic lights, this system uses AI object detection to analyze real-time traffic density at intersections and dynamically adjust the green and red light durations. 

By prioritizing lanes with higher vehicle counts, the system significantly reduces waiting times, fuel consumption, and greenhouse gas emissions.

## ✨ Key Features
* **Real-Time Vehicle Detection:** Utilizes deep learning (YOLO) to accurately detect and count cars, trucks, buses, and motorcycles from live camera feeds.
* **Dynamic Signal Timing:** Automatically calculates the optimal green light duration based on the number of vehicles waiting in a specific lane.
* **Emergency Vehicle Prioritization:** (Optional/Future) Recognizes ambulances and fire trucks to instantly trigger a green light.
* **Live Dashboard/Visualization:** Features an interactive GUI to monitor traffic density, current light statuses, and timers in real-time.
* **Scalable Architecture:** Easily adaptable to 4-way or 3-way intersections.

## 🛠️ Tech Stack
* **Programming Language:** Python 3.x
* **Computer Vision:** OpenCV (`cv2`)
* **Object Detection Model:** YOLO (Ultralytics)
* **Simulation/GUI:** Pygame / Tkinter (for visualizing the intersection)
* **Data Processing:** NumPy, Pandas

---

## 🚀 Installation & Setup

### 1. Clone the Repository
```bash
git clone [https://github.com/Yash552003/AI_Traffic-Signal-Control-System.git](https://github.com/Yash552003/AI_Traffic-Signal-Control-System.git)
cd AI_Traffic-Signal-Control-System
