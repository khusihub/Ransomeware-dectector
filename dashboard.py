import streamlit as st
import os
import glob
from datetime import datetime

st.set_page_config(page_title="Ransomware Detection Engine", layout="wide")

st.title("Automated Ransomware Detection & Process Isolation Engine")
st.success("System Active - Vault Protected")

VAULT_DIR = "test_vault"
CANARY_DIR = "canaries"
LOG_FILE = os.path.join("logs", "alerts.log")

col1, col2, col3, col4 = st.columns(4)

vault_files = len(glob.glob(os.path.join(VAULT_DIR, "*"))) if os.path.exists(VAULT_DIR) else 0
canary_files = len(glob.glob(os.path.join(CANARY_DIR, "*"))) if os.path.exists(CANARY_DIR) else 0
alert_count = 0
if os.path.exists(LOG_FILE):
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        alert_count = len(f.readlines())

col1.metric("Files in /test_vault", vault_files)
col2.metric("Active Canary Traps", canary_files)
col3.metric("Entropy Threshold", "≥ 7.5")
col4.metric("Alerts Logged", alert_count)

st.divider()
st.subheader("Active Detection Parameters")
st.write("- **Canary / Honey-Files:** Instant alert on any modification inside `/canaries`")
st.write("- **Shannon Entropy Analysis:** Flags high-entropy encrypted blocks (`H ≥ 7.5`)")
st.write("- **Event Velocity Tracking:** Flags `20+` file modifications within `3 seconds`")
st.write("- **Automated Isolation:** Terminates offending PID via `psutil.Process(pid).kill()`")

st.divider()
st.subheader("Real-Time Security & Process Isolation Logs")
if os.path.exists(LOG_FILE):
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        logs = f.read()
    st.text_area("Event Logs", logs if logs else "No threats detected yet.", height=250)
else:
    st.info("Waiting for security events... (logs/alerts.log will appear here)")

if st.button("Refresh Dashboard"):
    st.rerun()

st.caption(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")