# Egg Annotation Tool (Auto + Manual Review)

This project is a dataset annotation tool for egg classification.  
It combines **automatic detection** (YOLOv11) with a **manual bounding box editor** for correction.  

---

## 🎯 Label Definition
- `label0` → Good eggs (normal, overlapping, with feathers)
- `label1` → Dirty eggs (stained, with chicken manure)
- `label2` → Broken eggs (cracked / damaged)

---

## 🔧 Features
- **Auto Annotation**: run YOLO model to generate initial bounding boxes
- **Manual Review Tool**: check and adjust boxes using a GUI
- **Integrated Labels**: combine results into YOLO format
- **Export**: labels are saved in `labels/` with the same filename as the image

---

## 🚀 Usage

### 1. Install dependencies
```bash
pip install ultralytics opencv-python torch
```

### 2. Auto annotation
```bash
python auto.py
```

### 3. Manual review
```bash
python bbox_editor.py
```

### 4. Integrate labels
```bash
python integrate_labels.py
```

---

## 📁 Project Structure
```
egg-annotation/
├── auto.py
├── auto_annotate.py
├── bbox_editor.py
├── integrate_labels.py
├── labels.py
├── README.md
├── requirements.txt
├── .gitignore
└── samples/
    ├── frame_0001.jpg
    ├── frame_0001.txt
    └── ...
```

---

## ⚠️ Notes
- The YOLO model file (`yolo11n.pt`) is **not included**; please download separately.
- Large video datasets are not uploaded to GitHub.
