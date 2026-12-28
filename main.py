"""TradeX - MNQ-ORB-VWAP Trading Platform.

Command-line interface and GUI for MNQ strategy backtesting.
"""

import sys

def main():
    """Main entry point."""
    if len(sys.argv) == 1 or (len(sys.argv) > 1 and sys.argv[1] in ["gui", "dashboard"]):
        print("📊 MNQ-ORB-VWAP Trading Platform")
        print("=" * 50)
        print("CLI: Use 'mnq_orb' module for command-line tools")
        print("GUI:  Run 'streamlit run gui/app.py'")
        print("")
        print("To start GUI dashboard:")
        print("  streamlit run gui/app.py --server.address 127.0.0.1 --server.port 8501")
    else:
        # Run passed command
        cmd = sys.argv[1]
        if len(sys.argv) > 2:
            cmd += " " + " ".join(sys.argv[2:])
        __import__("subprocess").run(cmd.split())

if __name__ == "__main__":
    main()
