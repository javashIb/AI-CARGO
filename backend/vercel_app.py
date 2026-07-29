"""ASGI entry point for serverless hosts.

Vercel looks for a top-level ASGI application in the service root. The app
factory itself is unchanged — this only exposes it under the name the platform
expects, so the same code runs identically under uvicorn, Docker and Vercel.
"""

from __future__ import annotations

from app.main import app

__all__ = ["app"]
