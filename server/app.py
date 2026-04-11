"""
server/app.py — OpenEnv multi-mode deployment entry point.
Imports the main FastAPI app from the root app.py so the server
can be launched as either `uvicorn app:app` or `uvicorn server.app:app`.
"""
import sys
import os

# Ensure root project directory is on sys.path so `app` is importable
# regardless of where Python is invoked from.
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)

from app import app  # noqa: F401 — re-exported for uvicorn


def main():
    import uvicorn
    uvicorn.run("server.app:app", host="0.0.0.0", port=7860)


if __name__ == "__main__":
    main()