#!/usr/bin/env python3
"""Drag-and-drop transcode queue for NETINT Quadra VPUs."""
import json
import logging
import os
import queue
import shutil
import subprocess
import threading
import time
import uuid
from collections import deque
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory

BASE = Path(__file__).parent
DATA = Path(os.environ.get("DATA_DIR", BASE / "data"))
UPLOADS, OUTPUTS, LOGS, JOBS = DATA / "uploads", DATA / "outputs", DATA / "logs", DATA / "jobs"
MAX_JOBS = int(os.environ.get("MAX_JOBS", 4))
FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "ffprobe")
NI_RSRC_MON = os.environ.get("NI_RSRC_MON", "ni_rsrc_mon")
STATS_INTERVAL = 2  # seconds between samples

HEIGHTS = {"original": None, "2160": 2160, "1440": 1440, "1080": 1080, "720": 720, "480": 480}
QUALITY_KBPS = {"high": 8000, "medium": 5000, "low": 3000}  # H.264 bitrate at 1080p
CODECS = {  # encoder, bitrate factor vs H.264
    "h264": ("h264_ni_quadra_enc", 1.0),
    "h265": ("h265_ni_quadra_enc", 0.6),
    "av1": ("av1_ni_quadra_enc", 0.5),
}
DECODERS = {"h264": "h264_ni_quadra_dec", "hevc": "h265_ni_quadra_dec", "vp9": "vp9_ni_quadra_dec"}
CONTAINERS = ("mp4", "mkv")
MP4_AUDIO = {"aac", "ac3", "eac3", "mp3", "alac"}  # copied as-is; others become AAC
TEXT_SUBS = {"subrip", "ass", "ssa", "mov_text", "webvtt", "text"}  # MP4 keeps these as mov_text

app = Flask(__name__, static_folder=None)
jobs, procs, lock, work = {}, {}, threading.Lock(), queue.Queue()
stats = deque(maxlen=60)  # 2 minutes of samples


def save(job):
    """Persist a job so it survives restarts."""
    path = JOBS / f"{job['id']}.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({k: v for k, v in job.items() if k not in ("fps", "speed")}))
    tmp.replace(path)


def update(job_id, **fields):
    with lock:
        if job_id in jobs:
            jobs[job_id].update(fields)
            if "state" in fields:
                save(jobs[job_id])


def probe(path):
    out = subprocess.run(
        [FFPROBE, "-v", "error",
         "-show_entries", "stream=index,codec_type,codec_name,width,height,channels:format=duration",
         "-of", "json", str(path)],
        capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    return d["streams"], float(d["format"].get("duration") or 0)


def build_cmd(job, src, dst, streams):
    video = next(s for s in streams if s["codec_type"] == "video")
    codec, w, h = video["codec_name"], video["width"], video["height"]
    enc, factor = CODECS[job["codec"]]
    target = HEIGHTS[job["resolution"]]
    out_w, out_h = w, h
    if target and target < h:  # never upscale
        out_w, out_h = round(w * target / h / 2) * 2, target
    kbps = int(QUALITY_KBPS[job["quality"]] * factor * out_w * out_h / (1920 * 1080))

    cmd = [FFMPEG, "-nostdin", "-hide_banner", "-y", "-nostats", "-progress", "pipe:1"]
    if codec in DECODERS:  # keep frames on the card
        cmd += ["-c:v", DECODERS[codec], "-xcoder-params", "out=hw", "-i", str(src)]
        scaler = "ni_quadra_scale"
    else:  # CPU decode fallback
        cmd += ["-i", str(src)]
        scaler = "scale"
    if (out_w, out_h) != (w, h):
        cmd += ["-vf", f"{scaler}={out_w}:{out_h}"]
    cmd += ["-map", "0:v:0", "-map", "0:a?", "-c:v", enc, "-b:v", f"{kbps}k", "-c:a", "copy"]

    if job["container"] == "mkv":  # takes any audio/subtitle codec
        cmd += ["-map", "0:s?", "-c:s", "copy"]
    else:  # MP4 that QuickTime can play
        if job["codec"] == "h265":
            cmd += ["-tag:v", "hvc1"]
        audio = [s for s in streams if s["codec_type"] == "audio"]
        for i, a in enumerate(audio):
            if a["codec_name"] not in MP4_AUDIO:
                cmd += [f"-c:a:{i}", "aac", f"-b:a:{i}", f"{64 * a.get('channels', 2)}k"]
        for sub in (s for s in streams if s["codec_type"] == "subtitle"):
            if sub["codec_name"] in TEXT_SUBS:  # bitmap subtitles can't go in MP4
                cmd += ["-map", f"0:{sub['index']}"]
        cmd += ["-c:s", "mov_text"]
    return cmd + [str(dst)], out_h


def run(job_id):
    job = jobs[job_id]
    src = UPLOADS / job_id
    update(job_id, state="starting")  # probing source
    try:
        streams, duration = probe(src)
        if job_id not in jobs:  # cancelled while probing
            return
        out_dir = OUTPUTS / job_id
        out_dir.mkdir(parents=True, exist_ok=True)
        video = next(s for s in streams if s["codec_type"] == "video")
        h = video["height"]
        label = f"{min(h, HEIGHTS[job['resolution']] or h)}p"
        output = f"{Path(job['name']).stem} - {label}.{job['container']}"  # Jellyfin multi-version naming
        cmd, _ = build_cmd(job, src, out_dir / output, streams)
        update(job_id, state="running", started=time.time(), output=output,
               source=f"{video['codec_name']} {video['width']}x{h}")

        with open(LOGS / f"{job_id}.log", "w") as log:
            log.write(" ".join(cmd) + "\n\n")
            log.flush()
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=log, text=True)
            procs[job_id] = p
            for line in p.stdout:
                k, _, v = line.strip().partition("=")
                if k == "out_time_us" and v.isdigit() and duration:
                    update(job_id, progress=min(100.0, int(v) / 1e6 / duration * 100))
                elif k == "fps":
                    update(job_id, fps=v)
                elif k == "speed":
                    update(job_id, speed=v.strip())
            rc = p.wait()
        procs.pop(job_id, None)

        if jobs.get(job_id, {}).get("state") == "cancelled":
            return
        if rc == 0:
            update(job_id, state="done", progress=100.0, finished=time.time(),
                   output_size=(out_dir / output).stat().st_size)
            remove_source(job_id)
        else:  # keep source for retry
            update(job_id, state="failed", error=f"ffmpeg exited {rc}, see log")
    except subprocess.CalledProcessError as e:  # ffprobe
        update(job_id, state="failed", error=f"ffprobe failed: {e.stderr.strip() or e.returncode}")
    except Exception as e:
        update(job_id, state="failed", error=str(e))


