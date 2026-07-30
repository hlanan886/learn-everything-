#!/usr/bin/env python3
"""后端启动脚本 - 正确设置 Python 包路径"""

import sys
import os

# 将 project root 添加到路径，使 backend 成为可导入的包
project_root = os.path.dirname(os.path.abspath(__file__))  # d:\learn-everything-main\backend
sys.path.insert(0, project_root)  # 这样 'from .api' 才能工作

# 同时也添加父目录到路径，让 absolute imports 可行
parent_dir = os.path.dirname(project_root)
sys.path.insert(0, parent_dir)

print(f"Python path setup:")
print(f"  Project root: {project_root}")
print(f"  Parent dir: {parent_dir}")
print(f"  sys.path[0:3]: {sys.path[:3]}")

if __name__ == "__main__":
    import subprocess
    result = subprocess.run([
        "uvicorn",
        "app:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--reload"
    ], cwd=project_root)
    sys.exit(result.returncode)
