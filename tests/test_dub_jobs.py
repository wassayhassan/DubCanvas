import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from anime_dubber.application.project import ProjectStore
from anime_dubber.application.service import ApplicationService


class DubJobTests(unittest.TestCase):
    def test_repeat_source_and_retry(self):
        service = ApplicationService()
        with tempfile.TemporaryDirectory() as root, patch("threading.Thread.start"):
            payload = {"source": "/video.mp4", "output_dir": root}
            first = service.start_dub_job(payload)
            second = service.start_dub_job({**payload, "tts": {"provider": "macos"}})
            self.assertNotEqual(first["project_id"], second["project_id"])
            history = {job["project_id"]: job for job in service.job_history(root)}
            original, = history[first["project_id"]]["dubs"]
            alternate, = history[second["project_id"]]["dubs"]
            self.assertEqual(original["config"]["tts_engine"], "kokoro")
            self.assertEqual(alternate["config"]["tts_engine"], "macos")

            store = ProjectStore(Path(first["output_dir"]), payload["source"])
            store.finish(status="failed", error="interrupted", dub_id=original["id"])
            restarted = ApplicationService()
            with self.assertRaisesRegex(ValueError, "one dub"):
                restarted.start_job({**payload, "output_dir": first["output_dir"]})
            restarted.resume_dub(first["output_dir"], first["project_id"], original["id"])
            resumed, = store.load()["dubs"]
            self.assertEqual(resumed["id"], original["id"])
