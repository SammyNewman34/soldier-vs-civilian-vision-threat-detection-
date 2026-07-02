test_cam_multiobjects.py  
# Description:
#   This script performs **real-time multi-object detection** using a
#   trained YOLOv8 model on a connected webcam or video input.
#   It displays:
#     - All detected objects in each frame (not just the top one)
#     - A live count of "soldier" and "civilian" detections
#     - FPS (frames per second) and per-frame latency in milliseconds
# Controls:
#   [q] = quit
# Requirements:
#   pip install ultralytics opencv-python

import cv2
import time
from ultralytics import YOLO  # YOLOv8 object detection library

# ===================== User Settings =====================
# Path to your trained YOLOv8 model (.pt file)
MODEL_PATH = r"C:\Users\s34ne\Downloads\wetransfer_roboflow_2025-10-15_2022\train_v14\weights\best.pt"

# Camera or video source
# 0 = default laptop webcam, 1 or 2 = external USB camera
# You can also replace with a video file path, e.g., "test_video.mp4"
CAM_INDEX  = 0

# Desired frame size for capture (camera may adjust to nearest supported)
FRAME_W, FRAME_H = 1280, 720

# Minimum confidence for drawing bounding boxes
# Lower this to see more detections (but increases false positives)
CONF_DRAW = 0.60

# Window title shown by OpenCV
WINDOW_NAME = "Soldier vs Civilian (YOLO)   Multi-object Mode"
# ---------- Helper Functions ----------

def color_for_label(label: str):
    """
    Return a BGR color tuple based on the detected class label.
    - Green for 'soldier'
    - Red for 'civilian'
    - White for unknown classes
    """
    l = (label or "").lower()
    if "soldier" in l:
        return (0, 255, 0)   # Green
    if "civilian" in l:
        return (0, 0, 255)   # Red
    return (255, 255, 255)   # White default

def overlay_lines(img, lines, origin=(10, 26), line_h=22):
    """
    Draw multiple lines of text on the frame to display information (HUD).
    Parameters:
        img     – image/frame to draw text on
        lines   – list of strings to display
        origin  – starting (x, y) coordinates
        line_h  – line spacing in pixels
    """
    x, y = origin
    for line in lines:
        cv2.putText(
            img, line, (x, y),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6,
            (255,255,255), 2, cv2.LINE_AA
        )
        y += line_h


# ---------- Load the YOLO model ----------
print(f"Loading model from: {MODEL_PATH}")
model = YOLO(MODEL_PATH)
# Get class names from model metadata (e.g., {0: 'civilian', 1: 'soldier'})
names = model.names if hasattr(model, "names") else {}
print("Detected class names:", names)

# ---------- Initialize camera/video stream ----------
cap = cv2.VideoCapture(CAM_INDEX)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_W)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_H)

if not cap.isOpened():
    raise SystemExit("❌ Could not open camera. Try another index or a file path.")

# ---------- Initialize performance variables ----------
# Exponential Moving Average (EMA) for smoother FPS display
ema_fps = None
fps_alpha = 0.15   # weighting factor (0 = smooth, 1 = raw)

# Counters for average FPS across all frames
sum_fps_all = 0.0; count_all = 0
sum_fps_det = 0.0; count_det  = 0
sum_fps_nodet = 0.0; count_nodet = 0

print("▶ Press [q] to quit the detection loop")

# =========================================================
# Main Processing Loop
# =========================================================
try:
    while True:
        # 1️⃣ Capture frame from camera
        grabbed, frame = cap.read()
        if not grabbed:
            print("⚠️ Empty frame (end of stream or webcam issue).")
            break

        # 2️⃣ Run YOLOv8 inference (object detection)
        #    - Predict objects in the frame
        #    - Ultralytics automatically performs NMS (non-maximum suppression)
        t0 = time.perf_counter()
        r = model.predict(source=frame, verbose=False)[0]
        t1 = time.perf_counter()

        # 3️⃣ Initialize counters for each class per frame
        soldier_count = 0
        civilian_count = 0

        # 4️⃣ Loop through ALL detections above threshold
        if hasattr(r.boxes, "xyxy") and len(r.boxes) > 0:
            for box, conf, cls in zip(r.boxes.xyxy, r.boxes.conf, r.boxes.cls):
                conf = float(conf)
                if conf < CONF_DRAW:
                    continue  # skip low-confidence boxes

                cls = int(cls)
                label = names.get(cls, str(cls)) if names else str(cls)

                # Increment count for each detected class
                ll = label.lower()
                if "soldier" in ll:
                    soldier_count += 1
                elif "civilian" in ll:
                    civilian_count += 1

                # Convert bounding box coordinates to integers
                if hasattr(box, "cpu"):
                    x1, y1, x2, y2 = map(int, box.cpu().numpy())
                else:
                    x1, y1, x2, y2 = map(int, box)

                # Draw rectangle and label on frame
                color = color_for_label(label)
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

                # Create label tag: "soldier 0.87"
                tag = f"{label} {conf:.2f}"
                (tw, th), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)
                cv2.rectangle(frame, (x1, max(0, y1 - th - 6)),
                              (x1 + tw + 6, y1), color, -1)
                cv2.putText(frame, tag, (x1 + 3, y1 - 5),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,0,0), 1, cv2.LINE_AA)

        # 5️⃣ Measure performance metrics
        latency_ms = (t1 - t0) * 1000.0
        inst_fps   = 1.0 / (t1 - t0) if (t1 - t0) > 0 else 0.0

        # Smooth FPS using EMA
        ema_fps = inst_fps if ema_fps is None else (
            (1 - fps_alpha) * ema_fps + fps_alpha * inst_fps
        )

        # Store FPS for averages
        sum_fps_all += inst_fps; count_all += 1
        if (soldier_count + civilian_count) > 0:
            sum_fps_det += inst_fps; count_det += 1
        else:
            sum_fps_nodet += inst_fps; count_nodet += 1

        # 6️⃣ Build and draw the on-screen HUD
        hud_lines = [
            f"FPS: {ema_fps:5.1f}   Latency: {latency_ms:6.1f} ms",
            f"Detections → Soldier: {soldier_count}   Civilian: {civilian_count}",
        ]
        overlay_lines(frame, hud_lines)

        # 7️⃣ Display the frame in a resizable window
        cv2.imshow(WINDOW_NAME, frame)

        # 8️⃣ Handle key inputs
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            # Exit cleanly when the user presses 'q'
            break

# =========================================================
# Cleanup and Final Summary
# =========================================================
finally:
    # Release camera and close OpenCV window
    cap.release()
    cv2.destroyAllWindows()

    print("\n==== Session Summary ====")
    if count_all > 0:
        print("\n---- Performance Averages ----")
        print(f"Avg FPS (overall):          {sum_fps_all / count_all:.2f}")
        if count_det > 0:
            print(f"Avg FPS (with detection):   {sum_fps_det / count_det:.2f}  (frames: {count_det})")
        else:
            print("Avg FPS (with detection):   n/a (no detected frames)")
        if count_nodet > 0:
            print(f"Avg FPS (no detection):     {sum_fps_nodet / count_nodet:.2f}  (frames: {count_nodet})")
        else:
            print("Avg FPS (no detection):     n/a (no no-detection frames)")
    else:
        print("\nNo frames processed   cannot compute performance averages.")

    print("\n✅ Detection session ended successfully.")
