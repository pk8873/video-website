# Flask Video Studio

A free, open-source Flask + ffmpeg web app for converting, trimming, resizing, and stylizing videos for social media.

## What it does

- Upload common video formats: MP4, MOV, MKV, AVI, WEBM, M4V, MPEG, 3GP
- Trim videos up to **30 minutes**
- Export presets:
  - YouTube / Facebook landscape: 16:9
  - Shorts / Reels / TikTok vertical: 9:16
  - Instagram / Facebook square: 1:1
  - Instagram / Facebook portrait: 4:5
  - Original size
- Optional ffmpeg stylization:
  - Cartoon look
  - Pencil sketch
  - Posterized color
  - Vintage warm
  - Vivid social
- Download final MP4
- One-click Render deployment using `render.yaml`

## Honest limitation

This app does **not** convert any video into true 3D animation. It also does **not** make copyrighted video copyright-free. It only converts, resizes, trims, and applies visual style filters. Use only content you own or have permission to edit.

## Project structure

```text
flask-video-studio/
├── app.py
├── requirements.txt
├── Dockerfile
├── render.yaml
├── README.md
├── templates/
│   ├── index.html
│   └── done.html
├── static/
│   └── style.css
├── uploads/
└── outputs/
```

## Run locally

### Requirements

- Python 3.11+
- ffmpeg installed on your machine

### Commands

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open:

```text
http://localhost:5000
```

## One-click Render deploy

1. Create a GitHub repository.
2. Upload all files from this folder.
3. Go to Render.
4. Click **New +** → **Blueprint**.
5. Connect your GitHub repository.
6. Render will read `render.yaml` and deploy the Docker web service.
7. After deploy, open the Render URL and upload a video.

## Notes for Render free plan

- 4K and long videos can be heavy.
- Free hosting may be slow or timeout for very large files.
- This project uses one worker to avoid overloading small free instances.
- For serious 4K/30-minute processing, use a paid server with more CPU, RAM, and disk.

## Configuration

Environment variables:

| Name | Default | Purpose |
| --- | --- | --- |
| `MAX_UPLOAD_MB` | `1024` | Max upload size in MB |
| `FFMPEG_TIMEOUT_SEC` | `3600` | Max ffmpeg processing time |
| `PORT` | `5000` locally / Render sets it | Server port |

## License

MIT — free to use, modify, and deploy.
