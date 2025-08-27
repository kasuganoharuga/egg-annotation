import os
import cv2
import argparse
import math
from glob import glob

# === Configurations ===
configs = {
    '#1': ((576, 0, 1536, 1440), 1),
    '#3': ((128, 0, 1984, 1824), 1),
    '#4': ((832, 288, 768, 792), 1),
    '#6': ((778, 486, 1036, 972), 1),
    '#7': ((648, 389, 1010, 972), 1),
    '#9': ((1152, 324, 792, 810), 1),
    '#10': ((864, 324, 864, 810), 1),
    '#2': (None, 1),
    '#5': (None, 1),
    '#8': (None, 1),
    '#11': (None, 1),
}

# === Args ===
parser = argparse.ArgumentParser(description="Video BBox Editor (No Frame Saving)")
parser.add_argument("--fn", type=str, default="#1-HV46E4B-7082R_2025_07_22_10AM_55_09.mp4", help="Video filename")
parser.add_argument("--dt", type=int, default=2, help="Seconds between frames")
parser.add_argument("--screen_width", type=int, default=1920)
parser.add_argument("--screen_height", type=int, default=1080)
parser.add_argument("--vertice_size", type=int, default=10)
args = parser.parse_args()

# === Setup ===
vid_fn = args.fn
vid_id = vid_fn.split('-')[0]

cap = cv2.VideoCapture(vid_fn)
if not cap.isOpened():
    raise IOError(f"Cannot open video {vid_fn}")

vid_date = '_'.join(vid_fn.split('_')[1:4])
out_dir = f'{vid_id}-{vid_date}'
os.makedirs(f'{out_dir}/labels', exist_ok=True)
crop_info, stride_sec = configs[vid_id]
if crop_info is None:
    x, y, w, h = 0, 0, int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
else:
    x, y, w, h = crop_info

fps = cap.get(cv2.CAP_PROP_FPS)
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
duration_sec = math.ceil(total_frames / fps)
zero_pad = len(str(total_frames))
frame_ids = [int(i * fps * args.dt) for i in range(duration_sec)]

# === Globals ===
H, W = h, w
dragging = False
selected_contour = None
selected_point_idx = None
vertice_size = args.vertice_size
screen_width = args.screen_width
screen_height = args.screen_height
contours = []
scale_factor = 1.0
current_idx = 0
current_label = '0' 

def frame_name(fid):
    return f"{vid_id}-{vid_date}-{fid:0{zero_pad}d}"

def load_contours(label_path):
    cs = []
    if os.path.exists(label_path):
        with open(label_path, 'r') as file:
            for line in file:
                data = line.strip().split()
                label = data[0]
                x, y, w_, h_ = map(float, data[1:])
                pts = [
                    (int((x - w_ / 2) * W), int((y - h_ / 2) * H)),
                    (int((x + w_ / 2) * W), int((y + h_ / 2) * H))
                ]
                cs.append((label, pts))
    return cs

def save_contours(label_path, contours):
    if contours and len(contours[0][1]) == 2:
        with open(label_path, 'w') as file:
            for label, points in contours:
                if len(points) < 2:
                    continue
                (x1, y1), (x2, y2) = [(x / W, y / H) for x, y in points]
                xc, yc = (x1 + x2) / 2, (y1 + y2) / 2
                w_, h_ = abs(x2 - x1), abs(y2 - y1)
                file.write(f"{label} {xc} {yc} {w_} {h_}\n")
    else:
        if os.path.exists(label_path):
            os.remove(label_path)

def resize_image(image):
    global scale_factor
    H0, W0 = image.shape[:2]
    scale_factor = min(screen_width / W0, screen_height / H0)
    return cv2.resize(image, (int(W0 * scale_factor), int(H0 * scale_factor)))

