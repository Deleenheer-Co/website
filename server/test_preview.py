import tempfile
import unittest
from pathlib import Path

from preview import directory_version


class PreviewTests(unittest.TestCase):
    def test_directory_version_changes_when_a_file_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            asset = Path(directory) / "index.html"
            asset.write_text("before")
            before = directory_version(Path(directory))
            asset.write_text("after save")
            self.assertNotEqual(directory_version(Path(directory)), before)


if __name__ == "__main__":
    unittest.main()
