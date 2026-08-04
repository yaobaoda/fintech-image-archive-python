import base64
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from src.fintech_image_archive import generate_and_archive


class FakeImages:
    def __init__(self) -> None:
        self.calls = []

    def generate(self, **kwargs):
        self.calls.append(kwargs)
        encoded = base64.b64encode(b"png bytes").decode()
        return SimpleNamespace(data=[SimpleNamespace(b64_json=encoded)])


class FintechImageArchiveTest(unittest.TestCase):
    def test_matching_archive_skips_a_duplicate_generation(self) -> None:
        images = FakeImages()
        client = SimpleNamespace(images=images)

        with tempfile.TemporaryDirectory() as temporary_directory:
            destination = Path(temporary_directory)
            first = generate_and_archive("banking chart", destination, client=client)
            second = generate_and_archive("banking chart", destination, client=client)

            self.assertEqual(first, second)
            self.assertEqual(first.read_bytes(), b"png bytes")
            self.assertEqual(len(images.calls), 1)
            self.assertEqual(images.calls[0]["model"], "auto")
            self.assertIn("Idempotency-Key", images.calls[0]["extra_headers"])
            manifest = json.loads(Path(f"{first}.json").read_text())
            self.assertEqual(manifest["prompt"], "banking chart")


if __name__ == "__main__":
    unittest.main()
