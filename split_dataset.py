import os, random, shutil

base_dir = "datasets/train"
val_dir = "datasets/val"
os.makedirs(f"{val_dir}/Lab", exist_ok=True)
os.makedirs(f"{val_dir}/Corridor", exist_ok=True)

for label in ["Lab", "Corridor"]:
    files = os.listdir(f"{base_dir}/{label}")
    random.shuffle(files)
    val_count = int(len(files) * 0.2)
    for f in files[:val_count]:
        shutil.move(f"{base_dir}/{label}/{f}", f"{val_dir}/{label}/{f}")
print("✅ 已自动划分 20% 作为验证集")
