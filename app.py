import os
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Dict, Tuple

from flask import Flask, abort, redirect, render_template, request, send_from_directory, url_for
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
ALLOWED_EXTENSIONS = {"mp4", "mov", "mkv", "avi", "webm", "m4v", "mpeg", "mpg", "3gp"}
MAX_DURATION_SEC = 30 * 60
MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", "1024"))
FFMPEG_TIMEOUT_SEC = int(os.environ.get("FFMPEG_TIMEOUT_SEC", "3600"))

PRESETS: Dict[str, Tuple[int, int, str]] = {
    "youtube_16x9": (1920, 1080, "YouTube / Facebook Landscape 16:9"),
    "shorts_9x16": (1080, 1920, "Shorts / Reels / TikTok Vertical 9:16"),
    "square_1x1": (1080, 1080, "Instagram / Facebook Square 1:1"),
    "portrait_4x5": (1080, 1350, "Instagram / Facebook Portrait 4:5"),
    "original": (0, 0, "Keep Original Size"),
}

STYLES: Dict[str, Tuple[str, str]] = {
    "none": ("No stylization", ""),
    "cartoon": ("Cartoon look", "hqdn3d=4:3:6:4,eq=saturation=1.55:contrast=1.18,unsharp=5:5:1.2"),
    "sketch": ("Pencil sketch", "format=gray,edgedetect=mode=colormix:high=0.20:low=0.05,negate"),
    "posterize": ("Posterized color", "eq=saturation=1.35:contrast=1.25,hue=s=1.2"),
    "vintage": ("Vintage warm", "curves=vintage,eq=saturation=0.85:contrast=1.08"),
    "vivid": ("Vivid social", "eq=saturation=1.45:contrast=1.12:brightness=0.02"),
}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def ffmpeg_exists() -> bool:
    return shutil.which("ffmpeg") is not None


def build_filter(preset: str, style: str) -> str:
    width, height, _ = PRESETS[preset]
    filters = []
    if width and height:
        filters.append(
            f"scale=w={width}:h={height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1"
        )
    style_filter = STYLES[style][1]
    if style_filter:
        filters.append(style_filter)
    return ",".join(filters)


def process_video(input_path: Path, output_path: Path, preset: str, style: str, trim_seconds: int) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-i",
        str(input_path),
        "-t",
        str(min(trim_seconds, MAX_DURATION_SEC)),
    ]
    vf = build_filter(preset, style)
    if vf:
        cmd.extend(["-vf", vf])
    cmd.extend([
        "-map", "0:v:0",
        "-map", "0:a?",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(output_path),
    ])
    subprocess.run(cmd, check=True, timeout=FFMPEG_TIMEOUT_SEC)


@app.route("/")
def index():
    return render_template("index.html", presets=PRESETS, styles=STYLES, max_duration=MAX_DURATION_SEC, max_upload=MAX_UPLOAD_MB)


@app.route("/convert", methods=["POST"])
def convert():
    if not ffmpeg_exists():
        abort(500, "ffmpeg is not installed on this server.")

    video = request.files.get("video")
    if not video or video.filename == "":
        abort(400, "Please upload a video file.")
    if not allowed_file(video.filename):
        abort(400, "Unsupported video format.")

    preset = request.form.get("preset", "youtube_16x9")
    style = request.form.get("style", "none")
    if preset not in PRESETS or style not in STYLES:
        abort(400, "Invalid export preset or style.")

    try:
        trim_seconds = int(request.form.get("trim_seconds", "60"))
    except ValueError:
        trim_seconds = 60
    trim_seconds = max(1, min(trim_seconds, MAX_DURATION_SEC))

    job_id = uuid.uuid4().hex[:12]
    safe_name = secure_filename(video.filename)
    input_path = UPLOAD_DIR / f"{job_id}_{safe_name}"
    output_name = f"converted_{job_id}_{preset}_{style}.mp4"
    output_path = OUTPUT_DIR / output_name
    video.save(input_path)

    try:
        process_video(input_path, output_path, preset, style, trim_seconds)
    except subprocess.TimeoutExpired:
        abort(504, "Video processing timed out. Try a shorter clip or smaller file.")
    except subprocess.CalledProcessError:
        abort(500, "Video conversion failed. Try another input format or preset.")
    finally:
        input_path.unlink(missing_ok=True)

    return redirect(url_for("done", filename=output_name))


@app.route("/done/<filename>")
def done(filename: str):
    return render_template("done.html", filename=filename)


@app.route("/download/<filename>")
def download(filename: str):
    return send_from_directory(OUTPUT_DIR, filename, as_attachment=True)


@app.route("/healthz")
def healthz():
    return {"ok": True, "ffmpeg": ffmpeg_exists(), "max_duration_seconds": MAX_DURATION_SEC}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=True)