def cpu_times():
    with open("/proc/stat") as f:
        vals = [int(v) for v in f.readline().split()[1:]]
    return sum(vals), vals[3] + vals[4]  # total, idle + iowait


def cpu_temp():
    try:
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            return round(int(f.read()) / 1000, 1)
    except OSError:
        return None


def vpu_stats():
    try:
        out = subprocess.run([NI_RSRC_MON], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return {}
    result, section, header = {}, "device", None
    for line in out.splitlines():
        cols = line.split()
        if not cols:
            continue
        if cols[0] == "Num":  # e.g. "Num decoders: 1"
            section, header = cols[1].rstrip(":"), None
        elif cols[0] == "INDEX":
            header = cols
        elif header and cols[0].isdigit():
            row = dict(zip(header, cols))
            if section == "device" and row.get("TEMP", "").isdigit():
                result["vpu_temp"] = int(row["TEMP"])
            elif row.get("LOAD", "").isdigit():
                result[section] = max(result.get(section, 0), int(row["LOAD"]))
    return result


def sampler():
    prev = cpu_times()
    while True:
        time.sleep(STATS_INTERVAL)
        cur = cpu_times()
        total, idle = cur[0] - prev[0], cur[1] - prev[1]
        prev = cur
        sample = {"t": time.time(), "cpu": round(100 * (1 - idle / total), 1) if total else 0,
                  "cpu_temp": cpu_temp(), **vpu_stats()}
        with lock:
            stats.append(sample)


def worker():
    while True:
        job_id = work.get()
        if jobs.get(job_id, {}).get("state") == "queued":
            run(job_id)


@app.get("/")
def index():
    return send_from_directory(BASE, "index.html")


def parse_opts(args):
    opts = {k: args.get(k) for k in ("resolution", "quality", "codec")}
    opts["container"] = args.get("container", "mp4")
    if (opts["resolution"] not in HEIGHTS or opts["quality"] not in QUALITY_KBPS
            or opts["codec"] not in CODECS or opts["container"] not in CONTAINERS):
        abort(400, "bad options")
    return opts


def remove_source(job_id):
    (UPLOADS / job_id).unlink(missing_ok=True)


def add_job(job_id, name, size, opts):
    with lock:
        jobs[job_id] = {"id": job_id, "name": name, "size": size, "state": "queued",
                        "progress": 0.0, "created": time.time(), **opts}
        save(jobs[job_id])
    work.put(job_id)
    return jsonify(jobs[job_id])


def held_entry(job_id, name, size, created=None):
    """List entry for an upload that isn't queued: complete ("uploaded") or "partial"."""
    got = (UPLOADS / job_id).stat().st_size
    return {"id": job_id, "name": name, "size": size, "created": created or time.time(),
            "state": "uploaded" if got == size else "partial",
            "progress": got / size * 100 if size else 0.0}


def hold(job_id, name, size, created=None):
    with lock:
        jobs[job_id] = held_entry(job_id, name, size, created)
        save(jobs[job_id])


def load_jobs():
    """Restore jobs saved before a restart."""
    for legacy in UPLOADS.glob("*.json"):  # upload metadata from older versions
        m = json.loads(legacy.read_text())
        save({"id": legacy.stem, "state": "partial", "created": legacy.stat().st_mtime, **m})
        legacy.unlink()
    for f in JOBS.glob("*.json"):
        job = json.loads(f.read_text())
        job_id = job["id"]
        if job["state"] == "done":
            out = OUTPUTS / job_id / job.get("output", "")
            keep = out.is_file()
            if keep:
                job.setdefault("output_size", out.stat().st_size)
        else:
            keep = (UPLOADS / job_id).is_file()
        if not keep:
            f.unlink()
        elif job["state"] in ("uploading", "partial", "uploaded"):
            hold(job_id, job["name"], job["size"], job["created"])
        else:
            if job["state"] in ("queued", "starting", "running"):
                job.update(state="failed", error="interrupted by restart")
            jobs[job_id] = job
            save(job)


@app.put("/api/upload")
def upload():
    a = request.args
    opts = parse_opts(a)
    name, size, offset = Path(a.get("name", "video")).name, int(a.get("size", -1)), int(a.get("offset", 0))
    job_id = a.get("id")
    if job_id:  # resume a partial upload
        with lock:
            job = jobs.get(job_id)
            if (not job or job["state"] != "partial"
                    or (UPLOADS / job_id).stat().st_size != offset):
                abort(409, "can't resume")
            jobs.pop(job_id)  # hidden while uploading
    else:
        job_id, offset = uuid.uuid4().hex[:8], 0
        save({"id": job_id, "name": name, "size": size, "state": "uploading", "created": time.time()})

    try:
        with open(UPLOADS / job_id, "ab" if offset else "wb") as f:  # stream to disk; /tmp may be RAM-backed
            while chunk := request.stream.read(1 << 20):
                f.write(chunk)
    except Exception:  # client disconnected
        pass
    if (UPLOADS / job_id).stat().st_size == size:
        return add_job(job_id, name, size, opts)
    hold(job_id, name, size)
    abort(400, "incomplete upload")


@app.post("/api/jobs/<job_id>/retry")
def retry(job_id):
    """Requeue a failed or held upload with the given options."""
    opts = parse_opts(request.args)
    with lock:
        job = jobs.get(job_id)
    if not job or job["state"] not in ("failed", "uploaded") or not (UPLOADS / job_id).is_file():
        abort(409)
    shutil.rmtree(OUTPUTS / job_id, ignore_errors=True)
    (LOGS / f"{job_id}.log").unlink(missing_ok=True)
    return add_job(job_id, job["name"], job["size"], opts)


@app.post("/api/prepare")
def prepare():
    """Before uploading: requeue a kept copy of this file, or say where to resume a partial one."""
    name, size = Path(request.args.get("name", "")).name, int(request.args.get("size", -1))
    with lock:
        job = next((j for j in jobs.values() if j["name"] == name and j.get("size") == size
                    and j["state"] in ("failed", "uploaded", "partial")), None)
    if not job:
        abort(404)
    if job["state"] == "partial":
        return jsonify(id=job["id"], offset=(UPLOADS / job["id"]).stat().st_size)
    return retry(job["id"])


@app.get("/api/status")
def status():
    with lock:
        return jsonify(jobs=sorted(jobs.values(), key=lambda j: j["created"], reverse=True),
                       stats=list(stats))


@app.delete("/api/jobs/<job_id>")
def delete_job(job_id):
    with lock:
        job = jobs.pop(job_id, None)
    if not job:
        abort(404)
    job["state"] = "cancelled"
    if p := procs.get(job_id):
        p.terminate()
    remove_source(job_id)
    shutil.rmtree(OUTPUTS / job_id, ignore_errors=True)
    (LOGS / f"{job_id}.log").unlink(missing_ok=True)
    (JOBS / f"{job_id}.json").unlink(missing_ok=True)
    return "", 204


@app.get("/download/<job_id>")
def download(job_id):
    job = jobs.get(job_id) or abort(404)
    return send_from_directory(OUTPUTS / job_id, job["output"], as_attachment=True)


@app.get("/logs/<job_id>")
def logs(job_id):
    return send_from_directory(LOGS, f"{job_id}.log", mimetype="text/plain")


if __name__ == "__main__":
    for d in (UPLOADS, OUTPUTS, LOGS, JOBS):
        d.mkdir(parents=True, exist_ok=True)
    load_jobs()
    logging.getLogger("werkzeug").addFilter(lambda r: "/api/status" not in r.getMessage())
    threading.Thread(target=sampler, daemon=True).start()
    for _ in range(MAX_JOBS):
        threading.Thread(target=worker, daemon=True).start()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)), threaded=True)
