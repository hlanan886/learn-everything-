#!/usr/bin/env python3
"""Launch Kotaemon on a free port"""
import subprocess
import sys
import os
import socket

BASE_DIR = r"d:\learn-everything-main"
KOTAEMON_DIR = os.path.join(BASE_DIR, "kotaemon")
VENV_PYTHON = os.path.join(KOTAEMON_DIR, ".venv", "Scripts", "python.exe")
CUSTOM_APP = os.path.join(BASE_DIR, "custom_app.py")

def find_free_port(start=7860, end=7900):
    for port in range(start, end + 1):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.bind(('127.0.0.1', port))
            s.close()
            return port
        except OSError:
            continue
    return start

port = find_free_port()
print(f"Using port {port}")

env = os.environ.copy()
env["GRADIO_SERVER_NAME"] = "127.0.0.1"
env["GRADIO_SERVER_PORT"] = str(port)
env["COHERE_API_KEY"] = "placeholder-key-1234567890"
env["VOYAGE_API_KEY"] = "placeholder-key-1234567890"
env["MISTRAL_API_KEY"] = "placeholder-key-1234567890"
env["GOOGLE_API_KEY"] = "placeholder-key-1234567890"
env["HF_HUB_OFFLINE"] = "1"
env["TRANSFORMERS_OFFLINE"] = "1"

proc = subprocess.Popen(
    [VENV_PYTHON, CUSTOM_APP],
    cwd=KOTAEMON_DIR,
    env=env,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
)

try:
    while True:
        line = proc.stdout.readline()
        if not line:
            break
        print(line.rstrip(), flush=True)
except KeyboardInterrupt:
    proc.terminate()
finally:
    proc.wait()
    print(f"\nExited with code: {proc.returncode}")
