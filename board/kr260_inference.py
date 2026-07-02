# --- YOLO-on-KR260 GPIO Control Script (Simplified & Commented) ---
# This script runs a YOLOv8 model on the Kria KR260 board.
# It detects "soldier" and "civilian" objects in live video
# and toggles LEDs via GPIO accordingly:
#   - Green LED for "soldier"
#   - Red LED for "civilian"
# The script runs efficiently inside Jupyter Notebook.

# ================================
# === Imports and Setup ========
# ================================

import os
# Limit threading from backend libraries for stable performance on embedded devices
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

import time, json, cv2, numpy as np
from collections import deque, defaultdict
from datetime import datetime
from ultralytics import YOLO
from pynq import Overlay
from pynq.lib import AxiGPIO
from IPython.display import display, clear_output, Image as IPyImage

# ================================
# === File Paths ================
# ================================

# Path to FPGA overlay bitstream and YOLO model
BIT_PATH  = "kr260_gpio_2_wrapper.bit"
ONNX_PATH = "best.onnx"

# ================================
# === Detection / Display Config =
# ================================

CONF_THRES     = 0.6      # Confidence threshold for detections
LED_HOLD_SEC   = 0.30     # How long to keep LED on after last detection
IMG_SIZE       = 320      # Model input size (should match training)
PROCESS_EVERY  = 3        # Process every Nth frame to save CPU
DISPLAY_EVERY  = 4        # Display every Nth frame (for speed)
JPG_QUALITY    = 55       # Notebook preview quality (lower = faster)
LIVE_PRINT_SECS= 2.0      # Print status every N seconds
FPS_WINDOW     = 60       # Smoothing window for FPS calculation

# Colors (OpenCV uses BGR)
COLOR_SOLDIER  = (0, 255, 0)
COLOR_CIVILIAN = (255, 0, 0)
COLOR_OTHER    = (255, 255, 255)
FONT, TXT_SCALE, TXT_THICK = cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2

# ================================
# === GPIO Setup ================
# ================================

MASK, GREEN_BIT, RED_BIT = 0xFFFFFFFF, 0, 1  # LED pin mapping

def bit_on(value, bit, on=True):
    """Turn a single GPIO bit on/off while leaving others unchanged."""
    return (value | (1 << bit)) if on else (value & ~(1 << bit))

# Load overlay and access GPIO interface
ol = Overlay(BIT_PATH)
gpio_out = AxiGPIO(ol.ip_dict['axi_gpio_0']).channel1

# Configure GPIO as output and start with LEDs off
try:
    gpio_out.setdirection(0)
except:
    pass
led_val = 0
gpio_out.write(0, MASK)

# ================================
# === YOLO Model and Camera ======
# ================================

# Load the YOLO model from ONNX
model = YOLO(ONNX_PATH)

# Initialize the camera (using MJPG for better speed)
cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
if not cap.isOpened():
    raise RuntimeError("Camera failed to open")

cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
cap.set(cv2.CAP_PROP_FRAME_WIDTH,  320)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
cap.set(cv2.CAP_PROP_FPS,          15)

# ================================
# === Metric Tracking ============
# ================================

frame_idx = 0
last_boxes = []                     # Most recent detections
ts_window = deque(maxlen=FPS_WINDOW)  # For FPS smoothing
infer_lat_ms = []                   # Inference latency (ms)

# Detection statistics
total_frames = frames_with_any_det = 0
detected_frames = not_detected_frames = 0
detected_time_acc = not_detected_time_acc = 0.0

# Per-class accuracy-like statistics
class_counts = defaultdict(int)
class_conf_sum = defaultdict(float)

# LED timing (when last detections occurred)
last_green_on = last_red_on = 0.0
last_print = time.time()

print("🎥 Starting YOLO detection... Press stop or Ctrl+C to end.\n")

# ================================
# === Main Loop =================
# ================================

t0 = time.time()

