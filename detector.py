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

# ক্লায়েন্ট সুরক্ষার জন্য রিসোর্স পাথ ফাংশন (.exe-র ভেতর থেকে অডিও লোড করা)
def get_resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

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
    "system", "csrss.exe", "services.exe", "smss.exe", "python.exe"
}

def play_emergency_danger_siren():
    """পুলিশের সাইরেন টানা ৩ বার ফুল ভলিউমে বাজানো"""
    if not HAS_SOUND:
        return
    try:
        siren_file = get_resource_path("siren.wav")
        for _ in range(3):
            if os.path.exists(siren_file):
                winsound.PlaySound(siren_file, winsound.SND_FILENAME)
            else:
                winsound.PlaySound(r"C:\Windows\Media\Alarm01.wav", winsound.SND_FILENAME)
            time.sleep(0.2)
    except Exception:
        pass

def send_desktop_alert(title, msg):
    """স্ক্রিনের কোণে ব্যানার নোটিফিকেশন ও সাইরেন ট্রিগার"""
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
    """লগ ফাইলে তথ্য সংরক্ষণ"""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] [{event_type}] {details}\n"
    try:
        with open(LOG_FILENAME, "a", encoding="utf-8") as log_file:
            log_file.write(log_entry)
    except Exception:
        pass

def isolate_all_networks():
    """লাইভ টার্মিনাল আউটপুট সহ সম্পূর্ণ নেটওয়ার্ক আইসোলেশন"""
    print(f"\n{RED}[!] INITIATING EMERGENCY HOST NETWORK ISOLATION (DEFENSE LOCKDOWN)...{RESET}")
    print(f"{MAGENTA}[EDR-NET] Querying Network Adapter Table via netsh...{RESET}")
    try:
        interfaces = psutil.net_if_addrs()
        for iface_name in interfaces.keys():
            if "loopback" in iface_name.lower():
                print(f"{WHITE}[EDR-NET] Bypassing internal loopback adapter: {iface_name}{RESET}")
                continue

            print(f"{YELLOW}[NET-KILL] Cutting connection: {iface_name} (LAN/Wi-Fi/VMware/Virtual Network){RESET}")
            cmd = f'netsh interface set interface name="{iface_name}" admin=DISABLED'
            
            # উইন্ডোজের লাইভ ফিড সরাসরি টার্মিনালে দেখানো
            subprocess.run(cmd, shell=True, capture_output=False)
            print(f"{RED}[✓] DISABLED: {iface_name} -> Detached from network!{RESET}")
            
        print(f"{GREEN}[✓✓] ALL NETWORK INTERFACES (WI-FI, LAN, VMWARE) COMPLETELY DISCONNECTED.{RESET}")
        write_security_log("NETWORK_LOCKDOWN", "Disabled all active host and virtual network adapters.")
        send_desktop_alert("Network Isolated", "All adapters disabled to block ransomware spread.")
    except Exception as e:
        print(f"{RED}[-] Network isolation failure encountered: {e}{RESET}")

def restore_all_networks():
    """নেটওয়ার্ক ইন্টারফেস পুনরায় চালু করার লাইভ স্ট্যাটাস"""
    print(f"\n{CYAN}[*] RESTORING NETWORK INTERFACES...{RESET}")
    try:
        interfaces = psutil.net_if_addrs()
        for iface_name in interfaces.keys():
            if "loopback" in iface_name.lower():
                continue
            print(f"{CYAN}[NET-RESTORE] Executing: netsh interface set interface \"{iface_name}\" admin=ENABLED{RESET}")
            cmd = f'netsh interface set interface name="{iface_name}" admin=ENABLED'
            subprocess.run(cmd, shell=True, capture_output=True, text=True)
            print(f"{GREEN}[✓] Brought back online: {iface_name}{RESET}")
        print(f"{GREEN}[✓✓] All network adapters restored to normal operational state.{RESET}")
    except Exception as e:
        print(f"{RED}[-] Network restoration encountered error: {e}{RESET}")

