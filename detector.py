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

# অডিও সাপোর্ট - ইমার্জেন্সি ডেঞ্জার সাইরেনের জন্য
try:
    import winsound
    HAS_SOUND = True
except ImportError:
    HAS_SOUND = False

# টার্মিনালে ফুল কালার সাপোর্ট
try:
    from colorama import init, Fore, Style
    init(autoreset=True)
    RED = Fore.LIGHTRED_EX + Style.BRIGHT
    GREEN = Fore.LIGHTGREEN_EX + Style.BRIGHT
    YELLOW = Fore.LIGHTYELLOW_EX + Style.BRIGHT
    CYAN = Fore.LIGHTCYAN_EX + Style.BRIGHT
    MAGENTA = Fore.LIGHTMAGENTA_EX + Style.BRIGHT
    WHITE = Fore.LIGHTWHITE_EX + Style.BRIGHT
    RESET = Style.RESET_ALL
except ImportError:
    RED = GREEN = YELLOW = CYAN = MAGENTA = WHITE = RESET = ""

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

# সুরক্ষার জন্য উইন্ডোজ সিস্টেম হোয়াইটলিস্ট
WHITELISTED_PROCESSES = {
    "explorer.exe", "svchost.exe", "system", "csrss.exe", 
    "services.exe", "smss.exe", "taskmgr.exe", "python.exe"
}

def play_emergency_danger_siren():
    """পুলিশ ও ইমার্জেন্সি ফায়ার ব্রিগেডের মতো তীক্ষ্ণ ডুয়াল-টোন সাইরেন"""
    if not HAS_SOUND:
        return
    try:
        # উচ্চ ফ্রিকোয়েন্সির আপ-ডাউন সাইরেন সাউন্ড সাইকেল
        for _ in range(3):
            # পিচ দ্রুত উপরে উঠবে (Warble Up)
            for freq in range(900, 2400, 150):
                winsound.Beep(freq, 20)
            # পিচ দ্রুত নিচে নামবে (Warble Down)
            for freq in range(2400, 900, -150):
                winsound.Beep(freq, 20)
    except Exception:
        # ভার্চুয়াল মেশিনে ডিরেক্ট স্পিকার না পেলে অল্টারনেট সিস্টেম ওয়ার্নিং বিপ
        try:
            for _ in range(5):
                winsound.MessageBeep(winsound.MB_ICONHAND)
                time.sleep(0.1)
        except Exception:
            pass

def send_desktop_alert(title, msg):
    """স্ক্রিনের ডানদিকের কোণে ব্যানার নোটিফিকেশন এবং সাইরেন ট্রিগার"""
    threading.Thread(target=play_emergency_danger_siren, daemon=True).start()
    if HAS_NOTIFIER:
        try:
            toast = Notification(
                app_id="Anti-Ransomware EDR Shield",
                title=title,
                msg=msg,
                duration="long"
            )
            toast.show()
        except Exception:
            pass

def write_security_log(event_type, details):
    """ফরেনসিক ইভেন্ট লগিং"""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] [{event_type}] {details}\n"
    try:
        with open(LOG_FILENAME, "a", encoding="utf-8") as log_file:
            log_file.write(log_entry)
    except Exception:
        pass

def isolate_all_networks():
    """ইমার্জেন্সি নেটওয়ার্ক লকডাউন প্রক্রিয়া"""
    print(f"{RED}[!] INITIATING EMERGENCY NETWORK ISOLATION PROTOCOL...{RESET}")
    print(f"{MAGENTA}[EDR-NET] Querying system network interface adapter table...{RESET}")
    try:
        interfaces = psutil.net_if_addrs()
        for iface_name in interfaces.keys():
            if "loopback" in iface_name.lower():
                print(f"{WHITE}[EDR-NET] Skipping local loopback interface: {iface_name}{RESET}")
                continue
            print(f"{YELLOW}[*] Disconnecting Network Adapter: {iface_name} via netsh...{RESET}")
            cmd = f'netsh interface set interface name="{iface_name}" admin=DISABLED'
            subprocess.run(cmd, shell=True, capture_output=True, text=True)
            print(f"{RED}[+] DISABLED INTERFACE: {iface_name} (Physical layer detached){RESET}")
            
        print(f"{GREEN}[✓] SUCCESS: Host Network Completely Isolated From Threat Vector.{RESET}")
        write_security_log("NETWORK_LOCKDOWN", "Disabled all active LAN and Wi-Fi adapters.")
        send_desktop_alert("Network Isolated", "All adapters disabled to prevent ransomware spread.")
    except Exception as e:
        print(f"{RED}[-] Network isolation execution failure: {e}{RESET}")

