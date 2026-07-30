#!/usr/bin/env python
"""后端启动脚本 - 解决导入路径问题"""
import sys
from pathlib import Path

# 关键：确保 project 根目录在 sys.path 的最前面
root = Path(__file__).parent.parent  # /d/learn-everything-main
if str(root) not in sys.path:
    sys.path.insert(0, str(root))

# 现在从 project 根目录绝对导入 backend.app
import backend.app

# app 实例就在 backend.app 中
app = backend.app.app

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=True)
