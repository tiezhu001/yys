# This Python file uses the following encoding: utf-8
"""
OAS 一体化桌面端入口：
- 自动拉起内置 FastAPI + WebSocket 服务与 OCR RPC 服务
- 使用 Windows 原生 WebView2 (pywebview) 展示新版 Web GUI
- 提供系统托盘、单实例互斥、端口冲突自动回退以及退出时子进程全量回收
"""
import argparse
import asyncio
import atexit
import ctypes
import multiprocessing
import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path
from typing import Optional

APP_TITLE = "OAS - 阴阳师自动化助手"
MUTEX_NAME = "Local\\OAS_Desktop_App_SingleInstance_v1"
RUNTIME_PORT_FILE = Path("log") / ".desktop_runtime_url"


def _configure_timezone() -> None:
    if hasattr(time, "tzset"):
        os.environ["TZ"] = "Asia/Shanghai"
        time.tzset()
    else:
        os.environ["TZ"] = "CST-8"
        for dll in ("ucrtbase", "msvcrt"):
            try:
                ctypes.CDLL(dll)._tzset()
                break
            except (OSError, AttributeError):
                continue


def _is_port_available(host: str, port: int) -> bool:
    check_host = "127.0.0.1" if host in ("0.0.0.0", "::", "") else host
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((check_host, port))
            return True
        except OSError:
            return False


def _pick_port(host: str, preferred_port: int) -> int:
    for candidate in range(preferred_port, preferred_port + 25):
        if _is_port_available(host, candidate):
            return candidate
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_server_ready(base_url: str, timeout: float = 20.0) -> bool:
    deadline = time.monotonic() + timeout
    test_url = f"{base_url}/test"
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(test_url, timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.15)
    return False


def _acquire_single_instance_mutex():
    """Windows 单实例互斥锁；若已有实例运行返回 (None, True)。"""
    if not sys.platform.startswith("win"):
        return None, False
    kernel32 = ctypes.windll.kernel32
    mutex = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    ERROR_ALREADY_EXISTS = 183
    already_exists = kernel32.GetLastError() == ERROR_ALREADY_EXISTS
    return mutex, already_exists


def _notify_existing_instance(work_dir: Path) -> bool:
    url_file = work_dir / RUNTIME_PORT_FILE
    if url_file.exists():
        try:
            base_url = url_file.read_text(encoding="utf-8").strip()
            if base_url:
                req = urllib.request.Request(f"{base_url}/home/focus_window", method="POST")
                with urllib.request.urlopen(req, timeout=2.0):
                    return True
        except Exception:
            pass
    if sys.platform.startswith("win"):
        try:
            user32 = ctypes.windll.user32
            hwnd = user32.FindWindowW(None, APP_TITLE)
            if hwnd:
                SW_RESTORE = 9
                user32.ShowWindow(hwnd, SW_RESTORE)
                user32.SetForegroundWindow(hwnd)
                return True
        except Exception:
            pass
    return False


def _find_icon_path(work_dir: Path) -> Optional[Path]:
    for rel in (
        Path("deploy") / "launcher" / "logo.ico",
        Path("module") / "gui" / "res" / "icon.ico",
    ):
        p = work_dir / rel
        if p.exists():
            return p
    return None