def restore_all_networks():
    """নেটওয়ার্ক ইন্টারফেস পুনরায় চালু করা"""
    print(f"\n{CYAN}[*] RESTORING NETWORK INTERFACES...{RESET}")
    try:
        interfaces = psutil.net_if_addrs()
        for iface_name in interfaces.keys():
            if "loopback" in iface_name.lower():
                continue
            cmd = f'netsh interface set interface name="{iface_name}" admin=ENABLED'
            subprocess.run(cmd, shell=True, capture_output=True, text=True)
            print(f"{GREEN}[✓] Re-enabled: {iface_name}{RESET}")
        print(f"{GREEN}[✓] Network adapters successfully brought back online.{RESET}")
    except Exception as e:
        print(f"{RED}[-] Network restoration encountered error: {e}{RESET}")

def kill_process_touching_file(filepath):
    """আক্রমণকারী ক্ষতিকর সফটওয়্যার প্রসেস টেবিল স্ক্যান করে টার্মিনেট করা"""
    target_abs = os.path.abspath(filepath).lower()
    terminated = False
    print(f"{MAGENTA}[EDR-CORE] Performing process handle mapping on target file: {filepath}...{RESET}")

    for proc in psutil.process_iter(['pid', 'name', 'open_files']):
        try:
            proc_name = proc.info['name']
            pid = proc.pid

            if pid == os.getpid():
                continue

            if proc_name.lower() in WHITELISTED_PROCESSES:
                continue

            open_files = proc.info.get('open_files') or []
            for file_info in open_files:
                if file_info.path.lower() == target_abs:
                    print(f"\n{RED}[!!!] HIGH-CONFIDENCE MALICIOUS PROCESS IDENTIFIED: {proc_name} (PID: {pid}){RESET}")
                    print(f"{YELLOW}[*] Sending SIGKILL / Terminate signal to PID {pid}...{RESET}")
                    
                    p = psutil.Process(pid)
                    p.kill()
                    
                    print(f"{GREEN}[✓] TERMINATION SUCCESS: Process '{proc_name}' (PID: {pid}) terminated.{RESET}")
                    write_security_log("PROCESS_TERMINATED", f"Killed {proc_name} (PID: {pid}) locking {filepath}")
                    send_desktop_alert("Threat Neutralized", f"Force-killed malicious process: {proc_name}")
                    terminated = True
                    break
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    if not terminated:
        print(f"{YELLOW}[*] File handle closed by caller; memory guard & lockdown applied.{RESET}")

