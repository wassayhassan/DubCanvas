# DubCanvas

DubCanvas is a command-line tool for creating translated subtitles and dubbed video.

## Install on an Apple Silicon Mac

Install Homebrew, then run the following in Terminal.

```bash
git clone https://github.com/wassayhassan/DubCanvas.git
cd DubCanvas
zsh setup.sh
source .venv/bin/activate
python -m dubcanvas
```

Optional local voice engines: `zsh macos/install_voice_engines.sh`.

### Command line

The CLI supports macOS, Linux, and Windows. On Linux or Windows, install FFmpeg/ffprobe, then run `bash setup-cross-platform.sh` or `.\setup-cross-platform.ps1`. Activate the installed environment before running:

```bash
python -m dubcanvas
python -m dubcanvas doctor
python -m dubcanvas run /path/to/video.mp4 -o ./output --target-language en
python -m dubcanvas --help
```

With no arguments, choose **Create new**, **Resume**, **List jobs**, or **Exit**.
Create asks for a unique job name, a video file or URL, the output (translated SRT,
dubbed video, or both), and a target language. Voice settings appear for video
outputs. English defaults to Kokoro. Press **Ctrl+C** during processing to pause.
From the same working directory, choose **Resume** and enter the displayed job ID.
The menu lists resumable jobs with their names and IDs. Selected deliverables are
in each job's `exports/` folder. Processing files stay available for retries.

The legacy `python -m anime_dubber.cli` command still works. Existing `AnimeDubberOutput` folders remain supported; use `-o` to select a different output folder.

### Optional development checks

Pull requests run one CLI smoke test on Ubuntu 24.04 with Python 3.11. It checks the menu, job recovery, and a playable FFmpeg export. To run the broader suite locally:

```bash
python -m pip install -r requirements/dev.txt
python verify_source.py
ruff check anime_dubber dubcanvas tools
pyright
coverage run --source=anime_dubber -m unittest discover -s tests
coverage report
```

The tests cover CLI jobs, pause and resume, saved output compatibility, and the media pipeline. Install FFmpeg/ffprobe and Rubber Band for the media integration tests.

The optional Chinese-to-English quality profile uses separate model environments on Apple Silicon. See the [quality setup guide](docs/quality-pipeline.md).
