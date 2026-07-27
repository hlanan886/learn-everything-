#!/usr/bin/env python3
"""
自动化测试/部署运行器 - 带超时监控和自动清理功能
针对 VSCode Python 环境设计，防止无响应中止问题
"""

import subprocess, signal, sys, time, os, threading
from typing import Optional, Callable
from functools import wraps


# ========================
# 全局配置 (可修改)
# ========================
MAX_TEST_TIME = 600          # 最大运行时间（秒）= 10分钟
TIMEOUT_CHECK_INTERVAL = 90  # 每90秒检查一次是否超时
MAX_RETRIES = 2              # 最多重试次数
HEARTBEAT_LOG_INTERVAL = 60  # 心跳日志间隔（秒）


# ========================
# 信号处理：优雅中断
# ========================
class GracefulShutdown:
    """捕获中断信号并执行清理工作"""

    def __init__(self):
        self.cleanup_callback: Optional[Callable[[], None]] = None
        self.shut_down = False
        self._register_signals()

    def _register_signals(self):
        """注册信号处理函数"""
        signal.signal(signal.SIGINT, self._handle_signal)   # Ctrl+C
        signal.signal(signal.SIGTERM, self._handle_signal)  # 系统终止
        if hasattr(signal, "SIGBREAK"):  # Windows 特有
            signal.signal(signal.SIGBREAK, self._handle_signal)

    def _handle_signal(self, signum, frame):
        if not self.shut_down:
            self.shut_down = True
            print(f"\n⚠️ 收到信号 {signum}，正在清理...")
            if self.cleanup_callback:
                self.cleanup_callback()
            sys.exit(0)

    def set_cleanup(self, callback: Callable[[], None]):
        """设置清理回调函数"""
        self.cleanup_callback = callback


# ========================
# 超时监控器
# ========================
class TimeoutMonitor:
    """后台线程监控运行时间，防止无响应的脚本无限期运行"""

    def __init__(self, max_time: int = MAX_TEST_TIME, check_interval: int = TIMEOUT_CHECK_INTERVAL):
        self.max_time = max_time
        self.check_interval = check_interval
        self.start_time = time.time()
        self.triggered = False
        self.lock = threading.Lock()

    def check(self) -> bool:
        """检查是否超时 - 返回True表示需要警告或停止"""
        elapsed = time.time() - self.start_time
        with self.lock:
            if elapsed >= self.max_time and not self.triggered:
                self.triggered = True
                print(f"\n🛑 ⏰ 达到最大运行时间 ({self.max_time}s)!")
                print(f"   📊 已运行: {elapsed:.1f}s")
                return True
        return False

    def monitor_loop(self, should_stop: Callable[[], bool] = lambda: False):
        """后台监控循环"""
        def monitor():
            while not should_stop():
                if self.check():
                    break
                time.sleep(self.check_interval)

        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()
        return thread

    def reset(self):
        """重置监控计时器"""
        with self.lock:
            self.start_time = time.time()
            self.triggered = False


# ========================
# 带心跳记录的装饰器
# ========================
def with_heartbeat(
    monitor: TimeoutMonitor,
    log_interval: int = HEARTBEAT_LOG_INTERVAL
):
    """添加心跳日志记录，告诉用户程序还在运行"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_log_time = time.time()
            result = func(*args, **kwargs)
            elapsed = time.time() - wrapper.start_time
            print(f"\n✅ 完成! (耗时: {elapsed:.1f}s)")
            return result
        wrapper.start_time = time.time()

        def wrapper_with_heartbeat(*args, **kwargs):
            monitor.reset()
            result = wrapper(*args, **kwargs)
            # 确保最终检查
            monitor.check()
            return result
        return wrapper_with_heartbeat
    return decorator


# ========================
# 自动重试装饰器
# ========================
def with_retry(
    max_retries: int = MAX_RETRIES,
    delay: float = 5.0,
    exceptions: tuple = (subprocess.TimeoutExpired,)
):
    """失败时自动重试"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    if attempt == max_retries:
                        print(f"\n❗ 所有 {max_retries + 1} 次尝试均失败!")
                        raise
                    print(f"   ⏳ 第 {attempt+1}/{max_retries+1} 次尝试失败: {e}")
                    if attempt < max_retries:
                        print(f"   🔄 {delay}秒后重试...")
                        time.sleep(delay)
        return wrapper
    return decorator


