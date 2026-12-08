#!/usr/bin/env python3
"""Build video.mp4 for the Astral Age Sprint bounty.

Story: an 80s New Age space-magic fantasy pilot. A hooded traveller
crosses a chrome plain under a nebula sky, wakes a crystal monolith,
steps through a star gate, and returns beneath the sigil crown.

Pipeline (all original, nothing borrowed):
  1. shots/shot-0.jpg .. shot-7.jpg (generated keyframe images, one per
     shot) each become a 6.5 s clip with a slow Ken Burns zoom.
  2. The 8 clips join with 0.5 s crossfades -> 48.5 s total.
  3. A procedural synth-pad bed is synthesised from sine oscillators
     (A-minor add9 over a sub drone, slow tremolo, echo) — no audio
     is sampled or copied from anywhere.
  4. Output: video.mp4, 1080x1920, H.264 + AAC, 24 fps.

Run:  python3 make_video.py        (from the repository root)
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SHOTS_DIR = os.path.join(ROOT, "shots")
OUT = os.path.join(ROOT, "video.mp4")
TMP = "/tmp/astral-build"

N_SHOTS = 8
CLIP = 6.5            # seconds per shot
FADE = 0.5            # crossfade seconds between shots
FPS = 24
WIDTH, HEIGHT = 1080, 1920
FRAMES = int(CLIP * FPS)          # 156 frames per clip
TOTAL = N_SHOTS * CLIP - (N_SHOTS - 1) * FADE   # 48.5 s

# A-minor add9 pad over a sub drone (Hz): A1, A2, C3, E3, B3, E4.
PAD_FREQS = [55.0, 110.0, 130.81, 164.81, 246.94, 329.63]


def run(cmd, what):
    print(">", " ".join(cmd[:6]), "...", flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-3000:], file=sys.stderr)
        raise SystemExit(f"ffmpeg failed while {what}")
    return r


def shot_clip(i):
    """Render one shot image into a 6.5 s zooming clip."""
    src = os.path.join(SHOTS_DIR, f"shot-{i}.jpg")
    dst = os.path.join(TMP, f"clip-{i}.mp4")
    if (os.path.exists(dst)
            and os.path.getmtime(dst) > os.path.getmtime(src)):
        print(f"clip {i} up to date, skipping", flush=True)
        return dst
    if i % 2 == 0:
        zoom = f"1+0.07*on/{FRAMES - 1}"        # slow push in
    else:
        zoom = f"1.07-0.07*on/{FRAMES - 1}"     # slow pull out
    vf = (
        f"scale={WIDTH}:{HEIGHT},"
        f"zoompan=z='{zoom}':d={FRAMES}:"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"s={WIDTH}x{HEIGHT}:fps={FPS},format=yuv420p"
    )
    run([
        "ffmpeg", "-v", "error", "-y",
        "-i", src, "-vf", vf,
        "-frames:v", str(FRAMES),
        "-c:v", "libx264", "-crf", "18", "-preset", "medium",
        "-r", str(FPS), dst,
    ], f"rendering shot clip {i}")
    return dst


def assemble(clips):
    """Crossfade the clips and mix the synth-pad bed into video.mp4."""
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for c in clips:
        cmd += ["-i", c]
    for f in PAD_FREQS:
        cmd += ["-f", "lavfi", "-i",
                f"sine=frequency={f}:sample_rate=48000:duration={TOTAL:.2f}"]
    # xfade chain: offsets 6.0, 12.0, ... 42.0
    parts = []
    cur = "0:v"
    for i in range(1, N_SHOTS):
        offset = i * (CLIP - FADE)
        parts.append(
            f"[{cur}][{i}:v]xfade=transition=fade:duration={FADE}:"
            f"offset={offset:.1f}[x{i}]"
        )
        cur = f"x{i}"
    # pad bed: average the six sines, breathe, echo, fade in/out
    a_in = "".join(f"[{N_SHOTS + k}:a]" for k in range(len(PAD_FREQS)))
    parts.append(
        f"{a_in}amix=inputs={len(PAD_FREQS)}:normalize=1,"
        f"tremolo=f=0.1:d=0.4,lowpass=f=900,"
        f"aecho=0.8:0.7:60|120:0.3|0.2,volume=0.8,"
        f"afade=t=in:st=0:d=3,afade=t=out:st={TOTAL - 3:.2f}:d=3[aout]"
    )
    cmd += ["-filter_complex", ";".join(parts),
            "-map", f"[{cur}]", "-map", "[aout]",
            "-c:v", "libx264", "-crf", "20", "-preset", "medium",
            "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart", "-t", f"{TOTAL:.2f}", OUT]
    run(cmd, "assembling video.mp4")


def main():
    os.makedirs(TMP, exist_ok=True)
    for i in range(N_SHOTS):
        if not os.path.exists(os.path.join(SHOTS_DIR, f"shot-{i}.jpg")):
            raise SystemExit(f"missing shots/shot-{i}.jpg")
    clips = [shot_clip(i) for i in range(N_SHOTS)]
    assemble(clips)
    print(OUT)
    print(f"done: {N_SHOTS} shots, {TOTAL:.1f}s, {WIDTH}x{HEIGHT}")


if __name__ == "__main__":
    main()
