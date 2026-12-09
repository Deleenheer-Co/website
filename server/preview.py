"""Local static preview with live news and automatic reload."""

import hashlib
import json
import mimetypes
from pathlib import Path
from wsgiref.util import FileWrapper
from webwin import news_response


def directory_version(root):
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if path.is_file():
            stat = path.stat()
            digest.update(path.relative_to(root).as_posix().encode("utf-8"))
            digest.update(f"{stat.st_size}:{stat.st_mtime_ns}".encode("ascii"))
    return digest.hexdigest()


if __name__ == "__main__":
    import argparse
    from socketserver import ThreadingMixIn
    from wsgiref.simple_server import WSGIServer, make_server

    class PreviewServer(ThreadingMixIn, WSGIServer):
        daemon_threads = True

    parser = argparse.ArgumentParser(description="Preview the site locally.")
    parser.add_argument("--port", type=int, default=4175)
    options = parser.parse_args()
    public = (Path(__file__).resolve().parents[1] / "dist").resolve()

    def preview(environ, start_response):
        path = environ["PATH_INFO"]
        if path == "/api/sectornieuws":
            return news_response(environ, start_response)
        if path == "/__dev-version" and environ["REQUEST_METHOD"] == "GET":
            start_response("200 OK", [("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store")])
            return [json.dumps({"version": directory_version(public)}).encode("utf-8")]
        target = (public / (path.strip("/") or "index.html")).resolve()
        if environ["REQUEST_METHOD"] not in {"GET", "HEAD"} or not target.is_relative_to(public) or not target.is_file():
            start_response("404 Not Found", [])
            return []
        headers = [
            ("Content-Type", mimetypes.guess_type(target.name)[0] or "application/octet-stream"),
            ("Cache-Control", "no-cache"),
        ]
        if target == public / "index.html":
            content = target.read_bytes()
            version = directory_version(public)
            reload_script = (
                '<script>(()=>{const version="'
                + version
                + '";setInterval(()=>fetch("/__dev-version",{cache:"no-store"}).then(response=>{if(!response.ok)throw new Error(response.status);return response.json()}).then(data=>{if(data.version!==version)location.reload()}).catch(error=>console.error("Dev reload check failed:",error)),1000)})();</script>'
            ).encode("utf-8")
            content = content.replace(b"</body>", reload_script + b"</body>", 1)
            headers.append(("Content-Length", str(len(content))))
            body = [content] if environ["REQUEST_METHOD"] == "GET" else []
        else:
            headers.append(("Content-Length", str(target.stat().st_size)))
            body = FileWrapper(target.open("rb")) if environ["REQUEST_METHOD"] == "GET" else []
        start_response("200 OK", headers)
        return body

    with make_server("127.0.0.1", options.port, preview, server_class=PreviewServer) as server:
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
