from __future__ import annotations
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PROJECTS = REPO / "projects"

def load_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))

def save_json(p: Path, obj: dict) -> None:
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def find_latest_visual_version(project: str, shot_id: str) -> str:
    outputs_dir = PROJECTS / project / "shots" / shot_id / "outputs"
    if not outputs_dir.exists():
        raise RuntimeError(f"No outputs dir: {outputs_dir}")
    versions = sorted([
        d.name for d in outputs_dir.iterdir()
        if d.is_dir() and d.name.startswith("v") and len(d.name) == 5 and d.name[1:].isdigit()
    ])
    if not versions:
        raise RuntimeError(f"No visual versions found: {outputs_dir}")
    return versions[-1]

def ensure_visual_is_final(project: str, shot_id: str, visual_version: str) -> None:
    lock_path = PROJECTS / project / "shots" / shot_id / "outputs" / visual_version / "README.lock"
    if not lock_path.exists():
        raise RuntimeError(f"README.lock not found: {lock_path}")
    txt = lock_path.read_text(encoding="utf-8")
    if "FINAL=true" not in txt:
        raise RuntimeError(f"Visual is not FINAL: {project}/{shot_id}/{visual_version}")

def init_audio_version(project: str, shot_id: str, audio_version: str) -> Path:
    base = PROJECTS / project / "shots" / shot_id / "audio" / audio_version
    base.mkdir(parents=True, exist_ok=True)
    return base

def simulate_audio(project: str, shot_id: str, audio_version: str, status: str) -> None:
    visual_version = find_latest_visual_version(project, shot_id)
    ensure_visual_is_final(project, shot_id, visual_version)

    out_dir = init_audio_version(project, shot_id, audio_version)

    lock_path = out_dir / "README.lock"
    if lock_path.exists() and "FINAL=true" in lock_path.read_text(encoding="utf-8"):
        raise RuntimeError(f"Audio blocked: {project}/{shot_id}/{audio_version} is FINAL and immutable.")

    qc_path = out_dir / "audio_qc.json"
    qc = load_json(qc_path) if qc_path.exists() else {
        "shot_id": shot_id,
        "audio_version": audio_version,
        "status": "not_started",
        "checks": []
    }
    qc["status"] = status
    qc["ref_visual_version"] = visual_version
    save_json(qc_path, qc)

    stem = out_dir / "mix_stem.txt"
    stem.write_text(
        "\n".join([
            "DUMMY AUDIO (AUDIO ADAPTER)",
            f"project: {project}",
            f"shot: {shot_id}",
            f"audio_version: {audio_version}",
            f"ref_visual_version: {visual_version}",
            f"status: {status}",
        ]) + "\n",
        encoding="utf-8"
    )

    print(f"Simulated audio: project={project} shot={shot_id} audio={audio_version} ref_visual={visual_version} status={status}")
    
def main(argv: list[str]) -> int:
    try:
        if len(argv) < 5:
            print("Usage: python tools/audio/audio_adapter.py SH002 v0001 dialog_generated demo02", file=sys.stderr)
            return 1

        shot_id = argv[1]
        audio_ver = argv[2]
        status = argv[3]
        project = argv[4]

        simulate_audio(project, shot_id, audio_ver, status)
        return 0
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
