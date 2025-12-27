from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PROJECTS = REPO / "projects"

def load_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))

def is_final(lock_path: Path) -> bool:
    return lock_path.exists() and ("FINAL=true" in lock_path.read_text(encoding="utf-8"))

def ensure_final_dir(dir_path: Path, lock_name: str = "README.lock") -> None:
    lock = dir_path / lock_name
    if not is_final(lock):
        raise RuntimeError(f"Not FINAL: {dir_path}")

def run(cmd: list[str]) -> None:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or "ffmpeg failed")
    # keep stdout quiet

def mux_deliverable(project: str, shot_id: str, deliverable_version: str) -> Path:
    ddir = PROJECTS / project / "deliverables" / shot_id / deliverable_version
    if not ddir.exists():
        raise RuntimeError(f"Deliverable not found: {ddir}")

    manifest = load_json(ddir / "manifest.json")

    v_path = REPO / manifest["visual"]["path"]
    a_path = REPO / manifest["audio"]["path"]

    # sources must be FINAL
    ensure_final_dir(v_path)
    ensure_final_dir(a_path)

    # We don't have real frames/audio yet, so we generate placeholders and mux them.
    tmp_video = ddir / "_tmp_video.mp4"
    tmp_audio = ddir / "_tmp_audio.wav"
    out_mp4 = ddir / "output.mp4"

    # 3 seconds placeholder video (black) + label text
    label = f"{project} {shot_id} {deliverable_version}"
    # ffmpeg drawtext: escape characters that can break filter syntax
    label_safe = label.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")

    vf = (
        "drawtext="
        "font='Consolas':"
        f"text='{label_safe}':"
        "x=40:y=40:fontsize=48:fontcolor=white"
    )

    run([
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", "color=size=1920x1080:rate=24:color=black",
        "-vf", vf,
        "-t", "3",
        "-pix_fmt", "yuv420p",
        str(tmp_video),
    ])

    # 3 seconds placeholder audio (silence)
    run([
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", "anullsrc=r=48000:cl=stereo",
        "-t", "3",
        str(tmp_audio)
    ])

    # mux
    run([
        "ffmpeg", "-y",
        "-i", str(tmp_video),
        "-i", str(tmp_audio),
        "-c:v", "copy",
        "-c:a", "aac",
        "-shortest",
        str(out_mp4)
    ])

    # cleanup tmp files (optional)
    try:
        tmp_video.unlink(missing_ok=True)
        tmp_audio.unlink(missing_ok=True)
    except Exception:
        pass

    return out_mp4

def main(argv: list[str]) -> int:
    # usage: python tools/mux/muxer.py demo02 SH002 v0002
    try:
        if len(argv) < 4:
            print("Usage: python tools/mux/muxer.py demo02 SH002 v0002", file=sys.stderr)
            return 2
        project, shot_id, dver = argv[1], argv[2], argv[3]
        out = mux_deliverable(project, shot_id, dver)
        print(f"Muxed: {out}")
        return 0
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
