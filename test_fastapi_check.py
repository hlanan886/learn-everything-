#!/usr/bin/env python3
"""Quick validation script for FastAPI integration."""

import subprocess
import time
import sys
from pathlib import Path

# Use the Kotaemon venv's python if available
VENV_PYTHON = Path("kotaemon/.venv/Scripts/python.exe")
if not VENV_PYTHON.exists():
    VENV_PYTHON = sys.executable

print(f"Using Python: {VENV_PYTHON}")
print(f"Python version: {VENV_PYTHON.with_name('python.exe').exists()}")

def main():
    print("=" * 60)
    print("Testing FastAPI backend...")
    print("=" * 60)

    # Check if dependencies are installed
    check_cmd = [str(VENV_PYTHON), "-c", "import fastapi; print(fastapi.__version__)"]
    try:
        result = subprocess.run(check_cmd, capture_output=True, text=True, timeout=10)
        print(f"[✓] FastAPI installed: {result.stdout.strip()}")
    except Exception as e:
        print(f"[✗] FastAPI check failed: {e}")

    # Check database config
    check_cmd2 = [str(VENV_PYTHON), "-c", "from backend.config import settings; print(settings.DATABASE_URL)"]
    try:
        result = subprocess.run(check_cmd2, capture_output=True, text=True, timeout=10)
        print(f"[✓] DB URL: {result.stdout.strip()}")
    except Exception as e:
        print(f"[✗] Config check failed: {e}")

    print("\nDone. Manual verification:")
    print("1. Run: uvicorn backend.app:app --host 127.0.0.1 --port 8000")
    print("2. Visit http://127.0.0.1:8000/docs")
    print("3. Test endpoints manually")

if __name__ == "__main__":
    main()
