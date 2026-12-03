from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from anime_dubber.application import ApplicationService
from anime_dubber.interactive_cli import menu


class InteractiveCLITests(unittest.TestCase):
    def test_output_choices_pause_and_resume_after_restart(self):
        for choice, expected in [("SRT", {"translated_srt"}), ("Dub", {"dubbed_video"}),
                                 ("Both", {"translated_srt", "dubbed_video"})]:
            with self.subTest(choice=choice), tempfile.TemporaryDirectory() as root:
                video = Path(root) / "source.mp4"
                video.touch()
                inputs = ["Create new", "Episode one", str(video), choice, ""]
                if choice != "SRT":
                    inputs.extend(["", "af_heart"])
                observed = []

                def pipeline(config, progress, runner):
                    observed.append((config.version_id, config.requested_output, config.mode, config.kokoro_voice))
                    if len(observed) < 3:
                        runner.cancel_event.wait(3)
                        runner.check_cancel()
                    paths = {}
                    for kind, filename in [("dubbed_video", "video.mp4"), ("translated_srt", "en.srt")]:
                        path = config.output_dir / filename
                        path.write_bytes(b"fixture")
                        paths[kind] = path
                    return paths

                import time
                real_sleep = time.sleep
                pauses = [True]

                def interrupt_once(seconds):
                    if pauses:
                        pauses.pop()
                        raise KeyboardInterrupt
                    real_sleep(.01)

                service = ApplicationService()
                with patch("anime_dubber.application.service.run_pipeline", pipeline), redirect_stdout(StringIO()):
                    with patch("builtins.input", side_effect=inputs), patch("anime_dubber.interactive_cli.time.sleep", interrupt_once):
                        self.assertEqual(menu(service, root), 0)
                    row, = service.job_history(root)
                    self.assertEqual(row["status"], "paused")
                    self.assertEqual(row["name"], "Episode one")
                    with self.assertRaisesRegex(ValueError, "already exists"):
                        service.start_named_job({"dub_name": "EPISODE ONE", "source": str(video),
                                                 "requested_output": "both", "output_dir": root})
                    pauses.append(True)
                    with patch("builtins.input", side_effect=["Resume", row["project_id"]]), patch("anime_dubber.interactive_cli.time.sleep", interrupt_once):
                        self.assertEqual(menu(ApplicationService(), root), 0)
                    self.assertEqual(service.job_history(root)[0]["status"], "paused")
                    with patch("builtins.input", side_effect=["Resume", row["project_id"]]):
                        self.assertEqual(menu(ApplicationService(), root), 0)
                self.assertEqual(observed, [observed[0]] * 3)
                self.assertEqual(observed[1][1:3], (choice.lower(), "subtitles" if choice == "SRT" else "dub"))
                if choice != "SRT":
                    self.assertEqual(observed[1][3], "af_heart")
                exports = Path(row["output_dir"]) / "exports"
                names = {"translated_srt": "en.srt", "dubbed_video": "video.mp4"}
                self.assertEqual({p.name for p in exports.iterdir()}, {names[k] for k in expected})
