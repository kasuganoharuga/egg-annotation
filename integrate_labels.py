import os
import shutil
import re

# === 配置路径 ===
notes_path = r"D:\7.29 annoation\notes2.txt"
source_root = r"D:\7.29 annoation"
output_root = r"D:\7.29 annoation\整合结果"

# === 创建输出目录 ===
for label in ["label0", "label1", "label2"]:
    os.makedirs(os.path.join(output_root, label), exist_ok=True)

# === 解析帧范围 ===
def parse_frames(frame_str):
    frame_list = []
    items = frame_str.strip(',').split(',')
    for item in items:
        if '-' in item:
            start, end = map(int, item.split('-'))
            frame_list.extend(range(start, end + 1))
        elif item.strip().isdigit():
            frame_list.append(int(item.strip()))
    return frame_list

# === 读取 notes2.txt ===
with open(notes_path, 'r') as f:
    lines = [line.strip() for line in f if line.strip()]

video_line = lines[0]
match = re.match(r"(#\d)-.*_(\d{4}_\d{2}_\d{2})", video_line)
if not match:
    raise ValueError(f"❌ 无法从视频名中提取简短前缀：{video_line}")
short_prefix = f"{match.group(1)}-{match.group(2)}"  # 例如 #2-2025_07_30
video_dir = os.path.join(source_root, video_line.split('.')[0], "labels")

# === 提取每个 label 的帧号
frame_dict = {"label0": [], "label1": [], "label2": []}
i = 1
while i < len(lines):
    label = lines[i]
    i += 1
    if i < len(lines):
        frame_dict[label] = parse_frames(lines[i])
        i += 1

# === 查找labels并复制 ===
for label, frames in frame_dict.items():
    for frame in frames:
        filename = f"{short_prefix}-{frame:05d}.txt"
        src_path = os.path.join(video_dir, filename)
        dst_path = os.path.join(output_root, label, filename)
        if os.path.exists(src_path):
            shutil.copy(src_path, dst_path)
