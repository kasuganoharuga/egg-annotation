import os
import cv2
import math
import argparse
import numpy as np
from tqdm import tqdm
from groundingdino.util.inference import Model

import warnings
warnings.filterwarnings("ignore")

def nms_numpy(boxes, scores, iou_threshold):
    x1 = boxes[:, 0]
    y1 = boxes[:, 1]
    x2 = boxes[:, 2]
    y2 = boxes[:, 3]
    areas = (x2 - x1 + 1) * (y2 - y1 + 1)
    order = scores.argsort()[::-1]

    keep = []
    while order.size > 0:
        i = order[0]
        keep.append(i)
        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])

        w = np.maximum(0.0, xx2 - xx1 + 1)
        h = np.maximum(0.0, yy2 - yy1 + 1)
        inter = w * h
        union = areas[i] + areas[order[1:]] - inter
        iou = inter / (union + 1e-6)

        inds = np.where(iou <= iou_threshold)[0]
        order = order[inds + 1]

    return keep


# === GroundingDINO Config ===
grounding_dino_model = Model(
    model_config_path="groundingdino/config/GroundingDINO_SwinT_OGC.py",
    model_checkpoint_path="groundingdino/weights/groundingdino_swint_ogc.pth"
)

BOX_THRESHOLD = 0.08
TEXT_THRESHOLD = 0.05
IOU_THRESHOLD = 0.6

# === Crop ROI Config ===
configs = {
    '#1': (576, 0, 1536, 1440),
    '#3': (128, 0, 1984, 1824),
    '#4': (832, 288, 768, 792),
    '#6': (778, 486, 1036, 972),
    '#7': (648, 389, 1010, 972),
    '#9': (1152, 324, 792, 810),
    '#10': (864, 324, 864, 810),
    '#2': None,
    '#5': None,
    '#8': None,
    '#11': None,
}


# === Args ===
parser = argparse.ArgumentParser(description="Auto annotate video with GroundingDINO")
parser.add_argument("--fn", type=str, default="#1-HV46E4B-7082R_2025_07_24_10AM_35_27.mp4", help="Video filename")
parser.add_argument("--dt", type=int, default=2, help="Seconds between frames")
args = parser.parse_args()

# === Prepare Input/Output ===
vid_fn = args.fn
if not os.path.exists(vid_fn):
    raise FileNotFoundError(f"❌ Video file not found: {vid_fn}")

vid_id = vid_fn.split('-')[0]
if not vid_id.startswith('#'):
    vid_id = f"#{vid_id}"  # 自动加上 # 来匹配 ROI 配置

vid_date = '_'.join(vid_fn.split('_')[1:4])
out_dir = f'{vid_id.replace("#", "")}-{vid_date}'
os.makedirs(f"{out_dir}/labels", exist_ok=True)

if vid_id not in configs:
    raise ValueError(f"❌ No ROI config found for {vid_id}. 请检查 ROI 配置。")

crop_info = configs[vid_id]
cap = cv2.VideoCapture(vid_fn)
if not cap.isOpened():
    raise IOError(f"❌ Cannot open video file: {vid_fn}")

if crop_info is None:
    # 全图
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    x, y, w, h = 0, 0, W, H
else:
    x, y, w, h = crop_info


# === Open Video ===
cap = cv2.VideoCapture(vid_fn)
if not cap.isOpened():
    raise IOError(f"❌ Cannot open video file: {vid_fn}")

fps = cap.get(cv2.CAP_PROP_FPS)
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
duration_sec = math.ceil(total_frames / fps)
zero_pad = len(str(total_frames))

frame_ids = [int(i * fps * args.dt) for i in range(duration_sec)]

# === Annotation Loop ===
for i, fid in tqdm(enumerate(frame_ids), total=len(frame_ids)):
    cap.set(cv2.CAP_PROP_POS_FRAMES, fid)
    ret, frame = cap.read()
    if not ret:
        print(f"⚠️ Failed at frame {fid}")
        continue

    crop = frame[y:y+h, x:x+w]
    H_crop, W_crop = crop.shape[:2]
    label_lines = []

    detections = grounding_dino_model.predict_with_classes(
        image=crop,
        classes=["all eggs"],
        box_threshold=BOX_THRESHOLD,
        text_threshold=TEXT_THRESHOLD
    )

    if len(detections.xyxy) == 0:
        continue

    boxes = np.array(detections.xyxy)
    scores = np.array(detections.confidence)
    keep = nms_numpy(boxes, scores, IOU_THRESHOLD)

    for idx in keep:
        x1, y1, x2, y2 = detections.xyxy[idx]
        conf = detections.confidence[idx]
        cls_id = detections.class_id[idx]

        bw = x2 - x1
        bh = y2 - y1

        # Filter unreasonable detections
        if cls_id != 0:
            continue
        if bw > W_crop * 0.25 or bh > H_crop * 0.25:
            continue
        if not (0.5 < bw / bh < 1.5):
            continue

        # Convert to YOLO xywh normalized format
        x_center = (x1 + x2) / 2 / W_crop
        y_center = (y1 + y2) / 2 / H_crop
        bw_norm = bw / W_crop
        bh_norm = bh / H_crop

        line = f"0 {x_center} {y_center} {bw_norm} {bh_norm}"
        label_lines.append(line)

    # Save labels if there is a detection
    if keep:
        out_name = f"{vid_id.replace('#','')}-{vid_date}-{fid:0{zero_pad}d}.txt"
        label_path = os.path.join(out_dir, 'labels', out_name)
        with open(label_path, 'w') as f:
            f.write("\n".join(label_lines))

cap.release()
print(f"✅ Auto-annotation completed. Labels saved to: {out_dir}/labels")
