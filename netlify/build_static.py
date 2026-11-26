"""
Netlify build step for Movies Treasure Pro.

The FastAPI server (main.py) renders the web UI at request time by filling
__APP_NAME__-style placeholders in static/app.html and static/manifest.json.
Netlify can't run that long-lived Python server, so this script performs the
same substitutions once at build time and writes a static site to dist/.

If API_BACKEND_URL is set (e.g. https://my-api.onrender.com), it also writes a
_redirects file that proxies every API path to that running backend, so the UI
works end-to-end from the Netlify domain.
"""

import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import config  # noqa: E402  (reuses the server's own defaults + env overrides)

STATIC = ROOT / "static"
DIST = ROOT / "dist"

# Top-level paths served by the FastAPI routers plus /config from main.py.
API_PATHS = [
    "/api", "/animation", "/browse", "/catalog", "/detail", "/health", "/home",
    "/movies", "/providers", "/recommendations", "/search", "/sections",
    "/tv-series", "/user", "/config",
]


def render(text: str) -> str:
    replacements = {
        "__APP_NAME__": config.APP_NAME,
        "__APP_SHORT_NAME__": config.APP_SHORT_NAME,
        "__APP_TAGLINE__": config.APP_TAGLINE,
        "__APP_DESCRIPTION__": f"{config.APP_NAME} — {config.PROJECT_URL}",
        "__DEVELOPER_NAME__": config.DEVELOPER_NAME,
        "__DEVELOPER_URL__": config.DEVELOPER_URL,
        "__PROJECT_URL__": config.PROJECT_URL,
    }
    for key, value in replacements.items():
        text = text.replace(key, value)
    return text


def main() -> None:
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "static").mkdir(parents=True)

    # Mirror the server's URL layout: /app, /manifest.json, /sw.js, /static/*
    for name in ("app.html", "manifest.json"):
        (DIST / name).write_text(render((STATIC / name).read_text("utf-8")), "utf-8")
    shutil.copy2(STATIC / "sw.js", DIST / "sw.js")
    for item in STATIC.iterdir():
        if item.is_file():
            shutil.copy2(item, DIST / "static" / item.name)

    backend = os.environ.get("API_BACKEND_URL", "").strip().rstrip("/")
    if backend:
        lines = []
        for p in API_PATHS:
            lines.append(f"{p}    {backend}{p}    200!")
            lines.append(f"{p}/*  {backend}{p}/:splat  200!")
        (DIST / "_redirects").write_text("\n".join(lines) + "\n", "utf-8")
        print(f"Proxying API paths to {backend}")
    else:
        print("API_BACKEND_URL not set: deploying the UI without a backend")

    print(f"Static site written to {DIST}")


if __name__ == "__main__":
    main()
