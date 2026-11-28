import sys
from pathlib import Path


def is_frozen() -> bool:
    """Return True when running from a PyInstaller bundle."""
    return bool(getattr(sys, "frozen", False))


def get_app_dir() -> Path:
    """Return the writable application root directory.

    In packaged mode this is the folder containing ULTRON.exe.
    In development mode this is the repository root folder.
    """
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_bundle_dir() -> Path:
    """Return the directory containing bundled read-only resources."""
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return get_app_dir()


def get_data_dir() -> Path:
    """Return the writable database/settings directory."""
    return get_app_dir() / "database"


def get_logs_dir() -> Path:
    """Return the writable logs directory."""
    return get_app_dir() / "logs"


def get_env_path() -> Path:
    """Return the private .env file path beside the executable/project root."""
    return get_app_dir() / ".env"


def get_resource_path(relative_path: str | Path) -> Path:
    """Resolve a static resource path in both dev and packaged modes.

    Prefers an external copy beside ULTRON.exe (e.g. ULTRON_7.0/assets/...)
    and falls back to PyInstaller's _MEIPASS bundle directory.
    """
    rel = Path(relative_path)

    app_candidate = get_app_dir() / rel
    if app_candidate.exists():
        return app_candidate

    bundle_candidate = get_bundle_dir() / rel
    if bundle_candidate.exists():
        return bundle_candidate

    return app_candidate
