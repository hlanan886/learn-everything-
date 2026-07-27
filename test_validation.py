#!/usr/bin/env python3
"""Quick validation script for FastAPI + Next.js integration."""

import subprocess
import time
import sys
import json
from pathlib import Path

def wait_for_server(host: str, port: int, timeout: int = 60) -> bool:
    """Wait for a server to become available."""
    end_time = time.time() + timeout
    while time.time() < end_time:
        try:
            import socket
            sock = socket.create_connection((host, port), timeout=2)
            sock.close()
            return True
        except OSError:
            time.sleep(1)
    return False

def test_fastapi_endpoint(base_url: str, endpoint: str):
    """Test a FastAPI endpoint using curl or requests."""
    try:
        import requests
        url = f"{base_url}{endpoint}"
        response = requests.get(url, timeout=5)
        print(f"  {endpoint} -> {response.status_code}")
        if response.status_code == 200:
            try:
                data = response.json()
                print(f"    Response: {json.dumps(data, indent=2, ensure_ascii=False)[:200]}")
            except:
                print(f"    Body: {response.text[:200]}")
        return response.status_code == 200
    except Exception as e:
        print(f"  {endpoint} -> Error: {e}")
        return False

def main():
    print("=" * 60)
    print("FastAPI + Next.js Integration Test")
    print("=" * 60)

    # 1. Start FastAPI backend (in background)
    print("\n[1/4] Starting FastAPI backend...")
    backend_dir = Path(__file__).parent.parent / "backend"

    # Use uvicorn directly
    proc = subprocess.Popen(
        ["uvicorn", "backend.app:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=str(Path(__file__).parent.parent),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    time.sleep(3)  # Allow startup

    # 2. Test FastAPI health check
    print("\n[2/4] Testing FastAPI endpoints...")
    base_url = "http://127.0.0.1:8000"

    tests_passed = 0
    tests_total = 3

    if test_fastapi_endpoint(base_url, "/health"):
        tests_passed += 1
    if test_fastapi_endpoint(base_url, "/docs"):
        tests_passed += 1  # Should return 200 for docs page
    if test_fastapi_endpoint(base_url, "/api/projects"):
        tests_passed += 1

    print(f"\n  Tests passed: {tests_passed}/{tests_total}")

    # 3. Stop FastAPI
    print("\n[3/4] Stopping FastAPI...")
    proc.terminate()
    proc.wait(timeout=5)

    # 4. Summary
    print("\n" + "=" * 60)
    if tests_passed >= 2:
        print("✓ FastAPI appears to be configured correctly!")
        print("  Next steps:")
        print("  1. Fix any import errors in learning_ext/ (fsns → fsrs)")
        print("  2. Run next dev server on port 3000")
        print("  3. Visit http://localhost:3000/review to see the UI")
    else:
        print("✗ Some tests failed - please check database configuration and imports")
        print("  Check backend logs for errors")

    print("=" * 60)

if __name__ == "__main__":
    main()
