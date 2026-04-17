"""
Gamma Squeeze Radar - 桌面版启动器
====================================
把 Streamlit 应用包装成一个原生桌面窗口 (pywebview).
双击 GammaRadar.vbs 或 GammaRadar.bat 即可启动, 无终端黑框.
"""
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import webview

APP_DIR = Path(__file__).parent.resolve()
APP_FILE = APP_DIR / "app.py"
PORT = 8765  # 换个端口避免和已有 streamlit 冲突


def wait_for_server(host: str, port: int, timeout: float = 60.0) -> bool:
    """等待 Streamlit 服务端口开放"""
    start = time.time()
    while time.time() - start < timeout:
        try:
            with socket.create_connection((host, port), timeout=1):
                return True
        except OSError:
            time.sleep(0.3)
    return False


def start_streamlit() -> subprocess.Popen:
    """后台启动 Streamlit 服务"""
    # Windows 上用 CREATE_NO_WINDOW 隐藏黑框
    creationflags = 0
    if sys.platform == "win32":
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    env = os.environ.copy()
    env["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"
    env["STREAMLIT_SERVER_HEADLESS"] = "true"
    env["STREAMLIT_GLOBAL_SUPPRESS_DEPRECATION_WARNINGS"] = "true"

    cmd = [
        sys.executable, "-m", "streamlit", "run", str(APP_FILE),
        "--server.port", str(PORT),
        "--server.headless", "true",
        "--browser.gatherUsageStats", "false",
        "--server.fileWatcherType", "none",
    ]
    return subprocess.Popen(
        cmd, cwd=str(APP_DIR), env=env,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=creationflags,
    )


def main():
    if not APP_FILE.exists():
        _show_error(f"找不到 app.py\n期望路径: {APP_FILE}")
        return

    # 启动 Streamlit
    proc = start_streamlit()

    # 等服务启动
    url = f"http://localhost:{PORT}"
    if not wait_for_server("127.0.0.1", PORT, timeout=90):
        proc.terminate()
        _show_error("Streamlit 启动超时, 请检查依赖是否装好")
        return

    # 打开原生桌面窗口
    window = webview.create_window(
        title="📈 Gamma Squeeze Radar",
        url=url,
        width=1400,
        height=900,
        min_size=(1000, 700),
        resizable=True,
        text_select=True,
    )

    # 窗口关闭时清理 Streamlit 进程
    def on_closed():
        try:
            proc.terminate()
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass

    window.events.closed += on_closed

    try:
        webview.start(debug=False)
    finally:
        on_closed()


def _show_error(msg: str):
    """弹窗显示错误 (无 Streamlit 时也能用)"""
    try:
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, msg, "Gamma Squeeze Radar", 0x10)
        else:
            print(f"[ERROR] {msg}", file=sys.stderr)
    except Exception:
        print(f"[ERROR] {msg}", file=sys.stderr)


if __name__ == "__main__":
    main()