def draw_image():
    vis = resized.copy()
    for ci, (label, pts) in enumerate(contours):
        if label == '0':
            label_color = (0, 255, 0)
        elif label == '1':
            label_color = (0, 0, 255)
        else:
            label_color = (255, 0, 0)
        color = (0, 255, 255) if ci == selected_contour else label_color    
        s_pts = [(int(x * scale_factor), int(y * scale_factor)) for x, y in pts]
        if len(s_pts) > 1:
            (x1, y1), (x2, y2) = s_pts
            cv2.rectangle(vis, (x1, y1), (x2, y2), color, 2)
            s_pts += [(x1, y2), (x2, y1)]
        for p in s_pts:
            cv2.circle(vis, p, vertice_size, (0, 0, 255), -1)
    cv2.imshow("BBox Editor", vis)
    cv2.setWindowTitle("BBox Editor", current_frame_name)

def reset_selection():
    global dragging, selected_contour, selected_point_idx
    dragging = False
    selected_contour = None
    selected_point_idx = None

def load_frame(idx):
    global contours, resized, current_frame_name
    fid = frame_ids[idx]
    cap.set(cv2.CAP_PROP_POS_FRAMES, fid)
    ret, frame = cap.read()
    if not ret:
        raise RuntimeError(f"Failed at frame {fid}")
    crop = frame[y:y+h, x:x+w]
    resized = resize_image(crop)
    current_frame_name = frame_name(fid)
    label_path = f"{out_dir}/labels/{current_frame_name}.txt"
    contours = load_contours(label_path)

def record_label_to_notes(video_name, label, frame_number):
    notes_file = "notes2.txt"
    notes = {}
    current_vid = None
    current_label = None

    # === 1. 读取文件结构 ===
    if os.path.exists(notes_file):
        with open(notes_file, 'r') as f:
            lines = f.readlines()

        for i, line in enumerate(lines):
            line = line.strip()
            if line.endswith('.mp4'):
                current_vid = line
                notes[current_vid] = {"label0": [], "label1": [], "label2": []}
                current_label = None
            elif line in ['label0', 'label1', 'label2']:
                current_label = line
            elif current_label and current_vid:
                values = [v.strip() for v in line.strip().split(',') if v.strip()]
                notes[current_vid][current_label].extend(values)
    else:
        lines = []

    # === 2. 添加当前帧号 ===
    if video_name not in notes:
        notes[video_name] = {"label0": [], "label1": [], "label2": []}

    label_key = f"label{label}"
    frame_str = str(frame_number)

    existing_values = set()
    for part in notes[video_name][label_key]:
        if '-' in part:
            start, end = map(int, part.split('-'))
            existing_values.update(range(start, end + 1))
        else:
            existing_values.add(int(part))

    if int(frame_number) not in existing_values:
        notes[video_name][label_key].append(frame_str)

    # === 3. 写回文件，保持原格式 ===
    with open(notes_file, 'w') as f:
        for vid in notes:
            f.write(f"{vid}\n")
            for label in ['label0', 'label1', 'label2']:
                f.write(f"{label}\n")
                if notes[vid][label]:
                    f.write(','.join(notes[vid][label]) + '\n')


