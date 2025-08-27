import os

# 文件夹路径
folder_path = r"D:\7.29 annoation\#5-2025_07_30\labels"

for filename in os.listdir(folder_path):
    if filename.endswith(".txt"):
        old_path = os.path.join(folder_path, filename)

        # 已经有 # 的跳过
        if filename.startswith("#"):
            print(f"跳过（已有#）: {filename}")
            continue

        new_filename = f"#{filename}"
        new_path = os.path.join(folder_path, new_filename)

        # 如果新文件名已存在，跳过并提示
        if os.path.exists(new_path):
            print(f"⚠️ 已存在: {new_filename}，跳过")
            continue

        os.rename(old_path, new_path)
        print(f"已重命名: {filename} -> {new_filename}")

print("批量处理完成！")
