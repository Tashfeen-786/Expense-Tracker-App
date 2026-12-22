"""
Convenience launcher so the project can also be started with:
    python main.py            (or: py -3.12 main.py)

It simply delegates to the real Streamlit entry point app/main.py.
"""

import subprocess
import sys
from pathlib import Path

APP_ENTRY = Path(__file__).resolve().parent / "app" / "main.py"


def main() -> None:
    if not APP_ENTRY.exists():
        print("ERROR: app/main.py not found. Run this script from the "
              "Expense-Tracker-App project root.")
        sys.exit(1)
    print("Starting Expense Tracker App at http://localhost:8501 ...")
    print("(Press Ctrl+C here to stop the server)")
    try:
        subprocess.run(
            [sys.executable, "-m", "streamlit", "run", str(APP_ENTRY)],
            check=False,
        )
    except KeyboardInterrupt:
        print("\nServer stopped.")


if __name__ == "__main__":
    main()
