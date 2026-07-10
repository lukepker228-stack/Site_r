"""ATRIUM Partners: single-command launcher.

Usage:  python run.py
Installs missing dependencies, then starts the server on http://127.0.0.1:8000
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent


def ensure_deps() -> None:
    required = {
        "fastapi": "fastapi",
        "uvicorn": "uvicorn[standard]",
        "jinja2": "jinja2",
        "multipart": "python-multipart",
    }
    missing = [pkg for mod, pkg in required.items() if importlib.util.find_spec(mod) is None]
    if missing:
        print(f"Installing dependencies: {', '.join(missing)}")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", *missing])


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    ensure_deps()
    sys.path.insert(0, str(BASE))
    import os

    import uvicorn
    from app.main import app

    port = int(os.environ.get("PORT", "8000"))
    print()
    print("  ATRIUM Partners")
    print(f"  Лендинг:          http://127.0.0.1:{port}")
    print(f"  Админ-панель:     http://127.0.0.1:{port}/admin  (пароль: atrium2026)")
    print()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info")


if __name__ == "__main__":
    main()
