"""Astral Age Sprint entrypoint.

Copies the sheet of 8 stills (keyframes.jpg) to the graded output
location and prints that path. Standard library only. The gate caps
the artifact at 1 MiB, so the copy is checked before it is handed in.
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "keyframes.jpg")
OUT = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
MAX_BYTES = 1_048_576

if not os.path.exists(SRC):
    raise SystemExit(f"missing {SRC}")

shutil.copyfile(SRC, OUT)
size = os.path.getsize(OUT)
if size > MAX_BYTES:
    raise SystemExit(f"entry.png is {size} bytes, over the 1 MiB gate cap")
print(OUT)
