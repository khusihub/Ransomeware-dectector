import os
import time

TARGET_DIR = os.path.join(os.getcwd(), "test_sandbox")
CANARY_FILE = os.path.join(TARGET_DIR, "CANARY_TRAP_DO_NOT_DELETE.txt")

def run_simulation():
    print("[+] Starting simulation in 3 seconds...")
    time.sleep(3)

    print("\n[+] Test 1: Writing high-entropy pseudo-random encrypted payload...")
    encrypted_dummy_path = os.path.join(TARGET_DIR, "report.pdf.locked")
    with open(encrypted_dummy_path, "wb") as f:
        f.write(os.urandom(1024 * 32))
    time.sleep(2)

    print("\n[+] Test 2: Simulating rapid file write burst...")
    for i in range(6):
        with open(os.path.join(TARGET_DIR, f"document_{i}.txt"), "w") as f:
            f.write(f"Sample data modified at {time.time()}")
        time.sleep(0.1)
    time.sleep(2)

    print("\n[+] Test 3: Simulating tampering of the canary trap...")
    if os.path.exists(CANARY_FILE):
        with open(CANARY_FILE, "a") as f:
            f.write("\nTAMPERED_BY_MALWARE")
    time.sleep(1)

    print("\n[+] Simulation complete. Check the detector terminal window!")

if __name__ == "__main__":
    run_simulation()