def on_mouse(event, x, y, flags, param):
    global dragging, selected_contour, selected_point_idx
    orig_x, orig_y = int(x / scale_factor), int(y / scale_factor)
    if event == cv2.EVENT_LBUTTONDOWN:
        for ci, (_, pts) in enumerate(contours):
            if len(pts) == 1: all_pts = pts
            else:
                (x1, y1), (x2, y2) = pts
                edge = False
                if abs(orig_x - x1) < vertice_size and y1 + vertice_size < orig_y < y2 - vertice_size:
                    edge, selected_point_idx = True, [0, 2]
                elif abs(orig_x - x2) < vertice_size and y1 + vertice_size < orig_y < y2 - vertice_size:
                    edge, selected_point_idx = True, [1, 3]
                elif abs(orig_y - y1) < vertice_size and x1 + vertice_size < orig_x < x2 - vertice_size:
                    edge, selected_point_idx = True, [0, 3]
                elif abs(orig_y - y2) < vertice_size and x1 + vertice_size < orig_x < x2 - vertice_size:
                    edge, selected_point_idx = True, [1, 2]
                if edge:
                    selected_contour, dragging = ci, True
                    draw_image(); return
                all_pts = pts + [(x1, y2), (x2, y1)]
            for pi, (px, py) in enumerate(all_pts):
                if abs(orig_x - px) < vertice_size and abs(orig_y - py) < vertice_size:
                    selected_contour, selected_point_idx, dragging = ci, [pi], True
                    draw_image(); return
        selected_contour = None
        draw_image()
    elif event == cv2.EVENT_MOUSEMOVE and dragging and selected_contour is not None:
        pts = contours[selected_contour][1]
        if len(pts) == 1 or (len(selected_point_idx) == 1 and selected_point_idx[0] < 2):
            pts[selected_point_idx[0]] = (orig_x, orig_y)
        else:
            (x1, y1), (x2, y2) = pts
            if len(selected_point_idx) == 2:
                if selected_point_idx == [0, 2]: pts[0] = (orig_x, y1)
                elif selected_point_idx == [1, 3]: pts[1] = (orig_x, y2)
                elif selected_point_idx == [0, 3]: pts[0] = (x1, orig_y)
                elif selected_point_idx == [1, 2]: pts[1] = (x2, orig_y)
            else:
                if selected_point_idx[0] == 2: pts[0], pts[1] = (orig_x, y1), (x2, orig_y)
                elif selected_point_idx[0] == 3: pts[0], pts[1] = (x1, orig_y), (orig_x, y2)
        draw_image()
    elif event == cv2.EVENT_LBUTTONUP:
        dragging, selected_point_idx = False, None
        if selected_contour is not None:
            label_path = f"{out_dir}/labels/{current_frame_name}.txt"
            save_contours(label_path, contours)
    elif event == cv2.EVENT_RBUTTONDOWN:
        global current_label
        if selected_contour is None:
            contours.append((current_label, [(orig_x, orig_y)]))
            selected_contour = len(contours) - 1
        else:
            pts = contours[selected_contour][1]
            if len(pts) == 1:
                pts.append((orig_x, orig_y))
            else:
                contours.append((current_label, [(orig_x, orig_y)]))
                selected_contour = len(contours) - 1
        draw_image()
        label_path = f"{out_dir}/labels/{current_frame_name}.txt"
        save_contours(label_path, contours)
        if current_label in ['1', '2']:
            record_label_to_notes(
                video_name=f"{vid_id}-{vid_date}.mp4",
                label=current_label,
                frame_number=frame_ids[current_idx]
            )

# === Main ===
load_frame(current_idx)
cv2.namedWindow("BBox Editor", cv2.WINDOW_GUI_NORMAL)
cv2.resizeWindow("BBox Editor", screen_width, screen_height)
cv2.setMouseCallback("BBox Editor", on_mouse)
draw_image()

while True:
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'): break
    elif key == ord('a'):
        current_idx = max(0, current_idx - 1)
        load_frame(current_idx); reset_selection(); draw_image()
    elif key == ord('d'):
        current_idx = min(len(frame_ids) - 1, current_idx + 1)
        load_frame(current_idx); reset_selection(); draw_image()
    elif key == ord('s') and selected_contour is not None:
        contours.pop(selected_contour)
        label_path = f"{out_dir}/labels/{current_frame_name}.txt"
        save_contours(label_path, contours)
        reset_selection(); draw_image()
    elif key == ord('0'):
        current_label = '0'
        print("Switched to label 0 (True egg)")
    elif key == ord('1'):
        current_label = '1'
        print("Switched to label 1 (Cracked/unclean egg)")
    elif key == ord('2'):
        current_label = '2'
        print("Switched to label 2 (Special type)")

cv2.destroyAllWindows()
