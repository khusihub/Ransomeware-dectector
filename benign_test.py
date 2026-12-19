import os
import time

os.makedirs("test_vault", exist_ok=True)
print("Starting benign test: Creating 50 low-entropy .txt log files...")

for i in range(1, 51):
    file_path = os.path.join("test_vault", f"benign_log_{i}.txt")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(f"Normal system log entry #{i}. Status: OK. Entropy is low.\n" * 5)
    time.sleep(0.05)

print("Done! Created 50 normal .txt files in /test_vault. No malicious behavior detected.")