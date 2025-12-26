import json
from pathlib import Path
import sys
from typing import Dict, Any, List

REPO_ROOT = Path(__file__).resolve().parents[2]
DURUM_PATH = REPO_ROOT / "DURUM.json"
PROJECTS_DIR = REPO_ROOT / "projects"
PRESETS_DIR = REPO_ROOT / "configs" / "presets"


def load_json(path: Path) -> Dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise RuntimeError(f"File not found: {path}")
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Invalid JSON in {path}: {e}")


def save_json(path: Path, data: Dict[str, Any]) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def get_active_project() -> str:
    durum = load_json(DURUM_PATH)
    ap = durum.get("project_state", {}).get("active_project")
    if not ap:
        raise RuntimeError("active_project is empty in DURUM.json")
    return ap


def resolve_shot_paths(project: str, shot_id: str, version: str) -> Dict[str, Path]:
    shot_base = PROJECTS_DIR / project / "shots" / shot_id
    if not shot_base.exists():
        raise RuntimeError(f"Shot not found: {shot_base}")

    input_json = shot_base / "input.json"
    output_base = shot_base / "outputs" / version
    frames_dir = output_base / "frames"
    qc_json = output_base / "qc.json"

    return {
        "shot_base": shot_base,
        "input_json": input_json,
        "output_base": output_base,
        "frames_dir": frames_dir,
        "qc_json": qc_json,
    }


def find_latest_version(project: str, shot_id: str) -> str:
    outputs = PROJECTS_DIR / project / "shots" / shot_id / "outputs"
    if not outputs.exists():
        raise RuntimeError(f"No outputs dir: {outputs}")
    versions = sorted([p.name for p in outputs.iterdir() if p.is_dir() and p.name.startswith("v") and len(p.name) == 5])
    if not versions:
        raise RuntimeError(f"No versions in: {outputs}")
    return versions[-1]


def read_presets_from_shotlist(project: str, shot_id: str) -> Dict[str, str]:
    shotlist = load_json(PROJECTS_DIR / project / "plan" / "shotlist.json")
    shots = shotlist.get("shots", [])
    for s in shots:
        if s.get("shot_id") == shot_id:
            return s.get("presets", {})
    raise RuntimeError(f"Shot presets not found in shotlist.json for {shot_id}")


def load_preset(kind: str, preset_id: str) -> Dict[str, Any]:
    path = PRESETS_DIR / kind / f"{preset_id}.json"
    # our preset files are named by id? currently cam_static_tripod.json etc (file name != id sometimes)
    # so we do a fallback search by reading all json files in the folder.
    if path.exists():
        return load_json(path)

    folder = PRESETS_DIR / kind
    if not folder.exists():
        raise RuntimeError(f"Preset folder not found: {folder}")

    for p in folder.glob("*.json"):
        data = load_json(p)
        if data.get("id") == preset_id:
            return data

    raise RuntimeError(f"Preset not found: kind={kind}, id={preset_id}")


def simulate_render(project: str, shot_id: str, version: str, qc_status: str) -> None:
    paths = resolve_shot_paths(project, shot_id, version)

    lock_path = paths["qc_json"].parent / "README.lock"
    if lock_path.exists():
        lock_text = lock_path.read_text(encoding="utf-8")
        if "FINAL=true" in lock_text:
            raise RuntimeError(
                f"Render blocked: {project}/{shot_id}/{version} is FINAL and immutable."
        )

    input_data = load_json(paths["input_json"])
    presets_ids = read_presets_from_shotlist(project, shot_id)

    cam = load_preset("camera", presets_ids.get("camera", ""))
    mot = load_preset("motion", presets_ids.get("motion", ""))
    lig = load_preset("lighting", presets_ids.get("lighting", ""))

    # ensure output folders exist
    paths["frames_dir"].mkdir(parents=True, exist_ok=True)

    # create one dummy frame
    frame_path = paths["frames_dir"] / "frame_00001.txt"
    frame_path.write_text(
        "\n".join(
            [
                "DUMMY FRAME (RENDER ADAPTER)",
                f"project: {project}",
                f"shot: {shot_id}",
                f"version: {version}",
                f"assets_json: {json.dumps(input_data.get('assets', {}), ensure_ascii=False)}",
                f"camera: {cam.get('id')}",
                f"motion: {mot.get('id')}",
                f"lighting: {lig.get('id')}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    # update qc
    qc = load_json(paths["qc_json"]) if paths["qc_json"].exists() else {"shot_id": shot_id, "version": version, "checks": []}
    qc["status"] = qc_status
    save_json(paths["qc_json"], qc)


def main(argv: List[str]) -> int:
    if len(argv) < 2:
        print("Usage: python tools/render/render_adapter.py <SHOT_ID> [VERSION] [STATUS]", file=sys.stderr)
        print("STATUS: rendered_with_issues | fixed", file=sys.stderr)
        return 2

    shot_id = argv[1]
    project = get_active_project()
    version = argv[2] if len(argv) >= 3 else find_latest_version(project, shot_id)

    qc_status = argv[3] if len(argv) >= 4 else "rendered_with_issues"
    if qc_status not in ("rendered_with_issues", "fixed"):
        print("ERROR: qc_status must be rendered_with_issues or fixed", file=sys.stderr)
        return 2

    try:
        simulate_render(project, shot_id, version, qc_status)
        print(f"Simulated render: project={project} shot={shot_id} version={version} status={qc_status}")
        return 0
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
