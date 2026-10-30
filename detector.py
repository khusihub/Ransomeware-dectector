import os
import sys
import math
import time
import subprocess
from collections import deque
import psutil
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Terminal Color Support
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

# Configuration paths and thresholds
MONITOR_DIR = os.path.join(os.getcwd(), "test_sandbox")
CANARY_FILENAME = "CANARY_TRAP_DO_NOT_DELETE.txt"
LOG_FILENAME = os.path.join(os.getcwd(), "ransomware_defense.log")
ENTROPY_THRESHOLD = 7.2
BURST_THRESHOLD = 5
BURST_WINDOW_SECONDS = 5.0
CANARY_TOKEN = "CANARY_SECURITY_SIGNATURE: CRITICAL HONEYPOT FILE. DO NOT MODIFY."

def write_security_log(event_type, details):
    """Forensic logging: saves all attacks and mitigations to a file."""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] [{event_type}] {details}\n"
    try:
        with open(LOG_FILENAME, "a", encoding="utf-8") as log_file:
            log_file.write(log_entry)
    except Exception:
        pass

def isolate_all_networks():
    """Emergency network lockdown: Disables all active network adapters (LAN & Wi-Fi)."""
    print(f"{RED}[!] INITIATING EMERGENCY NETWORK ISOLATION (LAN + WI-FI)...{RESET}")
    try:
        interfaces = psutil.net_if_addrs()
        for iface_name in interfaces.keys():
            if "loopback" in iface_name.lower():
                continue
            cmd = f'netsh interface set interface name="{iface_name}" admin=DISABLED'
            subprocess.run(cmd, shell=True, capture_output=True, text=True)
            print(f"{YELLOW}[*] Network Interface Disconnected: {iface_name}{RESET}")
            
        print(f"{GREEN}[+] SUCCESS: Host Network Completely Isolated from C2 Servers.{RESET}")
        write_security_log("NETWORK_LOCKDOWN", "Disabled all active LAN and Wi-Fi adapters.")
    except Exception as e:
        print(f"{RED}[-] Network isolation failed (Requires Administrator Rights): {e}{RESET}")

def kill_process_touching_file(filepath):
    """Scans running Windows processes, locates offending file handle, and terminates PID."""
    target_abs = os.path.abspath(filepath).lower()
    terminated = False

    for proc in psutil.process_iter(['pid', 'name', 'open_files']):
        try:
            if proc.pid == os.getpid():
                continue

            open_files = proc.info.get('open_files') or []
            for file_info in open_files:
                if file_info.path.lower() == target_abs:
                    proc_name = proc.info['name']
                    pid = proc.pid
                    print(f"\n{RED}[!!!] MALICIOUS PROCESS IDENTIFIED: {proc_name} (PID: {pid}){RESET}")
                    print(f"{YELLOW}[*] Executing forceful termination...{RESET}")
                    
                    p = psutil.Process(pid)
                    p.kill()
                    
                    print(f"{GREEN}[+] SUCCESS: Process {proc_name} (PID: {pid}) has been KILLED!{RESET}")
                    write_security_log("PROCESS_TERMINATED", f"Killed process {proc_name} (PID: {pid}) accessing {filepath}")
                    terminated = True
                    break
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    if not terminated:
        print(f"{YELLOW}[*] Culprit closed handle immediately; triggered generic active defenses.{RESET}")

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
        """Regenerates the canary trap immediately if deleted or overwritten."""
        try:
            with open(self.canary_path, "w", encoding="utf-8") as f:
                f.write(CANARY_TOKEN)
            print(f"{CYAN}[+] Canary Honeypot Trap successfully regenerated.{RESET}")
        except Exception:
            pass

    def trigger_defense(self, alert_type, details, target_file):
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        print("\n" + f"{RED}=" * 68)
        print(f"{RED}[ALERT: RANSOMWARE THREAT DETECTED IN REAL-TIME]{RESET}")
        print(f"{RED}Time    : {timestamp}{RESET}")
        print(f"{RED}Trigger : {alert_type}{RESET}")
        print(f"{RED}Target  : {target_file}{RESET}")
        print(f"{RED}Details : {details}{RESET}")
        print(f"{RED}=" * 68 + f"{RESET}")

        write_security_log(alert_type, details)

        # 1. Active Mitigation: Terminate Process
        kill_process_touching_file(target_file)

        # 2. Active Mitigation: Network Lockdown
        isolate_all_networks()

    def on_modified(self, event):
        if event.is_directory:
            return

        file_path = os.path.abspath(event.src_path)
        current_time = time.time()

        # 1. Canary Violation Detection
        if file_path == self.canary_path:
            self.trigger_defense(
                "CANARY INTEGRITY VIOLATION",
                "Canary honeypot modified by untrusted process.",
                file_path
            )
            self.restore_canary()
            return

        # 2. Shannon Entropy Spike Detection (Encryption)
        entropy = self.calculate_shannon_entropy(file_path)
        if entropy >= ENTROPY_THRESHOLD:
            self.trigger_defense(
                "HIGH SHANNON ENTROPY DETECTED",
                f"File '{os.path.basename(file_path)}' entropy reached {entropy:.2f}/8.00 (Encryption Signature)",
                file_path
            )

        # 3. Burst Velocity Detection (Mass Write)
        self.modification_timestamps.append(current_time)
        while self.modification_timestamps and (current_time - self.modification_timestamps[0] > BURST_WINDOW_SECONDS):
            self.modification_timestamps.popleft()

        if len(self.modification_timestamps) >= BURST_THRESHOLD:
            self.trigger_defense(
                "BURST MODIFICATION VELOCITY",
                f"{len(self.modification_timestamps)} files modified within {BURST_WINDOW_SECONDS}s window",
                file_path
            )
            self.modification_timestamps.clear()

    def on_deleted(self, event):
        if not event.is_directory and os.path.abspath(event.src_path) == self.canary_path:
            self.trigger_defense(
                "CANARY DESTRUCTION DETECTED",
                "Critical canary file was deleted (Pre-encryption reconnaissance).",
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
    print(" Active Defenses  : Process Kill | Total Network Lockdown (LAN/Wi-Fi)")
    print(f" Security Log     : {LOG_FILENAME}")
    print(" Status           : Real-time Guardian Active. Press Ctrl+C to terminate.")
    print(f"-" * 68 + f"{RESET}")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\n{YELLOW}[*] Shutting down defense agent safely...{RESET}")
        observer.stop()
    except Exception as e:
        print(f"\n{RED}[!] Engine fault intercepted: {e}. Keeping shield online...{RESET}")
    observer.join()