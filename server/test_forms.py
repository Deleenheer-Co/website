import io
import json
import tempfile
import unittest
from pathlib import Path

from forms import OFFICE, directory_version, handle


def submit(values, files=None, deliver=None):
    parts = [f'--test\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode() for key, value in values.items()]
    for key, data in (files or {}).items():
        parts.append(f'--test\r\nContent-Disposition: form-data; name="{key}"; filename="brief.pdf"\r\nContent-Type: application/pdf\r\n\r\n'.encode() + data + b'\r\n')
    body = b"".join(parts + [b"--test--\r\n"])
    captured = []
    status = []
    env = {"REQUEST_METHOD": "POST", "PATH_INFO": "/api/forms", "CONTENT_TYPE": "multipart/form-data; boundary=test", "CONTENT_LENGTH": str(len(body)), "HTTP_X_OFFICE_FORM": "1", "wsgi.input": io.BytesIO(body)}
    response = handle(env, lambda value, headers: status.append(value), deliver=deliver or captured.append)
    return status[0][:3], json.loads(response[0]), captured


class FormTests(unittest.TestCase):
    def test_contact(self):
        status, result, captured = submit(dict(kind="contact", name="Renée", email="renee@example.com", topic="Kennismaking", message="Mijn vraag"))
        self.assertEqual((status, result), ("200", {"accepted": True}))
        self.assertEqual(captured[0]["To"], OFFICE)
        self.assertEqual(captured[0]["Reply-To"], "renee@example.com")
        self.assertIn("Mijn vraag", captured[0].get_content())

    def test_application(self):
        form = dict(kind="application", role="Dossierbeheerder", firstName="Renée", lastName="Peeters", phone="+32 470 00 00 00", email="renee@example.com")
        files = dict(cv=b"%PDF-1.7\nCV", motivation=b"%PDF-1.7\nBrief")
        status, _, captured = submit(form, files)
        self.assertEqual(status, "200")
        self.assertEqual([attachment.get_payload(decode=True) for attachment in captured[0].iter_attachments()], list(files.values()))
        self.assertEqual(submit(form, {"cv": files["cv"]})[0], "400")
        self.assertEqual(submit(form, {**files, "cv": b"geen pdf"})[0], "400")
        self.assertEqual(submit({**form, "email": "wrong"}, files)[0], "400")
        self.assertEqual(submit({**form, "role": ""}, files)[0], "400")

    def test_delivery_failure(self):
        def unavailable(message):
            raise OSError("Relay unavailable")
        self.assertEqual(submit(dict(kind="contact", name="Test", email="a@example.com", topic="Kennismaking", message="Mijn vraag"), deliver=unavailable)[0], "503")

    def test_directory_version_changes_when_a_file_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            asset = Path(directory) / "index.html"
            asset.write_text("before")
            before = directory_version(Path(directory))
            asset.write_text("after save")
            self.assertNotEqual(directory_version(Path(directory)), before)


if __name__ == "__main__":
    unittest.main()
