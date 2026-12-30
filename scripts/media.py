"""Offline media inspection. No content is uploaded by this module."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "Crystalxy123/NucHRA-Academy"
GITHUB = "https://github.com/" + REPO
SITE = "https://crystalxy123.github.io/NucHRA-Academy/"


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(2**20), b""):
            sha.update(chunk)
    return sha.hexdigest()


def inspect(path):
    data = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", path]))
    video = next(s for s in data["streams"] if s["codec_type"] == "video"
                 and not s.get("disposition", {}).get("attached_pic"))
    audio = [dict(codec=s["codec_name"], sample_rate=int(s["sample_rate"]),
                  channels=s["channels"], layout=s.get("channel_layout"),
                  bit_rate=int(s.get("bit_rate", 0)))
             for s in data["streams"] if s["codec_type"] == "audio"]
    return dict(duration=float(data["format"]["duration"]), bytes=path.stat().st_size,
                sha256=digest(path), width=video["width"], height=video["height"],
                codec=video["codec_name"], fps=video["avg_frame_rate"], audio=audio)


def thumbnail(path, meta, target, second=None, island=False):
    """Choose a representative frame from an early segment, or use a reviewed timestamp."""
    start = second if second is not None else meta["duration"] * 0.10
    if not 0 <= start < meta["duration"]:
        raise ValueError("Cover timestamp outside video")
    filters = [] if second is not None else ["thumbnail=48"]
    if island and (meta["width"], meta["height"]) == (1080, 1920):
        filters.append("crop=1080:920:0:378")
    filters.append("scale=600:-2")
    target.parent.mkdir(exist_ok=True, parents=True)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-ss", str(start),
                    "-i", path, "-vf", ",".join(filters), "-frames:v", "1",
                    "-q:v", "3", target], check=True)
    if not target.exists() or target.stat().st_size < 256:
        raise ValueError(f"No thumbnail frame for {path}")
