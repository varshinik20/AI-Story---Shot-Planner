"""Vercel Python Function entrypoint for the CINEMIND FastAPI backend.

`vercel.json` rewrites /api/*, /health and the OpenAPI docs to this function, so the frontend and
API share one origin (required for the HttpOnly session + CSRF cookies). The backend package lives
in ../backend; it is added to sys.path so `app.*` imports resolve exactly as they do locally.
"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.main import app  # noqa: E402  (import after sys.path setup)

__all__ = ["app"]
