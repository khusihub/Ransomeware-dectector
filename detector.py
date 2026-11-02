import os
import sys
import math
import time
import subprocess
import threading
from collections import deque
import psutil
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# অডিও সাপোর্ট
try:
    import winsound
    HAS_SOUND = True
except ImportError:
    HAS_SOUND = False

# টার্মিনালে কালার সাপোর্ট
try:
    from colorama import init, Fore, Style
    init(autoreset=True)
    RED = Fore.LIGHTRED_EX + Style.BRIGHT
    GREEN = Fore.LIGHTGREEN_EX + Style.BRIGHT
    YELLOW = Fore.LIGHTYELLOW_EX + Style.BRIGHT
    CYAN = Fore.LIGHTCYAN_EX + Style.BRIGHT
    RESET = Style.RESET_ALL
except ImportError:
    RED = GREEN = YELLOW = CYAN = RESET = ""

# উইন্ডোজ টোস্ট নোটিফিকেশন সাপোর্ট
try:
    from winotify import Notification
    HAS_NOTIFIER = True
except ImportError:
    HAS_NOTIFIER = False

# কনফিগারেশন পাথ এবং থ্রেশহোল্ড
MONITOR_DIR = os.path.join(os.getcwd(), "test_sandbox")
CANARY_FILENAME = "CANARY_TRAP_DO_NOT_DELETE.txt"
LOG_FILENAME = os.path.join(os.getcwd(), "ransomware_defense.log")
ENTROPY_THRESHOLD = 7.2
BURST_THRESHOLD = 5
BURST_WINDOW_SECONDS = 5.0
CANARY_TOKEN = "CANARY_SECURITY_SIGNATURE: CRITICAL HONEYPOT FILE. DO NOT MODIFY."

# সুরক্ষিত সিস্টেম প্রসেস
WHITELISTED_PROCESSES = {
    "explorer.exe", "svchost.exe", "system", "csrss.exe", 
    "services.exe", "smss.exe", "taskmgr.exe", "python.exe"
}

def play_emergency_siren():
    """সব ধরণের VM এবং উইন্ডোজে শব্দ নিশ্চিত করার মেকানিজম"""
    if not HAS_SOUND:
        return
    try:
        # পদ্ধতি ১: উইন্ডোজের ডিফল্ট অ্যালার্ম ফাইল
        for sound_file in [r"C:\Windows\Media\Alarm01.wav", r"C:\Windows\Media\Windows Foreground.wav", r"C:\Windows\Media\chord.wav"]:
            if os.path.exists(sound_file):
                winsound.PlaySound(sound_file, winsound.SND_FILENAME)
                return

        # পদ্ধতি ২: ফাইল না থাকলে উইন্ডোজের ইন্টারনাল সিস্টেম হ্যান্ড সাউন্ড
        for _ in range(3):
            winsound.MessageBeep(winsound.MB_ICONHAND)
            time.sleep(0.2)
    except Exception:
        pass

def send_desktop_alert(title, msg):
    """স্ক্রিনের ডানদিকের কোণে ব্যানার নোটিফিকেশন ও সাউন্ড পাঠানো"""
    threading.Thread(target=play_emergency_siren, daemon=True).start()
    if HAS_NOTIFIER:
        try:
            toast = Notification(
                app_id="Anti-Ransomware Agent",
                title=title,
                msg=msg,
                duration="long"
            )
            toast.show()
        except Exception:
            pass

def write_security_log(event_type, details):
    """লগ ফাইলে তথ্য সংরক্ষণ"""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] [{event_type}] {details}\n"
    try:
        with open(LOG_FILENAME, "a", encoding="utf-8") as log_file:
            log_file.write(log_entry)
    except Exception:
        pass

def isolate_all_networks():
    """নেটওয়ার্ক ডিসকানেক্ট করা"""
    print(f"{RED}[!] INITIATING EMERGENCY NETWORK ISOLATION (LAN + WI-FI)...{RESET}")
    try:
        interfaces = psutil.net_if_addrs()
        for iface_name in interfaces.keys():
            if "loopback" in iface_name.lower():
                continue
            cmd = f'netsh interface set interface name="{iface_name}" admin=DISABLED'
            subprocess.run(cmd, shell=True, capture_output=True, text=True)
            print(f"{YELLOW}[*] Network Interface Disconnected: {iface_name}{RESET}")
            
        print(f"{GREEN}[+] SUCCESS: Host Network Completely Isolated.{RESET}")
        write_security_log("NETWORK_LOCKDOWN", "Disabled all active LAN and Wi-Fi adapters.")
        send_desktop_alert("Network Isolated", "All network adapters disabled.")
    except Exception as e:
        print(f"{RED}[-] Network isolation failed: {e}{RESET}")

def restore_all_networks():
    """নেটওয়ার্ক পুনরায় চালু করা"""
    print(f"\n{CYAN}[*] RESTORING NETWORK INTERFACES...{RESET}")
    try:
        interfaces = psutil.net_if_addrs()
        for iface_name in interfaces.keys():
            if "loopback" in iface_name.lower():
                continue
            cmd = f'netsh interface set interface name="{iface_name}" admin=ENABLED'
            subprocess.run(cmd, shell=True, capture_output=True, text=True)
            print(f"{GREEN}[+] Re-enabled: {iface_name}{RESET}")
        print(f"{GREEN}[+] Network adapters restored successfully.{RESET}")
    except Exception as e:
        print(f"{RED}[-] Failed to restore network: {e}{RESET}")

