"""Office contact and application mail. Serve 'application' behind the office HTTPS proxy."""

import hashlib
import json
import mimetypes
import subprocess
from email import policy
from email.errors import HeaderParseError
from email.headerregistry import Address
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import formatdate, make_msgid
from http import HTTPStatus
from pathlib import Path
from wsgiref.util import FileWrapper
from webwin import news_response


OFFICE = "kantoor@deleenheer.be"
ORIGINS = {"https://deleenheer-co.github.io", "https://deleenheer.be", "https://www.deleenheer.be"}
FILE_LIMIT = 4 * 1024 * 1024
BODY_LIMIT = 2 * FILE_LIMIT + 32 * 1024
ROLES = {"Dossierbeheerder", "Administratief medewerker"}


def office_mail(message):
    subprocess.run(["/usr/sbin/sendmail", "-i", OFFICE], input=message.as_bytes(), check=True, timeout=20)


def create_message(content_type, raw):
    header = EmailMessage()
    header["Content-Type"] = content_type
    boundary = header.get_boundary()
    if header.get_content_type() != "multipart/form-data" or not boundary or len(boundary) > 70:
        raise ValueError("Ongeldig formulier.")
    if raw.count(b"--" + boundary.encode("ascii")) > 16:
        raise ValueError("Te veel formuliervelden.")
    mime = BytesParser(policy=policy.default).parsebytes(
        b"Content-Type: " + content_type.encode("ascii") + b"\r\nMIME-Version: 1.0\r\n\r\n" + raw
    )
    fields = {}
    documents = {}
    for part in mime.iter_parts():
        key = part.get_param("name", header="content-disposition")
        if part.get_content_disposition() != "form-data" or not key or key in fields or key in documents or part.is_multipart():
            raise ValueError("Ongeldig formulierveld.")
        value = part.get_payload(decode=True)
        if part.get_filename() is None:
            if len(value) > 8000:
                raise ValueError("Het ingevulde veld is te lang.")
            fields[key] = value.decode("utf-8").strip()
        else:
            if key not in {"cv", "motivation"} or not part.get_filename().lower().endswith(".pdf") or not value.startswith(b"%PDF-") or len(value) > FILE_LIMIT:
                raise ValueError("Kies voor elk document een pdf-bestand van maximaal 4 MB.")
            documents[key] = value
    if mime.defects:
        raise ValueError("Het formulier is onvolledig.")

    def field(name, limit, *, required=True, multiline=False):
        value = fields.get(name, "")
        if (required and not value) or len(value) > limit or any(
            ord(c) < 32 and not (multiline and c in "\r\n\t") for c in value
        ):
            raise ValueError("Controleer de ingevulde gegevens.")
        return value

    email = field("email", 200)
    try:
        reply_to = Address(addr_spec=email)
        if not reply_to.domain:
            raise ValueError
    except (ValueError, HeaderParseError):
        raise ValueError("Controleer uw e-mailadres.") from None
    message = EmailMessage(policy=policy.SMTP)
    message["To"] = message["From"] = OFFICE
    message["Reply-To"] = reply_to
    message["Date"] = formatdate(localtime=True)
    message["Message-ID"] = make_msgid(domain="deleenheer.be")
    if fields.get("kind") == "contact" and not documents:
        name = field("name", 100)
        company = field("company", 150, required=False)
        message["Subject"] = "Website – " + field("topic", 100)
        message.set_content("\n".join(filter(None, [name, company, email])) + "\n\n" + field("message", 2000, multiline=True))
    elif fields.get("kind") == "application" and fields.get("role") in ROLES:
        if set(documents) != {"cv", "motivation"}:
            raise ValueError("Voeg uw cv en motivatiebrief toe.")
        message["Subject"] = "Sollicitatie – " + fields["role"]
        name = field("firstName", 100) + " " + field("lastName", 100)
        message.set_content(f"{name}\n{email}\n{field('phone', 50)}\n\nFunctie: {fields['role']}")
        for key, filename in [("cv", "CV.pdf"), ("motivation", "Motivatiebrief.pdf")]:
            message.add_attachment(documents[key], maintype="application", subtype="pdf", filename=filename)
    else:
        raise ValueError("Controleer de gekozen functie en de formuliervelden.")
    return message


def handle(environ, start_response, *, deliver=office_mail):
    if environ.get("PATH_INFO") == "/api/sectornieuws":
        return news_response(environ, start_response, origins=ORIGINS)
    origin = environ.get("HTTP_ORIGIN", "")
    headers = [("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store"), ("Vary", "Origin")]
    if origin in ORIGINS:
        headers.extend([("Access-Control-Allow-Origin", origin), ("Access-Control-Allow-Methods", "GET, POST, OPTIONS"), ("Access-Control-Allow-Headers", "X-Office-Form")])

    def respond(status, **data):
        start_response(f"{status} {HTTPStatus(status).phrase}", headers)
        return [json.dumps(data).encode("utf-8")]

    if environ.get("PATH_INFO") != "/api/forms":
        return respond(404)
    method = environ["REQUEST_METHOD"]
    if method == "GET":
        return respond(200, service="deleenheer-forms", delivery="office" if deliver is office_mail else "capture")
    if method == "OPTIONS":
        return respond(200)
    if method != "POST":
        return respond(405)
    if environ.get("HTTP_X_OFFICE_FORM") != "1":
        return respond(403, error="Ongeldige aanvraag.")
    try:
        size = int(environ.get("CONTENT_LENGTH") or 0)
        if not 0 < size <= BODY_LIMIT:
            return respond(413, error="Het formulier is leeg of de bestanden zijn te groot.")
        message = create_message(environ.get("CONTENT_TYPE", ""), environ["wsgi.input"].read(size))
    except (ValueError, HeaderParseError) as exc:
        return respond(400, error=str(exc) if type(exc) is ValueError else "Controleer de ingevulde gegevens.")
    try:
        deliver(message)
    except (OSError, subprocess.SubprocessError):
        return respond(503, error="De maildienst is tijdelijk niet bereikbaar. Uw gegevens blijven ingevuld.")
    return respond(200, accepted=True)


application = handle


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
    import tempfile
    from socketserver import ThreadingMixIn
    from wsgiref.simple_server import WSGIServer, make_server

    class PreviewServer(ThreadingMixIn, WSGIServer):
        daemon_threads = True

    parser = argparse.ArgumentParser(description="Preview the site with local mail capture.")
    parser.add_argument("--port", type=int, default=4175)
    options = parser.parse_args()
    public = (Path(__file__).resolve().parents[1] / "dist").resolve()
    with tempfile.TemporaryDirectory(prefix="deleenheer-mail-") as directory:
        def capture(message):
            with tempfile.NamedTemporaryFile(dir=directory, suffix=".eml", delete=False) as output:
                output.write(message.as_bytes())

        def preview(environ, start_response):
            path = environ["PATH_INFO"]
            if path in {"/api/forms", "/api/sectornieuws"}:
                return handle(environ, start_response, deliver=capture)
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
            print(f"http://127.0.0.1:{server.server_port}/ — local-only mail capture in {directory}", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