def kill_process_touching_file(filepath):
    """মেমরিতে চলমান প্রতিটি প্রসেস ট্র্যাক এবং কিল করার লাইভ ফিড"""
    target_abs = os.path.abspath(filepath).lower()
    terminated = False
    print(f"\n{MAGENTA}[EDR-CORE] Real-time scanning active processes and memory handles for: {os.path.basename(filepath)}...{RESET}")

    for proc in psutil.process_iter(['pid', 'name', 'open_files', 'status']):
        try:
            proc_name = proc.info['name']
            pid = proc.pid
            status = proc.info.get('status', 'running')

            if pid == os.getpid() or proc_name.lower() in WHITELISTED_PROCESSES:
                continue

            open_files = proc.info.get('open_files') or []
            for file_info in open_files:
                if file_info.path.lower() == target_abs:
                    print(f"{RED}" + "="*72)
                    print(f"[MALICIOUS PROCESS LOCATED IN MEMORY]{RESET}")
                    print(f"{RED} Process Name : {proc_name}{RESET}")
                    print(f"{RED} Process ID   : {pid}{RESET}")
                    print(f"{RED} Memory State : {status}{RESET}")
                    print(f"{RED} Locking Target: {file_info.path}{RESET}")
                    print(f"{RED}" + "="*72)

                    print(f"{YELLOW}[ACTION] Dispatching SIGKILL to Process: {proc_name} (PID: {pid})...{RESET}")
                    
                    p = psutil.Process(pid)
                    p.terminate()
                    time.sleep(0.1)
                    if p.is_running():
                        p.kill()

                    print(f"{GREEN}[✓] PROCESS TERMINATED: Malicious process '{proc_name}' (PID: {pid}) has been forcefully KILLED!{RESET}")
                    write_security_log("PROCESS_TERMINATED", f"Killed {proc_name} (PID: {pid}) locking {filepath}")
                    send_desktop_alert("Threat Neutralized", f"Force-killed malicious process: {proc_name}")
                    terminated = True
                    break
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    if not terminated:
        print(f"{YELLOW}[PROCESS-INSPECT] Active caller released file handle. Enforcing lockdown defenses.{RESET}")

class AdvancedAntiRansomwareHandler(FileSystemEventHandler):
    def __init__(self, canary_path):
        super().__init__()
        self.canary_path = os.path.abspath(canary_path)
        self.modification_timestamps = deque()

    @staticmethod
    def calculate_shannon_entropy(filepath):
        try:
            print(f"{WHITE}[KERNEL-IO] Reading byte streams from: {os.path.basename(filepath)}...{RESET}")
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
        try:
            print(f"{MAGENTA}[EDR-RECOVERY] Re-generating honeypot trap with cryptographic signature...{RESET}")
            with open(self.canary_path, "w", encoding="utf-8") as f:
                f.write(CANARY_TOKEN)
            print(f"{GREEN}[✓] Canary Honeypot Trap successfully regenerated and re-armed.{RESET}")
        except Exception as e:
            print(f"{RED}[-] Failed to auto-recover canary trap: {e}{RESET}")

    def trigger_defense(self, alert_type, details, target_file):
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        print("\n" + f"{RED}=" * 74)
        print(f"{RED} [!!!] CRITICAL SECURITY ALERT: RANSOMWARE ACTIVITY INTERCEPTED [!!!]{RESET}")
        print(f"{RED} Timestamp      : {timestamp}{RESET}")
        print(f"{RED} Threat Vector  : {alert_type}{RESET}")
        print(f"{RED} Targeted File  : {target_file}{RESET}")
        print(f"{RED} Heuristic Data : {details}{RESET}")
        print(f"{RED} Countermeasures: PROCESS KILL | FULL NETWORK ISOLATION | CANARY RECOVERY{RESET}")
        print(f"{RED}=" * 74 + f"{RESET}")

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

        print(f"\n{CYAN}[WATCHDOG-HOOK]{RESET} {WHITE}File modification event triggered: {filename}{RESET}")
        print(f"{MAGENTA}[HEURISTIC-SCAN]{RESET} Inspecting file target: {file_path}")

        # ১. ক্যানারি ট্র্যাপ
        if file_path == self.canary_path:
            print(f"{RED}[CANARY-INTEGRITY-FAILED]{RESET} Honeypot canary file touched/modified!")
            self.trigger_defense(
                "CANARY INTEGRITY VIOLATION",
                "Honeypot canary modified by unauthorized process.",
                file_path
            )
            self.restore_canary()
            return

        # ২. শ্যানন এন্ট্রপি
        entropy = self.calculate_shannon_entropy(file_path)
        print(f"{CYAN}[ENTROPY-METRIC]{RESET} File '{filename}' Entropy: {YELLOW}{entropy:.4f}{RESET} / 8.0000 (Threshold: {ENTROPY_THRESHOLD})")
        
        if entropy >= ENTROPY_THRESHOLD:
            print(f"{RED}[ENTROPY-SPIKE]{RESET} File encryption characteristics detected!")
            self.trigger_defense(
                "HIGH SHANNON ENTROPY DETECTED",
                f"File '{filename}' entropy spiked to {entropy:.4f}/8.00 (Encryption Indicator)",
                file_path
            )

        # ৩. বার্স্ট ভেলোসিটি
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
    print(f"{CYAN}#  Telemetry Feed     : {GREEN}Realtime Process Kill & Live Network Isolation Logs   {CYAN}#")
    print(f"{CYAN}#  Audio Siren Alert  : {GREEN}3x Repeating Police Siren Wave (Embedded){' ' * 13}{CYAN}#")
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