class DesktopAppController:
    def __init__(self, host: str, port: int, no_tray: bool = False, open_browser: bool = False):
        self.host = host
        self.port = port
        self.no_tray = no_tray
        self.open_browser = open_browser
        self.base_url = f"http://127.0.0.1:{port}"
        self.uvicorn_server = None
        self.server_thread: Optional[threading.Thread] = None
        self.window = None
        self.tray_icon = None
        self._quitting = False
        self._shutdown_lock = threading.Lock()
        self._cleaned_up = False

    def start_backend(self) -> None:
        import uvicorn
        from module.logger import logger
        from module.ocr.rpc import ensure_ocr_server_started
        from module.server.app import fastapi_app

        ensure_ocr_server_started()
        app_instance = fastapi_app()

        @app_instance.post("/home/focus_window", include_in_schema=False)
        async def _focus_window():
            self.show_window()
            return {"success": True}

        @app_instance.post("/home/quit_desktop", include_in_schema=False)
        async def _quit_desktop():
            threading.Thread(target=self.quit_app, daemon=True).start()
            return {"success": True}

        config = uvicorn.Config(
            app_instance,
            host=self.host,
            port=self.port,
            log_level="warning",
        )
        self.uvicorn_server = uvicorn.Server(config)
        # 在后台线程运行 uvicorn 时禁用信号处理器，由桌面主进程接管生命周期
        self.uvicorn_server.install_signal_handlers = lambda: None

        def _run_server():
            if sys.platform.startswith("win"):
                asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
            self.uvicorn_server.run()

        self.server_thread = threading.Thread(target=_run_server, name="oas-uvicorn", daemon=True)
        self.server_thread.start()

        if not _wait_server_ready(self.base_url, timeout=20.0):
            logger.error(f"OAS backend did not become ready on {self.base_url}")
            raise RuntimeError(f"OAS 后端启动超时: {self.base_url}")

        url_file = Path.cwd() / RUNTIME_PORT_FILE
        url_file.parent.mkdir(parents=True, exist_ok=True)
        url_file.write_text(self.base_url, encoding="utf-8")
        logger.info(f"OAS desktop backend ready at {self.base_url}")

    def show_window(self) -> None:
        if self.window is not None:
            try:
                self.window.show()
                self.window.restore()
            except Exception:
                pass
        if sys.platform.startswith("win"):
            try:
                user32 = ctypes.windll.user32
                hwnd = user32.FindWindowW(None, APP_TITLE)
                if hwnd:
                    user32.ShowWindow(hwnd, 9)
                    user32.SetForegroundWindow(hwnd)
            except Exception:
                pass

    def hide_window(self) -> None:
        if self.window is not None:
            try:
                self.window.hide()
            except Exception:
                pass

    def cleanup(self) -> None:
        with self._shutdown_lock:
            if self._cleaned_up:
                return
            self._cleaned_up = True

        from module.logger import logger
        from module.ocr.rpc import shutdown_ocr_server
        from module.server.main_manager import mm

        logger.info("OAS desktop shutting down all child processes...")
        try:
            mm.stop_all_sync()
        except Exception as e:
            logger.error(f"Failed stopping scripts: {e}")

        try:
            shutdown_ocr_server()
        except Exception as e:
            logger.error(f"Failed stopping OCR server: {e}")

        if self.uvicorn_server is not None:
            self.uvicorn_server.should_exit = True
        if self.server_thread is not None and self.server_thread.is_alive():
            self.server_thread.join(timeout=3.0)

        url_file = Path.cwd() / RUNTIME_PORT_FILE
        try:
            if url_file.exists():
                url_file.unlink()
        except Exception:
            pass

    def quit_app(self) -> None:
        self._quitting = True
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
        if self.window is not None:
            try:
                self.window.destroy()
            except Exception:
                pass
        self.cleanup()

    def _start_tray(self, work_dir: Path) -> None:
        if self.no_tray:
            return
        try:
            import pystray
            from PIL import Image, ImageDraw
        except ImportError:
            return

        icon_path = _find_icon_path(work_dir)
        if icon_path is not None:
            image = Image.open(icon_path)
        else:
            image = Image.new("RGBA", (64, 64), (37, 99, 235, 255))
            draw = ImageDraw.Draw(image)
            draw.ellipse((12, 12, 52, 52), fill=(255, 255, 255, 255))

        menu = pystray.Menu(
            pystray.MenuItem("显示主窗口", lambda icon, item: self.show_window(), default=True),
            pystray.MenuItem("在浏览器中打开", lambda icon, item: webbrowser.open(self.base_url)),
            pystray.MenuItem("打开规则标注器", lambda icon, item: webbrowser.open(f"{self.base_url}/tool/annotator")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出 OAS", lambda icon, item: self.quit_app()),
        )
        self.tray_icon = pystray.Icon("OAS", image, APP_TITLE, menu)
        threading.Thread(target=self.tray_icon.run, name="oas-tray", daemon=True).start()

    def run(self, work_dir: Path) -> None:
        atexit.register(self.cleanup)
        self.start_backend()

        if self.open_browser:
            webbrowser.open(self.base_url)
            try:
                while self.server_thread and self.server_thread.is_alive():
                    time.sleep(0.5)
            except KeyboardInterrupt:
                pass
            finally:
                self.cleanup()
            return

        try:
            import webview
        except ImportError:
            webbrowser.open(self.base_url)
            try:
                while self.server_thread and self.server_thread.is_alive():
                    time.sleep(0.5)
            except KeyboardInterrupt:
                pass
            finally:
                self.cleanup()
            return

        self._start_tray(work_dir)

        class JsApi:
            def __init__(self, controller: DesktopAppController):
                self._c = controller

            def quit_app(self):
                threading.Thread(target=self._c.quit_app, daemon=True).start()
                return True

            def hide_to_tray(self):
                self._c.hide_window()
                return True

            def open_external(self, url: str):
                if url.startswith(("http://", "https://")):
                    webbrowser.open(url)
                    return True
                return False

        self.window = webview.create_window(
            title=APP_TITLE,
            url=self.base_url,
            js_api=JsApi(self),
            width=1360,
            height=840,
            min_size=(1024, 680),
            text_select=True,
        )

        def _on_closing():
            if not self._quitting and self.tray_icon is not None and not self.no_tray:
                self.hide_window()
                return False
            return True

        self.window.events.closing += _on_closing

        icon_path = _find_icon_path(work_dir)
        start_kwargs = {"debug": False}
        if sys.platform.startswith("win"):
            start_kwargs["gui"] = "edgechromium"
        if icon_path is not None:
            start_kwargs["icon"] = str(icon_path)

        try:
            webview.start(**start_kwargs)
        finally:
            self.quit_app()


def main() -> None:
    multiprocessing.freeze_support()
    _configure_timezone()
    os.environ["OAS_DESKTOP_MODE"] = "1"

    parser = argparse.ArgumentParser(description="OAS Desktop Application")
    parser.add_argument("--host", type=str, default=None, help="Bind host (default: 127.0.0.1)")
    parser.add_argument("-p", "--port", type=int, default=None, help="Preferred port")
    parser.add_argument("--no-tray", action="store_true", help="Close window exits app directly")
    parser.add_argument("--browser", action="store_true", help="Open in system browser instead of WebView2")
    args, _ = parser.parse_known_args()

    # 触发 logger 初始化以切换到 OAS 工作根目录
    from module.logger import logger
    from module.server.setting import State

    work_dir = Path.cwd().resolve()
    mutex, already_exists = _acquire_single_instance_mutex()
    if already_exists:
        logger.info("Another OAS desktop instance is already running; focusing existing window.")
        _notify_existing_instance(work_dir)
        return

    preferred_port = args.port or int(State.deploy_config.WebuiPort or 22267)
    bind_host = args.host or "127.0.0.1"
    port = _pick_port(bind_host, preferred_port)
    if port != preferred_port:
        logger.warning(f"Port {preferred_port} is busy, automatically switched to {port}")

    controller = DesktopAppController(
        host=bind_host,
        port=port,
        no_tray=args.no_tray,
        open_browser=args.browser,
    )
    try:
        controller.run(work_dir)
    finally:
        if mutex is not None and sys.platform.startswith("win"):
            try:
                ctypes.windll.kernel32.CloseHandle(mutex)
            except Exception:
                pass


if __name__ == "__main__":
    main()
