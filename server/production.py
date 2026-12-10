"""Serve the public website and its live news API on one origin."""

from pathlib import Path

from whitenoise import WhiteNoise
from webwin import news_response


def application(environ, start_response):
    if environ["PATH_INFO"] == "/api/sectornieuws":
        return news_response(environ, start_response)
    start_response("404 Not Found", [("Content-Type", "text/plain")])
    return [b"Not found"]


public = Path(__file__).resolve().parents[1] / "dist"
application = WhiteNoise(application, root=public, index_file=True, max_age=0)
