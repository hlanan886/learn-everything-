"""启动学习 Agent FastAPI + Next.js 双服务。

用法:
    python launch_fastapi_nextjs.py  (在后台同时启动两个服务)

或手动分别启动:
    1. uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload
    2. cd frontend && npm start

然后访问:
    - API Docs: http://127.0.0.1:8000/docs
    - Frontend: http://localhost:3000/review
"""

import subprocess
import sys
import time
import os
from pathlib import Path

def wait_for_port(host: str, port: int, timeout: int = 30) -> bool:
    """等待端口可用."""
    import socket
    end = time.time() + timeout
    while time.time() < end:
        try:
            sock = socket.create_connection((host, port), timeout=2)
            sock.close()
            return True
        except OSError:
            time.sleep(1)
    return False

def main():
    base_dir = Path(__file__).parent.parent.resolve()
    os.chdir(str(base_dir))

    print("=" * 60)
    print("🚀 启动学习 Agent FastAPI + Next.js")
    print(f"工作目录: {base_dir}")
    print("=" * 60)

    # 1. 启动 FastAPI (后台)
    print("\n[1/2] 启动 FastAPI 后端 (端口 8000)...")
    fastapi_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.app:app",
         "--host", "127.0.0.1", "--port", "8000", "--reload"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    # 打印 FastAPI 日志到终端
    def read_output(proc):
        for line in proc.stdout:
            print(line.rstrip())

    threading.Thread(target=read_output, args=(fastapi_proc,), daemon=True).start()

    # 等待 FastAPI 启动
    time.sleep(5)
    if not wait_for_port("127.0.0.1", 8000):
        print("⚠️ FastAPI 未能在 5 秒内启动，请检查错误输出...")
        fastapi_proc.terminate()
        return False

    print("   ✓ FastAPI 已就绪")

    # 2. 启动 Next.js (前台)
    print("\n[2/2] 启动 Next.js 前端 (端口 3000)...")
    frontend_dir = base_dir / "frontend"
    if not frontend_dir.exists():
        print(f"❌ 找不到 frontend 目录: {frontend_dir}")
        fastapi_proc.terminate()
        return False

    nextjs_proc = subprocess.Popen(
        ["npm", "run", "dev"],  # Use npm to run Next.js dev server
        cwd=str(frontend_dir),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    # 等待 Next.js 准备好
    time.sleep(10)
    if not wait_for_port("127.0.0.1", 3000):
        print("⚠️ Next.js 可能还未准备好...")

    print("   ✓ Next.js 正在运行 (查看终端输出)")
    print("\n打开浏览器访问:")
    print("  ➤ API 文档: http://127.0.0.1:8000/docs")
    print("  ➤ 复习页面: http://localhost:3000/review")
    print("\n按 Ctrl+C 停止所有服务")

    try:
        # 保持主进程存活，监听两个子进程
        fastapi_proc.wait()
    except KeyboardInterrupt:
        print("\n⛔ 收到中断信号，正在关闭服务...")
        fastapi_proc.terminate()
        nextjs_proc.terminate()
        nextjs_proc.wait(timeout=5)

    return True

if __name__ == "__main__":
    import threading
    success = main()
    sys.exit(0 if success else 1)
