import os
import math
import time
from collections import deque
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

MONITOR_DIR = os.path.join(os.getcwd(), "test_sandbox")
CANARY_FILENAME = "CANARY_TRAP_DO_NOT_DELETE.txt"
ENTROPY_THRESHOLD = 7.2
BURST_THRESHOLD = 5
BURST_WINDOW_SECONDS = 5.0

class RansomwareDetectorHandler(FileSystemEventHandler):
    def __init__(self, canary_path):
        super().__init__()
        self.canary_path = os.path.abspath(canary_path)
        self.modification_timestamps = deque()

    @staticmethod
    def calculate_shannon_entropy(filepath):
        try:
            with open(filepath, "rb") as f:
                data = f.read(65536)
            if not data:
                return 0.0

            freq = {}
            for byte in data:
                freq[byte] = freq.get(byte, 0) + 1

            entropy = 0.0
            total_bytes = len(data)
            for count in freq.values():
                p = count / total_bytes
                entropy -= p * math.log2(p)
            return entropy
        except Exception:
            return 0.0

    def trigger_alert(self, alert_type, details):
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        print("\n" + "=" * 65)
        print(f"[ALERT: POTENTIAL RANSOMWARE ACTIVITY DETECTED]")
        print(f"Time    : {timestamp}")
        print(f"Trigger : {alert_type}")
        print(f"Details : {details}")
        print("=" * 65 + "\n")

    def on_modified(self, event):
        if event.is_directory:
            return

        file_path = os.path.abspath(event.src_path)
        current_time = time.time()

        if file_path == self.canary_path:
            self.trigger_alert(
                "CANARY INTEGRITY VIOLATION",
                f"Canary file was modified or overwritten: {file_path}"
            )
            return

        entropy = self.calculate_shannon_entropy(file_path)
        if entropy >= ENTROPY_THRESHOLD:
            self.trigger_alert(
                "HIGH ENTROPY / ENCRYPTION SIGNATURE",
                f"File '{os.path.basename(file_path)}' entropy spiked to {entropy:.2f}/8.00"
            )

        self.modification_timestamps.append(current_time)
        while self.modification_timestamps and (current_time - self.modification_timestamps[0] > BURST_WINDOW_SECONDS):
            self.modification_timestamps.popleft()

        if len(self.modification_timestamps) >= BURST_THRESHOLD:
            self.trigger_alert(
                "BURST MODIFICATION VELOCITY",
                f"{len(self.modification_timestamps)} files modified within {BURST_WINDOW_SECONDS}s"
            )
            self.modification_timestamps.clear()

    def on_deleted(self, event):
        if not event.is_directory and os.path.abspath(event.src_path) == self.canary_path:
            self.trigger_alert(
                "CANARY DESTRUCTION DETECTED",
                f"Critical canary file was deleted: {event.src_path}"
            )

def setup_environment():
    os.makedirs(MONITOR_DIR, exist_ok=True)
    canary_path = os.path.join(MONITOR_DIR, CANARY_FILENAME)
    
    if not os.path.exists(canary_path):
        with open(canary_path, "w") as f:
            f.write("CANARY_TRAP_FILE: System security token. Any alteration flags ransomware.")
    
    return canary_path

if __name__ == "__main__":
    canary = setup_environment()
    event_handler = RansomwareDetectorHandler(canary)
    observer = Observer()
    observer.schedule(event_handler, path=MONITOR_DIR, recursive=False)
    observer.start()

    print("-" * 65)
    print(" RANSOMWARE DETECTION AGENT ACTIVE")
    print(f" Target Directory : {MONITOR_DIR}")
    print(f" Canary Trap      : {canary}")
    print(" Press Ctrl+C in terminal to stop.")
    print("-" * 65)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()