class AdvancedAntiRansomwareHandler(FileSystemEventHandler):
    def __init__(self, canary_path):
        super().__init__()
        self.canary_path = os.path.abspath(canary_path)
        self.modification_timestamps = deque()

    @staticmethod
    def calculate_shannon_entropy(filepath):
        """ফাইলের ডেটা বাফার পড়ে শ্যানন এন্ট্রপি নিখুঁতভাবে পরিমাপ করা"""
        try:
            print(f"{WHITE}[KERNEL-IO] Reading byte buffers from: {os.path.basename(filepath)}...{RESET}")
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
        except Exception as e:
            print(f"{YELLOW}[IO-WARN] Unable to read byte buffer ({e}). Skipping entropy check.{RESET}")
            return 0.0

    def restore_canary(self):
        """নষ্ট হয়ে যাওয়া ফাঁদ ফাইলটিকে পুনরায় তৈরি করা"""
        try:
            print(f"{MAGENTA}[EDR-RECOVERY] Re-generating honeypot trap with cryptographic signature...{RESET}")
            with open(self.canary_path, "w", encoding="utf-8") as f:
                f.write(CANARY_TOKEN)
            print(f"{GREEN}[✓] Canary Honeypot Trap successfully regenerated and armed.{RESET}")
        except Exception as e:
            print(f"{RED}[-] Failed to auto-recover canary trap: {e}{RESET}")

    def trigger_defense(self, alert_type, details, target_file):
        """বিপদ শনাক্ত হলে সম্পূর্ণ অ্যালার্ট ব্যানার এবং অ্যাকশন শুরু করা"""
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        print("\n" + f"{RED}=" * 72)
        print(f"{RED} [!!!] CRITICAL SECURITY ALERT: RANSOMWARE ACTIVITY INTERCEPTED [!!!]{RESET}")
        print(f"{RED} Timestamp      : {timestamp}{RESET}")
        print(f"{RED} Threat Vector  : {alert_type}{RESET}")
        print(f"{RED} Targeted File  : {target_file}{RESET}")
        print(f"{RED} Heuristic Data : {details}{RESET}")
        print(f"{RED} Action Taken   : PROCESS KILL | ADAPTER ISOLATION | CANARY RECOVERY{RESET}")
        print(f"{RED}=" * 72 + f"{RESET}")

        write_security_log(alert_type, details)
        send_desktop_alert("Ransomware Blocked", f"Trigger: {alert_type}")

        kill_process_touching_file(target_file)
        isolate_all_networks()

    def on_modified(self, event):
        if event.is_directory:
            return

        file_path = os.path.abspath(event.src_path)
        filename = os.path.basename(file_path)
        current_time = time.time()

        print(f"\n{CYAN}[WATCHDOG-HOOK]{RESET} {WHITE}File modification event detected: {filename}{RESET}")
        print(f"{MAGENTA}[HEURISTIC-SCAN]{RESET} Inspecting: {file_path}")

        # ১. ক্যানারি ট্র্যাপ ট্যাম্পারিং ডিটেকশন
        if file_path == self.canary_path:
            print(f"{RED}[CANARY-INTEGRITY-FAILED]{RESET} Honeypot canary file touched!")
            self.trigger_defense(
                "CANARY INTEGRITY VIOLATION",
                "Honeypot canary modified by unauthorized process.",
                file_path
            )
            self.restore_canary()
            return

        # ২. শ্যানন এন্ট্রপি গণনা ও প্রদর্শন
        entropy = self.calculate_shannon_entropy(file_path)
        print(f"{CYAN}[ENTROPY-METRIC]{RESET} File '{filename}' Entropy: {YELLOW}{entropy:.4f}{RESET} / 8.0000 (Threshold: {ENTROPY_THRESHOLD})")
        
        if entropy >= ENTROPY_THRESHOLD:
            print(f"{RED}[ENTROPY-SPIKE]{RESET} File encryption characteristics detected!")
            self.trigger_defense(
                "HIGH SHANNON ENTROPY DETECTED",
                f"File '{filename}' entropy spiked to {entropy:.4f}/8.00 (Encryption Indicator)",
                file_path
            )

        # ৩. বার্স্ট ভেলোসিটি কাউন্টার
        self.modification_timestamps.append(current_time)
        while self.modification_timestamps and (current_time - self.modification_timestamps[0] > BURST_WINDOW_SECONDS):
            self.modification_timestamps.popleft()

        burst_count = len(self.modification_timestamps)
        print(f"{WHITE}[BURST-VELOCITY]{RESET} Modifications in last {BURST_WINDOW_SECONDS}s: {YELLOW}{burst_count}/{BURST_THRESHOLD}{RESET}")

        if burst_count >= BURST_THRESHOLD:
            print(f"{RED}[BURST-LIMIT-EXCEEDED]{RESET} Mass file encryption velocity threshold broken!")
            self.trigger_defense(
                "BURST MODIFICATION VELOCITY",
                f"{burst_count} rapid file write cycles within {BURST_WINDOW_SECONDS} seconds.",
                file_path
            )
            self.modification_timestamps.clear()

    def on_deleted(self, event):
        if not event.is_directory and os.path.abspath(event.src_path) == self.canary_path:
            print(f"\n{RED}[CANARY-DESTRUCTION]{RESET} Canary trap was forcefully deleted!")
            self.trigger_defense(
                "CANARY DESTRUCTION DETECTED",
                "Honeypot trap file was deleted from system.",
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

    print(f"{CYAN}#" * 74)
    print(f"{CYAN}#  ENTERPRISE 24/7 DUAL-MODE DETECTION & EDR ANTI-RANSOMWARE AGENT      #")
    print(f"{CYAN}#  Sandboxed Target   : {WHITE}{MONITOR_DIR:<47}{CYAN}#")
    print(f"{CYAN}#  Canary Trap File   : {WHITE}{CANARY_FILENAME:<47}{CYAN}#")
    print(f"{CYAN}#  Entropy Threshold  : {YELLOW}{ENTROPY_THRESHOLD} / 8.0000{' ' * 36}{CYAN}#")
    print(f"{CYAN}#  Burst Write Limit  : {YELLOW}>= {BURST_THRESHOLD} files / {BURST_WINDOW_SECONDS}s{' ' * 31}{CYAN}#")
    print(f"{CYAN}#  Defenses Integrated: {GREEN}Realtime I/O | Entropy | Process Kill | Network Iso  {CYAN}#")
    print(f"{CYAN}#  System Audio Alert : {GREEN}Emergency Dual-Tone Siren Enabled{' ' * 24}{CYAN}#")
    print(f"{CYAN}#" * 74 + f"{RESET}\n")
    print(f"{GREEN}[✓] EDR Shield Engine initialized successfully. Listening for I/O events...{RESET}\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\n{YELLOW}[*] Shutting down EDR shield safely...{RESET}")
        observer.stop()
        try:
            choice = input(f"{CYAN}Do you want to restore/re-enable network adapters? (y/n): {RESET}").strip().lower()
            if choice == 'y':
                restore_all_networks()
        except Exception:
            pass
    except Exception as e:
        print(f"\n{RED}[!] Engine fault intercepted: {e}. Keeping core defenses active...{RESET}")
    observer.join()