try:
    while True:
        loop_start = time.time()
        ok, frame = cap.read()
        if not ok:
            time.sleep(0.005)
            continue

        h, w = frame.shape[:2]
        small = cv2.resize(frame, (IMG_SIZE, IMG_SIZE), interpolation=cv2.INTER_AREA)

        # --- Run inference every few frames ---
        infer_ms = None
        if frame_idx % PROCESS_EVERY == 0:
            t_inf0 = time.time()
            res = model(small, imgsz=IMG_SIZE, conf=CONF_THRES, verbose=False)[0]
            t_inf1 = time.time()
            infer_ms = (t_inf1 - t_inf0) * 1000.0
            infer_lat_ms.append(infer_ms)

            # Scale detections back to original image size
            boxes_now = []
            sx, sy = w / IMG_SIZE, h / IMG_SIZE
            for b in res.boxes:
                conf = float(b.conf.item())
                if conf < CONF_THRES: continue
                cls = int(b.cls.item())
                label = model.names.get(cls, f"class_{cls}").lower()
                x1s, y1s, x2s, y2s = map(int, b.xyxy[0])
                boxes_now.append((int(x1s*sx), int(y1s*sy), int(x2s*sx), int(y2s*sy), label, conf))
            last_boxes = boxes_now

            # Update per-class stats
            for *_, label, conf in last_boxes:
                class_counts[label] += 1
                class_conf_sum[label] += conf

        # --- LED control logic ---
        soldier  = any("soldier" in lb for *_, lb, _ in last_boxes)
        civilian = any("civilian" in lb for *_, lb, _ in last_boxes)

        now = time.time()
        if soldier:  last_green_on = now
        if civilian: last_red_on   = now

        green_on = (now - last_green_on) < LED_HOLD_SEC
        red_on   = (now - last_red_on)   < LED_HOLD_SEC

        # Write GPIO bits only when state changes
        new_val = 0
        if green_on: new_val = bit_on(new_val, GREEN_BIT)
        if red_on:   new_val = bit_on(new_val, RED_BIT)
        if new_val != led_val:
            led_val = new_val
            gpio_out.write(led_val, MASK)

        # --- Draw detections on frame ---
        for x1, y1, x2, y2, label, conf in last_boxes:
            color = COLOR_OTHER
            if "soldier" in label:  color = COLOR_SOLDIER
            elif "civilian" in label: color = COLOR_CIVILIAN
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        any_det = len(last_boxes) > 0
        if any_det: frames_with_any_det += 1

        # --- Display throttled preview in Jupyter ---
        if frame_idx % DISPLAY_EVERY == 0:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            ok2, buf = cv2.imencode(".jpg", rgb, [int(cv2.IMWRITE_JPEG_QUALITY), JPG_QUALITY])
            if ok2:
                clear_output(wait=True)
                display(IPyImage(data=buf.tobytes()))

        # --- FPS and status display ---
        total_frames += 1
        loop_end = time.time()
        ts_window.append(loop_end)
        moving_fps = (len(ts_window)-1)/(ts_window[-1]-ts_window[0]+1e-9) if len(ts_window)>=2 else 0.0

        loop_dt = loop_end - loop_start
        if any_det:
            detected_frames += 1
            detected_time_acc += loop_dt
        else:
            not_detected_frames += 1
            not_detected_time_acc += loop_dt

        # Print lightweight runtime info periodically
        if (loop_end - last_print) >= LIVE_PRINT_SECS:
            elapsed = loop_end - t0
            overall_fps = total_frames / (elapsed + 1e-9)
            msg = f"FPS ~{moving_fps:5.1f} | overall {overall_fps:5.1f}"
            if infer_ms is not None:
                msg += f" | infer {infer_ms:5.1f} ms"
            msg += f" | detections {frames_with_any_det}/{total_frames}"
            print(msg)
            last_print = loop_end

        frame_idx += 1

except KeyboardInterrupt:
    print("⏹️ Stopped by user.")

finally:
    # --- Clean shutdown ---
    try:
        gpio_out.write(0, MASK)
    except:
        pass
    try:
        cap.release()
    except:
        pass

    # ================================
    # === Summary ===================
    # ================================

    total_time = time.time() - t0
    overall_fps = total_frames / (total_time + 1e-9)

    # Inference latency stats
    avg_infer = np.mean(infer_lat_ms) if infer_lat_ms else None
    p50_infer = np.percentile(infer_lat_ms, 50) if infer_lat_ms else None
    p90_infer = np.percentile(infer_lat_ms, 90) if infer_lat_ms else None

    # FPS comparison (when detecting vs not)
    det_fps   = (detected_frames / detected_time_acc) if detected_time_acc > 0 else 0.0
    nodet_fps = (not_detected_frames / not_detected_time_acc) if not_detected_time_acc > 0 else 0.0

    # Per-class summary
    class_summary = {}
    for k in sorted(class_counts.keys()):
        c = class_counts[k]
        class_summary[k] = {
            "frames_with_class": c,
            "detection_rate": (c / max(1, total_frames)),
            "mean_confidence": (class_conf_sum[k] / max(1, c))
        }

    # Build summary dictionary for reference
    summary = {
        "frames_total": int(total_frames),
        "duration_sec": round(total_time, 2),
        "overall_fps": round(overall_fps, 2),
        "fps_detecting": round(det_fps, 2),
        "fps_no_detections": round(nodet_fps, 2),
        "inference_ms_avg": (None if avg_infer is None else round(avg_infer, 2)),
        "inference_ms_p50": (None if p50_infer is None else round(p50_infer, 2)),
        "inference_ms_p90": (None if p90_infer is None else round(p90_infer, 2)),
        "frames_with_any_detection": int(frames_with_any_det),
        "detection_rate_overall": (frames_with_any_det / max(1, total_frames)),
        "per_class_proxy_accuracy": class_summary
        
    }

    print("\n====== RUN SUMMARY ======")
    print(json.dumps(summary, indent=2))
