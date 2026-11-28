import ctypes
import importlib
import logging
import os
import sys
import threading
import traceback
from pathlib import Path

from dotenv import load_dotenv

from core.paths import get_app_dir, get_data_dir, get_env_path, get_logs_dir, is_frozen

APP_TITLE = "ULTRON 7.0 | Artificial Intelligence"
MUTEX_NAME = "Local\\ULTRON_7_0_SingleInstance_Mutex"
ERROR_ALREADY_EXISTS = 183

_mutex_handle = None


def _show_error_dialog(title: str, message: str) -> None:
    """Display a Windows message box when GUI cannot start or hits a fatal error."""
    try:
        ctypes.windll.user32.MessageBoxW(None, message, title, 0x10)
    except Exception:
        print(f"{title}: {message}", file=sys.stderr)


def _configure_logging() -> logging.Logger:
    """Configure file logging inside the writable logs/ directory."""
    logs_dir = get_logs_dir()
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / "ultron.log"

    logger = logging.getLogger("ultron")
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        handler = logging.FileHandler(log_file, encoding="utf-8")
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger


class _NullSafeStream:
    """Thread-safe stream replacement when stdout/stderr is None (console=False)."""

    def __init__(self, logger: logging.Logger, level: int):
        self._logger = logger
        self._level = level

    def write(self, message: str) -> int:
        if message:
            text = message.rstrip("\r\n")
            if text:
                self._logger.log(self._level, "%s", text)
        return len(message) if message else 0

    def flush(self) -> None:
        pass

    def isatty(self) -> bool:
        return False


def _ensure_stdio(logger: logging.Logger) -> None:
    """Prevent print() and third-party stderr writes from failing in windowed builds."""
    if sys.stdout is None:
        sys.stdout = _NullSafeStream(logger, logging.INFO)
    if sys.stderr is None:
        sys.stderr = _NullSafeStream(logger, logging.WARNING)


def _install_exception_hooks(logger: logging.Logger) -> None:
    """Ensure uncaught main-thread and worker-thread errors are logged safely."""

    def _handle_exception(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        logger.error(
            "Unhandled exception:\n%s",
            "".join(traceback.format_exception(exc_type, exc_value, exc_traceback)),
        )

    def _handle_thread_exception(args):
        logger.error(
            "Unhandled thread exception (%s):\n%s",
            args.thread.name if args.thread else "unknown",
            "".join(
                traceback.format_exception(
                    args.exc_type, args.exc_value, args.exc_traceback
                )
            ),
        )

    sys.excepthook = _handle_exception
    threading.excepthook = _handle_thread_exception


def _acquire_single_instance(logger: logging.Logger) -> bool:
    """Acquire a Windows named mutex to prevent duplicate ULTRON instances."""
    global _mutex_handle

    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
        last_error = kernel32.GetLastError()

        if not handle:
            logger.warning("CreateMutexW returned null handle (err=%s)", last_error)
            return True

        _mutex_handle = handle

        if last_error == ERROR_ALREADY_EXISTS:
            logger.info("ULTRON is already running; focusing existing window.")
            _focus_existing_window()
            return False

        return True

    except Exception as exc:
        logger.warning("Single-instance check skipped: %s", exc)
        return True


def _release_single_instance() -> None:
    """Release the Windows single-instance mutex on clean shutdown."""
    global _mutex_handle

    if _mutex_handle:
        try:
            ctypes.windll.kernel32.CloseHandle(_mutex_handle)
        except Exception:
            pass
        _mutex_handle = None


def _focus_existing_window() -> None:
    """Bring an already-running ULTRON window to the foreground if found."""
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, APP_TITLE)
        if hwnd:
            SW_RESTORE = 9
            user32.ShowWindow(hwnd, SW_RESTORE)
            user32.SetForegroundWindow(hwnd)
    except Exception:
        pass


def _check_dependencies(logger: logging.Logger) -> list[str]:
    """Verify required runtime dependencies can be imported."""
    required = [
        ("customtkinter", "customtkinter"),
        ("PIL", "pillow"),
        ("dotenv", "python-dotenv"),
        ("groq", "groq"),
        ("requests", "requests"),
        ("pyttsx3", "pyttsx3"),
        ("speech_recognition", "SpeechRecognition"),
        ("sounddevice", "sounddevice"),
        ("numpy", "numpy"),
        ("psutil", "psutil"),
    ]
    missing = []
    for module_name, package_name in required:
        try:
            importlib.import_module(module_name)
        except Exception as exc:
            logger.error("Missing or broken dependency %s: %s", package_name, exc)
            missing.append(f"{package_name} ({exc})")
    return missing


def _load_environment(logger: logging.Logger) -> tuple[bool, str]:
    """Load private .env file beside the executable without logging secrets."""
    env_path = get_env_path()
    if not env_path.is_file():
        return (
            False,
            f"Private configuration file not found:\n{env_path}\n\n"
            "Create a .env file beside ULTRON.exe with your GROQ_API_KEY "
            "(and SERPER_API_KEY for web search).",
        )

    load_dotenv(dotenv_path=env_path, override=False)

    if not os.getenv("GROQ_API_KEY"):
        return (
            False,
            f"GROQ_API_KEY is missing or empty in:\n{env_path}\n\n"
            "Add GROQ_API_KEY=your_key to the .env file beside ULTRON.exe.",
        )

    if not os.getenv("SERPER_API_KEY"):
        logger.warning("SERPER_API_KEY is not set; Google Search commands will fail until configured.")

    return True, ""


def main() -> int:
    app_dir = get_app_dir()
    os.chdir(app_dir)
    get_data_dir().mkdir(parents=True, exist_ok=True)

    logger = _configure_logging()
    _ensure_stdio(logger)
    _install_exception_hooks(logger)

    logger.info(
        "Starting ULTRON 7.0 (frozen=%s, app_dir=%s)",
        is_frozen(),
        app_dir,
    )

    if not _acquire_single_instance(logger):
        _release_single_instance()
        return 0

    try:
        missing = _check_dependencies(logger)
        if missing:
            _show_error_dialog(
                "ULTRON 7.0 - Missing Dependencies",
                "ULTRON 7.0 could not start because required components are missing:\n\n"
                + "\n".join(f"- {item}" for item in missing),
            )
            return 1

        env_ok, env_error = _load_environment(logger)
        if not env_ok:
            logger.error("Startup configuration error: %s", env_error.replace("\n", " "))
            _show_error_dialog("ULTRON 7.0 - Configuration Error", env_error)
            return 1

        from interface.desktop import run_desktop_app

        run_desktop_app()
        logger.info("ULTRON 7.0 closed cleanly.")
        return 0

    except Exception as exc:
        logger.exception("Fatal startup/runtime error: %s", exc)
        _show_error_dialog(
            "ULTRON 7.0 - Startup Error",
            f"ULTRON 7.0 encountered an unexpected error:\n\n{exc}\n\n"
            f"See log file for details:\n{get_logs_dir() / 'ultron.log'}",
        )
        return 1

    finally:
        _release_single_instance()


if __name__ == "__main__":
    raise SystemExit(main())
