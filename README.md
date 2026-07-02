# 🎯 Soldier vs. Civilian Embedded Vision System

> Real-time human classification using YOLOv8 + ONNX Runtime on the AMD-Xilinx Kria KR260 FPGA board, with GPIO-driven LED/buzzer feedback.

---

## 📌 Overview

This project implements an embedded vision system capable of detecting and classifying **soldiers** and **civilians** in a live video feed — entirely on edge hardware. A custom-trained YOLOv8 model runs inference through ONNX Runtime on the Kria KR260's ARM CPU, and the result immediately drives physical outputs:

- 🟢 **Green LED** → Soldier detected
- 🔴 **Red LED + Buzzer** → Civilian detected

Built as a B.Sc. Final Project in the Department of Electrical Engineering and Electronics, Ariel University in Samaria.

**Authors:** Chagai Perez · Samuel Newman  
**Supervisor:** Dr. Emmanuel Bender  
**Project Head:** Prof. Joseph Bernstein

---

## 🗂️ Repository Structure

```
soldier-vs-civilian-vision/
│
├── training/
│   ├── train_model.txt             # YOLOv8 training script (Ultralytics)
│   └── data.yaml                   # Dataset config (classes, paths)
│
├── laptop_testing/
│   └── test_cam_multiobjects.py    # Local webcam inference + FPS logging
│
├── board/
│   ├── kr260_inference.ipynb       # Main Jupyter notebook for KR260 deployment
│
├── vivado/
│   ├── constraints.xdc             # PMOD1 GPIO pin assignments
│   └── README_vivado.md            # Steps to recreate the Vivado block design
│
├── models/
│   └── best.onnx                   # Trained ONNX model (add via Git LFS)
│
├── docs/
│   ├── ProjectBook.pdf             # Full project report
│   └── images/                     # Screenshots and demo photos
│
├── requirements.txt                # Python deps for laptop/training environment
└── README.md
```

---

## 🧠 How It Works

```
Camera Feed → Preprocess Frame → YOLOv8 (ONNX) Inference → Classify
                                                                 │
                                              ┌──────────────────┴──────────────────┐
                                         "soldier"                              "civilian"
                                       Green LED ON                      Red LED + Buzzer ON
```

The full pipeline runs on the **Kria KR260** (Zynq UltraScale+ MPSoC) using:
- **PYNQ** to load a custom FPGA bitstream and control GPIO pins via Python
- **ONNX Runtime** for CPU-based inference (no PyTorch required on-board)
- **OpenCV** for frame capture and preprocessing
- **Jupyter Notebook** as the development and execution environment

---

## 📊 Model Performance

Trained for **75 epochs** on a custom dataset of ~350 images (annotated via Roboflow).

| Metric | Value |
|---|---|
| Precision | 0.952 |
| Recall | 0.892 |
| mAP@0.5 | 0.949 |
| mAP@0.5–0.95 | 0.743 |
| Overall test accuracy | 82.35% |

**On-board performance (KR260 CPU-only):**

| Metric | Value |
|---|---|
| Average FPS | ~4.5 |
| Avg inference time | ~622 ms/frame |
| Soldier mean confidence | 0.86 |
| Civilian mean confidence | 0.80 |

**On laptop (CPU, Windows):**
- ~15.8 FPS under normal conditions

---

## 🛠️ Hardware

| Component | Details |
|---|---|
| FPGA Board | AMD-Xilinx Kria KR260 Robotics Starter Kit |
| SoC | Zynq UltraScale+ MPSoC |
| OS | Ubuntu 22.04.4 LTS (AMD image) |
| Camera | USB Webcam (V4L2, MJPG) |
| LEDs | 1× Green, 1× Red (220Ω resistors) |
| Buzzer | Active buzzer (200Hz, parallel with red LED) |
| GPIO Interface | PMOD1 header (AXI GPIO via custom Vivado bitstream) |

---

## ⚙️ Software Stack

| Component | Version |
|---|---|
| Python | 3.11.7 |
| Ultralytics YOLOv8 | 8.0.0 |
| ONNX Runtime | 1.22.1 |
| OpenCV-Python | 4.9.0 |
| PYNQ | 3.0.1 |
| Ubuntu | 22.04.4 LTS |
| Vivado Design Suite | 2023.1 |

---

## 🚀 Getting Started

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/soldier-vs-civilian-vision.git
cd soldier-vs-civilian-vision
```

### 2. Train the model (laptop/PC)

Install dependencies:
```bash
pip install -r requirements.txt
```

Train YOLOv8 on your dataset:
```bash
yolo detect train data=training/data.yaml model=yolov8n.pt imgsz=320 epochs=75
```

Export to ONNX:
```bash
yolo export model=runs/detect/train/weights/best.pt format=onnx imgsz=320 opset=12 simplify=True dynamic=False
```

### 3. Test locally (webcam)

```bash
python laptop_testing/test_cam_multiobjects.py
```

### 4. Deploy to KR260

1. Flash the KR260 SD card with the [AMD Ubuntu 22.04 image](https://xilinx.github.io/kria-apps-docs/)
2. Install PYNQ and Jupyter on the board following the [official docs](https://pynq.readthedocs.io)
3. Copy `models/best.onnx` and the Vivado-generated `kr260_gpio_2_wrapper.bit` + `.hwh` files to the Jupyter workspace on the board
4. Open `board/kr260_inference.ipynb` in Jupyter (via the board's IP on port 9090) and run all cells

```bash
pip install -r board/requirements_board.txt
```

### 5. Recreate the Vivado bitstream (optional)

See [`vivado/README_vivado.md`](vivado/README_vivado.md) for step-by-step instructions to rebuild the AXI GPIO block design and generate the `.bit` / `.hwh` files.

---

## 📸 Demo

| Soldier Detected (Green LED) | Civilian Detected (Red LED + Buzzer) |
|---|---|
| *(add photo here)* | *(add photo here)* |

| Multi-object detection |
|---|
| *(add photo here)* |

> 💡 Tip: drop your photos from section 6.3 of the report into `docs/images/` and link them above.

---

## 🔮 Future Work

- **Vitis AI / DPU acceleration** — compile the ONNX model to run on the KR260's Deep Processing Unit for a projected 5–10× FPS improvement
- **Larger, more diverse dataset** — additional uniforms, lighting conditions, and weapon types to improve generalization
- **INT8 quantization** — reduce model size and inference time with post-training quantization
- **Adaptive confidence thresholding** — dynamic threshold tuning based on scene conditions

---

## ⚠️ Ethical Notice

This system is strictly a **research and educational prototype**. It must not be used for autonomous decision-making in any operational or combat context. A human operator must remain in the loop at all times. Dataset limitations and environmental factors can cause misclassification; no deployment should occur without human verification and appropriate safety disclaimers.

---

## 📚 Citation / Report

Full project report: [`docs/ProjectBook.pdf`](docs/ProjectBook.pdf)

If you reference this work:
```
Perez, C. & Newman, S. (2025). Soldier vs. Civilian Embedded Vision System.
B.Sc. Final Project, Department of Electrical Engineering and Electronics,
Ariel University. Supervisor: Dr. E. Bender.
```

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.
