import hashlib
import json
from pathlib import Path
import subprocess
import sys


video = Path(sys.argv[1])
probe = json.loads(subprocess.check_output([
    "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-show_format",
    "-of", "json", str(video),
], text=True))
stream = probe["streams"][0]
duration = float(probe["format"]["duration"])
assert stream["codec_name"] == "h264", stream["codec_name"]
assert 30 <= duration <= 60, f"Expected 30–60 seconds, got {duration:.2f} seconds"
assert stream["height"] > stream["width"] >= 600, "Expected a portrait simulator recording"

# Decode the full source and compare low-resolution grayscale frames sampled twice per second.
width, height = 96, 160
pixel_count = width * height
raw = subprocess.check_output([
    "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(video), "-map", "0:v:0",
    "-vf", f"fps=2,scale={width}:{height},format=gray", "-c:v", "rawvideo", "-threads", "1",
    "-f", "rawvideo", "-",
])
assert len(raw) % pixel_count == 0, "Incomplete decoded frame"
frames = [raw[index:index + pixel_count] for index in range(0, len(raw), pixel_count)]
changes = []
for index, (before, after) in enumerate(zip(frames, frames[1:]), start=1):
    delta = sum(abs(old - new) for old, new in zip(before, after)) / pixel_count
    if delta >= 3:
        changes.append({"seconds": index / 2, "mean_absolute_gray_delta": round(delta, 2)})
assert len(frames) >= 59, "Too few decoded samples"
assert len(changes) >= 3, "Too few visually distinct transitions"

digest = hashlib.sha256()
with video.open("rb") as file:
    for chunk in iter(lambda: file.read(1024 * 1024), b""):
        digest.update(chunk)

print(json.dumps({
    "file": video.name,
    "bytes": video.stat().st_size,
    "sha256": digest.hexdigest(),
    "duration_seconds": duration,
    "codec": stream["codec_name"],
    "pixel_format": stream["pix_fmt"],
    "width": stream["width"],
    "height": stream["height"],
    "avg_frame_rate": stream["avg_frame_rate"],
    "decoded_sample_count": len(frames),
    "distinct_transitions": changes,
}, indent=2))
