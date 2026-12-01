# Quadra Transcoder

Drag-and-drop web UI for transcoding video on a NETINT Quadra VPU (tested on a Pi CM5 with a Quadra T2A; see [#826](https://github.com/geerlingguy/raspberry-pi-pcie-devices/issues/826)).

Drop files on the page, pick resolution, quality and codec, and they're uploaded, queued, and transcoded on the card with live progress. Outputs are MKV named for Jellyfin's multi-version support, e.g. `Movie (2020) - 1080p.mkv`.

## Requirements

- libxcoder and NETINT's FFmpeg fork installed (`ffmpeg -encoders | grep ni_quadra` lists the encoders), at versions matching the card's firmware
- `ffprobe`: NETINT's build doesn't include it, so install it with `sudo apt install -y ffmpeg` (the NETINT `ffmpeg` in `/usr/local/bin` still takes precedence)
- Python 3 with Flask: `sudo apt install -y python3-flask`

## Run

```bash
sudo init_rsrc
sudo python3 app.py
```

Open `http://<pi>:8080`.

Runs as root because `init_rsrc` creates root-owned lock files in `/dev/shm` and the card is a root-owned NVMe device. To run as a regular user, run `init_rsrc` as that user and grant it access to `/dev/nvme0n1`.

Environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `MAX_JOBS` | `4` | Concurrent transcodes (4 saturates one Quadra chip with 4K input) |
| `DATA_DIR` | `./data` | Uploads, outputs, and logs |
| `PORT` | `8080` | HTTP port |
| `FFMPEG` / `FFPROBE` / `NI_RSRC_MON` | `ffmpeg` / `ffprobe` / `ni_rsrc_mon` | Binary paths |

## Run as a service

`/etc/systemd/system/quadra-transcoder.service`:

```ini
[Unit]
Description=Quadra Transcoder
After=network-online.target

[Service]
WorkingDirectory=/home/jgeerling/quadra-transcoder
ExecStartPre=/usr/local/bin/init_rsrc
ExecStart=/usr/bin/python3 app.py
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now quadra-transcoder
```

## How it works

- Uploads stream straight to `DATA_DIR/uploads` (no temp files, since `/tmp` may be RAM-backed).
- H.264, HEVC and VP9 sources are decoded, scaled and encoded entirely on the card. Other codecs decode and scale on the CPU (slower).
- Never upscales. Bitrate scales with output pixel count from an H.264 1080p baseline (High 8, Medium 5, Low 3 Mbps), reduced for H.265 (0.6×) and AV1 (0.5×).
- Audio and subtitle tracks are copied untouched.
- Each job's FFmpeg command and output is viewable via its **Log** link.
- A stats bar shows CPU and VPU load (2-minute sparklines) and temperature, with VPU data from `ni_rsrc_mon`. The page polls every 5 seconds.
- Sources are deleted after a successful transcode. Failed jobs keep their source and can be retried with the current settings; dropping the same file again (matching name and size) also requeues it without re-uploading.
- Interrupted uploads are kept as partial; dropping the same file again resumes where it left off.
- Uploads left in `DATA_DIR/uploads` (e.g. after a restart) are listed on startup, ready to retry or remove. Job history itself is in memory, so finished jobs aren't relisted after a restart. Finished files stay in `DATA_DIR/outputs`.

No authentication; run it on a trusted network only.