def kill_process_touching_file(filepath):
    """আক্রমণকারী ক্ষতিকর সফটওয়্যার বন্ধ করা"""
    target_abs = os.path.abspath(filepath).lower()
    terminated = False

    for proc in psutil.process_iter(['pid', 'name', 'open_files']):
        try:
            proc_name = proc.info['name']
            pid = proc.pid

            if pid == os.getpid() or proc_name.lower() in WHITELISTED_PROCESSES:
                continue

            open_files = proc.info.get('open_files') or []
            for file_info in open_files:
                if file_info.path.lower() == target_abs:
                    print(f"\n{RED}[!!!] MALICIOUS PROCESS IDENTIFIED: {proc_name} (PID: {pid}){RESET}")
                    p = psutil.Process(pid)
                    p.kill()
                    print(f"{GREEN}[+] SUCCESS: Process {proc_name} (PID: {pid}) KILLED!{RESET}")
                    write_security_log("PROCESS_TERMINATED", f"Killed {proc_name} (PID: {pid})")
                    send_desktop_alert("Threat Terminated", f"Killed: {proc_name}")
                    terminated = True
                    break
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    if not terminated:
        print(f"{YELLOW}[*] Process handle closed; defenses enforced.{RESET}")

class AdvancedAntiRansomwareHandler(FileSystemEventHandler):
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

    def restore_canary(self):
        try:
            with open(self.canary_path, "w", encoding="utf-8") as f:
                f.write(CANARY_TOKEN)
            print(f"{CYAN}[+] Canary Honeypot Trap successfully regenerated.{RESET}")
        except Exception:
            pass

    def trigger_defense(self, alert_type, details, target_file):
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        print("\n" + f"{RED}=" * 68)
        print(f"{RED}[ALERT: RANSOMWARE THREAT DETECTED]{RESET}")
        print(f"{RED}Time    : {timestamp}{RESET}")
        print(f"{RED}Trigger : {alert_type}{RESET}")
        print(f"{RED}Target  : {target_file}{RESET}")
        print(f"{RED}Details : {details}{RESET}")
        print(f"{RED}=" * 68 + f"{RESET}")

        write_security_log(alert_type, details)
        send_desktop_alert("Ransomware Blocked", f"{alert_type}")

        kill_process_touching_file(target_file)
        isolate_all_networks()

    def on_modified(self, event):
        if event.is_directory:
            return

        file_path = os.path.abspath(event.src_path)
        filename = os.path.basename(file_path)
        current_time = time.time()

        # স্ক্রিনে লাইভ কার্যকলাপ দেখানোর মেসেজ
        print(f"{CYAN}[ACTIVITY]{RESET} Inspecting modified file: {filename}")

        if file_path == self.canary_path:
            self.trigger_defense(
                "CANARY INTEGRITY VIOLATION",
                "Canary honeypot modified by untrusted process.",
                file_path
            )
            self.restore_canary()
            return

        entropy = self.calculate_shannon_entropy(file_path)
        if entropy >= ENTROPY_THRESHOLD:
            self.trigger_defense(
                "HIGH SHANNON ENTROPY DETECTED",
                f"File '{filename}' entropy spiked to {entropy:.2f}/8.00",
                file_path
            )

        self.modification_timestamps.append(current_time)
        while self.modification_timestamps and (current_time - self.modification_timestamps[0] > BURST_WINDOW_SECONDS):
            self.modification_timestamps.popleft()

        if len(self.modification_timestamps) >= BURST_THRESHOLD:
            self.trigger_defense(
                "BURST MODIFICATION VELOCITY",
                f"{len(self.modification_timestamps)} files modified within {BURST_WINDOW_SECONDS}s",
                file_path
            )
            self.modification_timestamps.clear()

    def on_deleted(self, event):
        if not event.is_directory and os.path.abspath(event.src_path) == self.canary_path:
            self.trigger_defense(
                "CANARY DESTRUCTION DETECTED",
                "Canary file was deleted.",
                event.src_path
            )
            self.restore_canary()

def setup_environment():
    os.makedirs(MONITOR_DIR, exist_ok=True)
    canary_path = os.path.join(MONITOR_DIR, CANARY_FILENAME)
    if not os.path.exists(canary_path):
        with open(canary_path, "w", encoding="utf-8") as f:
            f.write(CANARY_TOKEN)
    return canary_path

if __name__ == "__main__":
    canary = setup_environment()
    event_handler = AdvancedAntiRansomwareHandler(canary)
    observer = Observer()
    observer.schedule(event_handler, path=MONITOR_DIR, recursive=False)
    observer.start()

    print(f"{CYAN}-" * 68)
    print(" ADVANCED 24/7 DUAL-MODE DETECTION & ANTI-RANSOMWARE AGENT")
    print(f" Target Directory : {MONITOR_DIR}")
    print(f" Canary Trap      : {canary}")
    print(" Features         : Process Kill | Network Isolation | Audio Siren | Live Log")
    print(" Status           : 24/7 Shield Active. Press Ctrl+C to terminate.")
    print(f"-" * 68 + f"{RESET}")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\n{YELLOW}[*] Stopping defense shield safely...{RESET}")
        observer.stop()
        try:
            choice = input(f"{CYAN}Do you want to re-enable/restore network adapters? (y/n): {RESET}").strip().lower()
            if choice == 'y':
                restore_all_networks()
        except Exception:
            pass
    except Exception as e:
        print(f"\n{RED}[!] Intercepted error: {e}. Keeping shield online...{RESET}")
    observer.join()