import os
import shutil

# === 配置路径 ===
base_dir = r"D:\7.29 annoation"   # 根目录
notes_path = os.path.join(base_dir, "notes.txt")
out_base = os.path.join(base_dir, "classified")

# 创建 label0/1/2 文件夹
for lbl in ["label0", "label1", "label2"]:
    os.makedirs(os.path.join(out_base, lbl), exist_ok=True)

def parse_frames(line):
    """解析帧号/区间"""
    frames = []
    parts = [p.strip() for p in line.split(',') if p.strip()]
    for p in parts:
        if '-' in p:
            a, b = p.split('-')
            frames.extend(range(int(a), int(b) + 1))
        else:
            frames.append(int(p))
    return frames

with open(notes_path, "r", encoding="utf-8") as f:
    lines = [line.strip() for line in f if line.strip()]

video_name = None
label_type = None
frame_map = {}

for line in lines:
    if line.startswith("#"):  # 视频文件名
        video_name = line
        frame_map[video_name] = {"label0": [], "label1": [], "label2": []}
    elif line.startswith("label"):
        label_type = line
    else:
        if video_name and label_type:
            frames = parse_frames(line)
            frame_map[video_name][label_type].extend(frames)

# === 开始分类 ===
for video, labels_dict in frame_map.items():
    video_dir = os.path.join(base_dir, video, "labels")
    if not os.path.exists(video_dir):
        print(f"⚠️ 未找到 {video_dir}")
        continue

    for label, frames in labels_dict.items():
        out_dir = os.path.join(out_base, label)

        for frame in frames:
            fname = f"{video}-{frame:05d}.txt"
            src = os.path.join(video_dir, fname)
            if os.path.exists(src):
                # 为避免重名，复制时加上视频名前缀
                dst = os.path.join(out_dir, f"{video}-{frame:05d}.txt")
                shutil.copy(src, dst)
            else:
                print(f"⚠️ 未找到文件: {src}")

print("✅ 分类完成！")
