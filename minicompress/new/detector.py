from ultralytics import YOLO
import cv2

model = YOLO("yolov8n.pt")
VEHICLES = [2, 3, 5, 7]


def get_counts(frame):

    if frame is None:
        return {"N":0,"S":0,"E":0,"W":0}, frame

    results = model(frame, imgsz=640, conf=0.5, verbose=False)

    h, w = frame.shape[:2]

    counts = {"N":0,"S":0,"E":0,"W":0}

    for r in results:

        if r.boxes is None:
            continue

        for box in r.boxes:

            cls = int(box.cls[0])
            if cls not in VEHICLES:
                continue

            x1,y1,x2,y2 = map(int, box.xyxy[0])

            cx = (x1+x2)//2
            cy = (y1+y2)//2

            if cy < h//2:
                counts["N"] += 1
            else:
                counts["S"] += 1

            if cx < w//2:
                counts["W"] += 1
            else:
                counts["E"] += 1

            cv2.rectangle(frame,(x1,y1),(x2,y2),(0,255,0),2)

    return counts, frame