# ========================
# 主执行函数
# ========================
@with_heartbeat(monitor=TimeoutMonitor())
@with_retry(max_retries=MAX_RETRIES)
def run_automation(
    command: list[str],
    cwd: Optional[str] = None,
    timeout: Optional[int] = None,
    env: Optional[dict] = None,
    capture_output: bool = True,
    text_mode: bool = True
) -> subprocess.CompletedProcess:
    """
    安全地运行外部命令

    Args:
        command: 要执行的命令列表 (如 ['pytest', 'tests/'])
        cwd: 工作目录
        timeout: 额外超时(秒), None使用全局配置
        env: 环境变量
        capture_output: 捕获 stdout/stderr
        text_mode: 文本模式输出

    Returns:
        subprocess.CompletedProcess 对象
    """
    print(f"\n{'='*60}")
    print(f"🚀 开始执行: {' '.join(command)}")
    print(f"{'='*60}")

    full_env = os.environ.copy()
    if env:
        full_env.update(env)

    try:
        result = subprocess.run(
            command,
            capture_output=capture_output,
            text=text_mode,
            timeout=timeout,
            cwd=cwd,
            env=full_env
        )
        print(f"✓ 返回码: {result.returncode}")
        if result.stdout:
            print(f"--- 标准输出 (前1000字符) ---")
            print(result.stdout[:1000] + ("..." if len(result.stdout) > 1000 else ""))
        if result.stderr and capture_output:
            print(f"--- 错误输出 (前500字符) ---")
            print(result.stderr[:500] + ("..." if len(result.stderr) > 500 else ""))
        return result
    except subprocess.TimeoutExpired as e:
        error_msg = f"❌ 命令超时! 命令: {' '.join(command)}"
        if e.stdout:
            error_msg += f"\n部分输出: {e.stdout[:500]}"
        if e.stderr:
            error_msg += f"\n错误信息: {e.stderr[:500]}"
        print(error_msg)
        raise
    except FileNotFoundError as e:
        print(f"❌ 找不到命令: {command[0]}")
        print(f"   请确保它已安装并在 PATH 中")
        raise
    except Exception as e:
        print(f"❌ 执行命令时出错: {type(e).__name__}: {e}")
        raise


# ========================
# 专用快捷方式
# ========================
def run_pytest(
    target: str = "tests/",
    extra_args: Optional[list] = None,
    max_time: int = MAX_TEST_TIME
) -> subprocess.CompletedProcess:
    """专门用于运行 pytest 的快捷方式"""
    command = ["pytest", target]
    if extra_args:
        command.extend(extra_args)
    monitor = TimeoutMonitor(max_time)
    return run_automation(command, cwd=os.getcwd())


def run_deployment_script(script_name: str = "deploy.py") -> subprocess.CompletedProcess:
    """运行部署脚本"""
    command = ["python", script_name]
    return run_automation(command, cwd=os.getcwd())


# ========================
# 主入口
# ========================
if __name__ == "__main__":
    shutdown_handler = GracefulShutdown()
    monitor = TimeoutMonitor(MAX_TEST_TIME, TIMEOUT_CHECK_INTERVAL)
    shutdown_handler.set_cleanup(lambda: print("🧹 清理工作..."))

    print("\n" + "="*60)
    print("🤖 Python 自动化运行器 - 启动")
    print(f"最大时间: {MAX_TEST_TIME}s | 重试次数: {MAX_RETRIES}")
    print("="*60 + "\n")

    try:
        # 示例 1: 运行测试 (取消注释以使用)
        # result = run_pytest(target="tests/", extra_args=["-v"])
        #
        # 示例 2: 运行自定义命令 (取消注释以使用)
        # result = run_automation(["pip", "install", "-r", "requirements.txt"])
        #
        # 默认: 显示帮助
        print("\n💡 使用说明:")
        print("  1. 编辑此文件，配置 MAX_TEST_TIME 等参数")
        print("  2. 在 main() 块中选择要运行的命令")
        print("  3. 或直接调用 run_pytest() / run_automation()")
        print(f"\n   例如: run_pytest('tests/', ['-v'])")

    except KeyboardInterrupt:
        print("\n🛑 用户中断")
        sys.exit(1)
    except SystemExit:
        raise
    except Exception as e:
        print(f"\n❌ 严重错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)