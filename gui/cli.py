"""TradeX GUI CLI Entry Point."""

import subprocess
import sys

def main():
    """Launch the Streamlit dashboard."""
    cmd = [
        sys.executable,
        "-m", "streamlit",
        "run",
        "gui/app.py",
        "--server.address", "127.0.0.1",
        "--server.port", "8501"
    ]
    
    try:
        subprocess.run(cmd, check=True)
    except Exception:
        print("Failed to start dashboard. Open GUI manually:")
        print("  streamlit run gui/app.py --server.address 127.0.0.1 --server.port 8501")

if __name__ == "__main__":
    main()
