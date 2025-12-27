import argparse
import json
import os
from pathlib import Path
import sys
import subprocess
import shutil


REPO_ROOT = Path(__file__).resolve().parents[2]
DURUM_PATH = REPO_ROOT / "DURUM.json"
DEFAULT_PROJECTS_DIR = REPO_ROOT / "projects"


def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"ERROR: File not found: {path}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON in {path}: {e}", file=sys.stderr)
        sys.exit(1)


def save_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def get_active_project(durum: dict) -> str:
    ps = durum.get("project_state", {})
    ap = ps.get("active_project")
    if not ap:
        print("ERROR: active_project is null/empty in DURUM.json", file=sys.stderr)
        sys.exit(1)
    return ap

def find_latest_version(project: str, shot_id: str) -> str:
    """
    Return latest version folder name like 'v0002' under:
    projects/<project>/shots/<shot_id>/outputs/
    """
    outputs = DEFAULT_PROJECTS_DIR / project / "shots" / shot_id / "outputs"
    if not outputs.exists():
        print(f"ERROR: outputs folder not found: {outputs}", file=sys.stderr)
        sys.exit(1)

    versions = sorted([
        p.name for p in outputs.iterdir()
        if p.is_dir() and p.name.startswith("v") and len(p.name) == 5 and p.name[1:].isdigit()
    ])

    if not versions:
        print(f"ERROR: no versions found in: {outputs}", file=sys.stderr)
        sys.exit(1)

    return versions[-1]

def cmd_status(_: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    focus = durum.get("current_focus", {})
    print("CINEV1 STATUS")
    print(f"- repo: {REPO_ROOT}")
    print(f"- active_project: {durum.get('project_state', {}).get('active_project')}")
    print(f"- phase: {focus.get('phase')}")
    print(f"- milestone: {focus.get('milestone')}")


def cmd_list_shots(_: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)
    shots_dir = DEFAULT_PROJECTS_DIR / project / "shots"
    if not shots_dir.exists():
        print(f"ERROR: shots dir not found: {shots_dir}", file=sys.stderr)
        sys.exit(1)

    shots = sorted([p.name for p in shots_dir.iterdir() if p.is_dir() and p.name.startswith("SH")])
    if not shots:
        print("(no shots)")
        return
    for s in shots:
        print(s)


def bump_version(shot_id: str) -> Path:
    # Pure Python version bump (no PowerShell dependency)
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)

    shot_base = DEFAULT_PROJECTS_DIR / project / "shots" / shot_id
    if not shot_base.exists():
        raise RuntimeError(f"Shot not found: {shot_base}")

    outputs = shot_base / "outputs"
    outputs.mkdir(parents=True, exist_ok=True)

    versions = sorted([p.name for p in outputs.iterdir() if p.is_dir() and p.name.startswith("v") and len(p.name) == 5])
    if not versions:
        raise RuntimeError(f"No existing versions found in: {outputs}")

    last = versions[-1]  # e.g. v0002
    last_num = int(last[1:])
    new_ver = f"v{last_num+1:04d}"

    new_path = outputs / new_ver
    frames = new_path / "frames"
    frames.mkdir(parents=True, exist_ok=True)

    (new_path / "README.lock").write_text(
        f"{new_ver} is created because previous versions are immutable.\nDo not edit older versions.\n",
        encoding="utf-8",
    )
    (new_path / "qc.json").write_text(
        json.dumps(
            {"shot_id": shot_id, "version": new_ver, "status": "not_rendered", "checks": []},
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    return new_path


def cmd_bump(args: argparse.Namespace) -> None:
    try:
        created = bump_version(args.shot_id)
        print(f"Created: {created}")
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_set_focus(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    durum.setdefault("current_focus", {})
    durum["current_focus"]["phase"] = args.phase
    durum["current_focus"]["milestone"] = args.milestone
    save_json(DURUM_PATH, durum)
    print("Updated DURUM.json current_focus.")

def cmd_list_versions(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)
    shot_base = DEFAULT_PROJECTS_DIR / project / "shots" / args.shot_id
    outputs = shot_base / "outputs"
    if not outputs.exists():
        print("(no outputs)")
        return

    versions = sorted([p.name for p in outputs.iterdir() if p.is_dir() and p.name.startswith("v") and len(p.name) == 5])
    if not versions:
        print("(no versions)")
        return
    for v in versions:
        print(v)


def cmd_qc_set(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)

    qc_path = DEFAULT_PROJECTS_DIR / project / "shots" / args.shot_id / "outputs" / args.version / "qc.json"
    qc = load_json(qc_path)

    qc["status"] = args.status
    save_json(qc_path, qc)
    print(f"Updated: {qc_path}")

def cmd_list_projects(_: argparse.Namespace) -> None:
    if not DEFAULT_PROJECTS_DIR.exists():
        print("(no projects)")
        return
    projects = sorted([p.name for p in DEFAULT_PROJECTS_DIR.iterdir() if p.is_dir()])
    for p in projects:
        print(p)


def cmd_set_active(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    proj = args.project_name
    proj_dir = DEFAULT_PROJECTS_DIR / proj
    if not proj_dir.exists():
        print(f"ERROR: project not found: {proj_dir}", file=sys.stderr)
        sys.exit(1)

    durum.setdefault("project_state", {})
    durum["project_state"]["active_project"] = proj
    save_json(DURUM_PATH, durum)
    print(f"Active project set: {proj}")

def init_outputs(project: str, shot_id: str) -> Path:
    shot_base = DEFAULT_PROJECTS_DIR / project / "shots" / shot_id
    if not shot_base.exists():
        raise RuntimeError(f"Shot not found: {shot_base}")

    v1 = shot_base / "outputs" / "v0001"
    frames = v1 / "frames"
    frames.mkdir(parents=True, exist_ok=True)

    (v1 / "README.lock").write_text(
        "v0001 is immutable. If changes are needed, create v0002.\n",
        encoding="utf-8",
    )

    qc_path = v1 / "qc.json"
    if not qc_path.exists():
        qc_path.write_text(
            json.dumps(
                {"shot_id": shot_id, "version": "v0001", "status": "not_rendered", "checks": []},
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
    return v1


def cmd_init_outputs(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)
    try:
        created = init_outputs(project, args.shot_id)
        print(f"Initialized: {created}")
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)

def cmd_finalize_shot(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)

    shot_id = args.shot_id
    latest = find_latest_version(project, shot_id)  # returns like "v0002"
    shot_base = DEFAULT_PROJECTS_DIR / project / "shots" / shot_id
    out_base = shot_base / "outputs" / latest

    qc_path = out_base / "qc.json"
    if not qc_path.exists():
        print(f"ERROR: qc.json not found: {qc_path}", file=sys.stderr)
        sys.exit(1)

    qc = load_json(qc_path)
    status = qc.get("status")

    if status != "fixed":
        print(f"ERROR: cannot finalize. {shot_id} {latest} status is '{status}', expected 'fixed'.", file=sys.stderr)
        sys.exit(1)

    lock_path = out_base / "README.lock"
    if not lock_path.exists():
        print(f"ERROR: README.lock not found: {lock_path}", file=sys.stderr)
        sys.exit(1)

    lock_text = lock_path.read_text(encoding="utf-8")
    if "FINAL=true" not in lock_text:
        lock_path.write_text(lock_text.rstrip() + "\nFINAL=true\n", encoding="utf-8")

    # Update global focus (minimal)
    durum.setdefault("current_focus", {})
    durum["current_focus"]["phase"] = "FAZ_3"
    durum["current_focus"]["milestone"] = "shot_finalized"
    save_json(DURUM_PATH, durum)

    print(f"Finalized: project={project} shot={shot_id} version={latest}")

def audio_versions(project: str, shot_id: str) -> list[str]:
    base = DEFAULT_PROJECTS_DIR / project / "shots" / shot_id / "audio"
    if not base.exists():
        return []
    return sorted([p.name for p in base.iterdir() if p.is_dir() and p.name.startswith("v") and len(p.name) == 5 and p.name[1:].isdigit()])


def cmd_audio_list_versions(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)
    vers = audio_versions(project, args.shot_id)
    if not vers:
        print("(no audio versions)")
        return
    for v in vers:
        print(v)


def cmd_audio_qc_set(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)

    qc_path = DEFAULT_PROJECTS_DIR / project / "shots" / args.shot_id / "audio" / args.version / "audio_qc.json"
    qc = load_json(qc_path)
    qc["status"] = args.status
    save_json(qc_path, qc)
    print(f"Updated: {qc_path}")


def cmd_audio_bump(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)

    base = DEFAULT_PROJECTS_DIR / project / "shots" / args.shot_id / "audio"
    base.mkdir(parents=True, exist_ok=True)

    vers = audio_versions(project, args.shot_id)
    if not vers:
        last_num = 0
    else:
        last_num = int(vers[-1][1:])

    new_ver = f"v{last_num+1:04d}"
    out_dir = base / new_ver
    out_dir.mkdir(parents=True, exist_ok=True)

    qc_path = out_dir / "audio_qc.json"
    if not qc_path.exists():
        save_json(qc_path, {"shot_id": args.shot_id, "audio_version": new_ver, "status": "not_started", "checks": []})

    print(f"Created: {out_dir}")

def cmd_finalize_audio(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)

    shot_id = args.shot_id
    vers = audio_versions(project, shot_id)
    if not vers:
        print(f"ERROR: no audio versions for {shot_id}", file=sys.stderr)
        sys.exit(1)

    latest = vers[-1]
    audio_dir = DEFAULT_PROJECTS_DIR / project / "shots" / shot_id / "audio" / latest

    qc_path = audio_dir / "audio_qc.json"
    if not qc_path.exists():
        print(f"ERROR: audio_qc.json not found: {qc_path}", file=sys.stderr)
        sys.exit(1)

    qc = load_json(qc_path)
    status = qc.get("status")
    if status != "fixed":
        print(f"ERROR: cannot finalize audio. {shot_id} {latest} status is '{status}', expected 'fixed'.", file=sys.stderr)
        sys.exit(1)

    lock_path = audio_dir / "README.lock"
    if not lock_path.exists():
        lock_path.write_text(f"{latest} audio is immutable.\n", encoding="utf-8")

    txt = lock_path.read_text(encoding="utf-8")
    if "FINAL=true" not in txt:
        lock_path.write_text(txt.rstrip() + "\nFINAL=true\n", encoding="utf-8")

    print(f"Finalized audio: project={project} shot={shot_id} audio_version={latest}")

def is_final_lock(lock_path: Path) -> bool:
    return lock_path.exists() and ("FINAL=true" in lock_path.read_text(encoding="utf-8"))

def latest_visual_version(project: str, shot_id: str) -> str:
    return find_latest_version(project, shot_id)

def latest_audio_version(project: str, shot_id: str) -> str:
    vers = audio_versions(project, shot_id)
    if not vers:
        print(f"ERROR: no audio versions for {shot_id}", file=sys.stderr)
        sys.exit(1)
    return vers[-1]

def deliverable_versions(project: str, shot_id: str) -> list[str]:
    base = DEFAULT_PROJECTS_DIR / project / "deliverables" / shot_id
    if not base.exists():
        return []
    return sorted([p.name for p in base.iterdir() if p.is_dir() and p.name.startswith("v") and len(p.name) == 5 and p.name[1:].isdigit()])

def latest_deliverable_version(project: str, shot_id: str) -> str:
    vers = deliverable_versions(project, shot_id)
    if not vers:
        print(f"ERROR: no deliverables for {shot_id}", file=sys.stderr)
        sys.exit(1)
    return vers[-1]
def cmd_deliverable_latest(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)
    v = latest_deliverable_version(project, args.shot_id)
    print(v)

def cmd_mux_latest(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)
    dver = latest_deliverable_version(project, args.shot_id)

    muxer = Path("tools") / "mux" / "muxer.py"
    if not muxer.exists():
        print(f"ERROR: muxer not found: {muxer}", file=sys.stderr)
        sys.exit(1)

    cmd = [sys.executable, str(muxer), project, args.shot_id, dver]
    res = subprocess.run(cmd)
    if res.returncode != 0:
        sys.exit(res.returncode)

def cmd_release_latest(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)
    dver = latest_deliverable_version(project, args.shot_id)

    tmp = argparse.Namespace(shot_id=args.shot_id, version=dver)
    cmd_release(tmp)

def next_deliverable_version(project: str, shot_id: str) -> str:
    vers = deliverable_versions(project, shot_id)
    if not vers:
        return "v0001"
    last = int(vers[-1][1:])
    return f"v{last+1:04d}"

def cmd_assemble(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)
    shot_id = args.shot_id

    v_vis = latest_visual_version(project, shot_id)
    vis_lock = DEFAULT_PROJECTS_DIR / project / "shots" / shot_id / "outputs" / v_vis / "README.lock"
    if not is_final_lock(vis_lock):
        print(f"ERROR: cannot assemble. visual {shot_id}/{v_vis} is not FINAL.", file=sys.stderr)
        sys.exit(1)

    v_aud = latest_audio_version(project, shot_id)
    aud_lock = DEFAULT_PROJECTS_DIR / project / "shots" / shot_id / "audio" / v_aud / "README.lock"
    if not is_final_lock(aud_lock):
        print(f"ERROR: cannot assemble. audio {shot_id}/{v_aud} is not FINAL.", file=sys.stderr)
        sys.exit(1)

    out_ver = next_deliverable_version(project, shot_id)
    out_dir = DEFAULT_PROJECTS_DIR / project / "deliverables" / shot_id / out_ver
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest = {
        "project": project,
        "shot_id": shot_id,
        "deliverable_version": out_ver,
        "visual": {"version": v_vis, "path": f"projects/{project}/shots/{shot_id}/outputs/{v_vis}"},
        "audio": {"version": v_aud, "path": f"projects/{project}/shots/{shot_id}/audio/{v_aud}"},
        "status": "packaged",
        "notes": "assembled by cine CLI (no real muxing yet)"
    }
    save_json(out_dir / "manifest.json", manifest)

    (out_dir / "package.txt").write_text(
        "\n".join([
            "DUMMY DELIVERABLE PACKAGE (CLI)",
            f"project: {project}",
            f"shot: {shot_id}",
            f"deliverable: {out_ver}",
            f"visual_ref: outputs/{v_vis} (FINAL)",
            f"audio_ref: audio/{v_aud} (FINAL)",
            "note: real muxing will be added later via ffmpeg",
        ]) + "\n",
        encoding="utf-8"
    )

    (out_dir / "README.lock").write_text(
        "\n".join([
            f"deliverable {out_ver} is immutable.",
            "sources:",
            f"- visual: projects/{project}/shots/{shot_id}/outputs/{v_vis} (FINAL)",
            f"- audio:  projects/{project}/shots/{shot_id}/audio/{v_aud} (FINAL)",
            "FINAL=true",
        ]) + "\n",
        encoding="utf-8"
    )

    print(f"Assembled: projects/{project}/deliverables/{shot_id}/{out_ver}")

def read_final_status(lock_path: Path) -> bool:
    return lock_path.exists() and ("FINAL=true" in lock_path.read_text(encoding="utf-8"))

def latest_visual(project: str, shot_id: str) -> dict:
    v = find_latest_version(project, shot_id)
    lock = DEFAULT_PROJECTS_DIR / project / "shots" / shot_id / "outputs" / v / "README.lock"
    return {"version": v, "final": read_final_status(lock)}

def latest_audio(project: str, shot_id: str) -> dict:
    vers = audio_versions(project, shot_id)
    if not vers:
        return {"version": None, "final": False}
    v = vers[-1]
    lock = DEFAULT_PROJECTS_DIR / project / "shots" / shot_id / "audio" / v / "README.lock"
    return {"version": v, "final": read_final_status(lock)}

def latest_deliverable(project: str, shot_id: str) -> dict:
    vers = deliverable_versions(project, shot_id)
    if not vers:
        return {"version": None}
    return {"version": vers[-1]}

def cmd_report(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)

    shots_dir = DEFAULT_PROJECTS_DIR / project / "shots"
    shots = sorted([p.name for p in shots_dir.iterdir() if p.is_dir()])

    report = {
        "project": project,
        "phase": durum.get("current_focus", {}).get("phase"),
        "milestone": durum.get("current_focus", {}).get("milestone"),
        "shots": {}
    }

    for shot in shots:
        report["shots"][shot] = {
            "visual": latest_visual(project, shot),
            "audio": latest_audio(project, shot),
            "deliverable": latest_deliverable(project, shot)
        }

    out = Path("reports") / f"{project}_report.json"
    save_json(out, report)
    print(f"Report written: {out}")

def cmd_mux(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)

    shot_id = args.shot_id
    dver = args.version

    muxer = Path("tools") / "mux" / "muxer.py"
    if not muxer.exists():
        print(f"ERROR: muxer not found: {muxer}", file=sys.stderr)
        sys.exit(1)

    cmd = [
        sys.executable,
        str(muxer),
        project,
        shot_id,
        dver
    ]

    res = subprocess.run(cmd)
    if res.returncode != 0:
        sys.exit(res.returncode)

def cmd_release(args: argparse.Namespace) -> None:
    durum = load_json(DURUM_PATH)
    project = get_active_project(durum)

    shot_id = args.shot_id
    dver = args.version

    # deliverable must exist
    ddir = DEFAULT_PROJECTS_DIR / project / "deliverables" / shot_id / dver
    if not ddir.exists():
        print(f"ERROR: deliverable not found: {ddir}", file=sys.stderr)
        sys.exit(1)

    # deliverable must be FINAL
    dlock = ddir / "README.lock"
    if not dlock.exists() or "FINAL=true" not in dlock.read_text(encoding="utf-8"):
        print(f"ERROR: deliverable is not FINAL: {ddir}", file=sys.stderr)
        sys.exit(1)

    # manifest must exist
    mpath = ddir / "manifest.json"
    if not mpath.exists():
        print(f"ERROR: manifest.json not found: {mpath}", file=sys.stderr)
        sys.exit(1)

    manifest = load_json(mpath)

    # visual FINAL check
    v_path = Path(manifest["visual"]["path"])
    v_abs = Path(".") / v_path
    v_lock = v_abs / "README.lock"
    if not v_lock.exists() or "FINAL=true" not in v_lock.read_text(encoding="utf-8"):
        print(f"ERROR: visual is not FINAL: {v_abs}", file=sys.stderr)
        sys.exit(1)

    # audio FINAL check
    a_path = Path(manifest["audio"]["path"])
    a_abs = Path(".") / a_path
    a_lock = a_abs / "README.lock"
    if not a_lock.exists() or "FINAL=true" not in a_lock.read_text(encoding="utf-8"):
        print(f"ERROR: audio is not FINAL: {a_abs}", file=sys.stderr)
        sys.exit(1)

    # output.mp4 must exist (from mux)
    mp4 = ddir / "output.mp4"
    if not mp4.exists():
        print(f"ERROR: output.mp4 not found. Run mux first: {mp4}", file=sys.stderr)
        sys.exit(1)

    # create release version folder
    rel_base = Path(".") / "releases" / project / shot_id
    rel_base.mkdir(parents=True, exist_ok=True)

    existing = sorted([p.name for p in rel_base.iterdir() if p.is_dir() and p.name.startswith("v") and len(p.name) == 5 and p.name[1:].isdigit()])
    if not existing:
        rel_ver = "v0001"
    else:
        rel_ver = f"v{int(existing[-1][1:]) + 1:04d}"

    rel_dir = rel_base / rel_ver
    rel_dir.mkdir(parents=True, exist_ok=True)

    # copy artifacts
    shutil.copy2(ddir / "manifest.json", rel_dir / "deliverable_manifest.json")
    shutil.copy2(ddir / "package.txt", rel_dir / "package.txt")
    shutil.copy2(ddir / "output.mp4", rel_dir / "output.mp4")

    release_manifest = {
        "project": project,
        "shot_id": shot_id,
        "release_version": rel_ver,
        "from_deliverable": {"version": dver, "path": f"projects/{project}/deliverables/{shot_id}/{dver}"},
        "visual": manifest["visual"],
        "audio": manifest["audio"],
        "files": ["deliverable_manifest.json", "package.txt", "output.mp4"],
        "status": "released"
    }
    save_json(rel_dir / "release_manifest.json", release_manifest)

    (rel_dir / "README.lock").write_text(
        "\n".join([
            f"release {rel_ver} is immutable.",
            f"source deliverable: projects/{project}/deliverables/{shot_id}/{dver} (FINAL)",
            "FINAL=true"
        ]) + "\n",
        encoding="utf-8"
    )

    print(f"Released: releases/{project}/{shot_id}/{rel_ver}")

def main() -> None:
    parser = argparse.ArgumentParser(prog="cine", description="Cine v1 minimal CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_status = sub.add_parser("status", help="Show current status from DURUM.json")
    p_status.set_defaults(func=cmd_status)

    p_list = sub.add_parser("list-shots", help="List shots in active project")
    p_list.set_defaults(func=cmd_list_shots)

    p_bump = sub.add_parser("bump", help="Create next output version for a shot")
    p_bump.add_argument("shot_id", help="e.g. SH001")
    p_bump.set_defaults(func=cmd_bump)

    p_focus = sub.add_parser("set-focus", help="Update DURUM.json current_focus phase/milestone")
    p_focus.add_argument("phase", help="e.g. FAZ_3")
    p_focus.add_argument("milestone", help="e.g. outputs_lock_created")
    p_focus.set_defaults(func=cmd_set_focus)

    p_lv = sub.add_parser("list-versions", help="List output versions for a shot")
    p_lv.add_argument("shot_id", help="e.g. SH001")
    p_lv.set_defaults(func=cmd_list_versions)

    p_qc = sub.add_parser("qc-set", help="Set qc.json status for a shot version")
    p_qc.add_argument("shot_id", help="e.g. SH001")
    p_qc.add_argument("version", help="e.g. v0003")
    p_qc.add_argument("status", help="e.g. not_rendered | rendered_with_issues | fixed")
    p_qc.set_defaults(func=cmd_qc_set)

    p_lp = sub.add_parser("list-projects", help="List projects under projects/")
    p_lp.set_defaults(func=cmd_list_projects)

    p_sa = sub.add_parser("set-active", help="Set active project in DURUM.json")
    p_sa.add_argument("project_name", help="e.g. demo02")
    p_sa.set_defaults(func=cmd_set_active)

    p_io = sub.add_parser("init-outputs", help="Create outputs/v0001 skeleton for a shot in active project")
    p_io.add_argument("shot_id", help="e.g. SH001")
    p_io.set_defaults(func=cmd_init_outputs)

    p_fin = sub.add_parser("finalize-shot", help="Finalize a shot if latest qc status is fixed")
    p_fin.add_argument("shot_id", help="e.g. SH001")
    p_fin.set_defaults(func=cmd_finalize_shot)

    p_alv = sub.add_parser("audio-list-versions", help="List audio versions for a shot")
    p_alv.add_argument("shot_id", help="e.g. SH002")
    p_alv.set_defaults(func=cmd_audio_list_versions)

    p_aqs = sub.add_parser("audio-qc-set", help="Set audio_qc.json status for a shot audio version")
    p_aqs.add_argument("shot_id", help="e.g. SH002")
    p_aqs.add_argument("version", help="e.g. v0001")
    p_aqs.add_argument("status", help="e.g. dialog_generated | mixed | fixed")
    p_aqs.set_defaults(func=cmd_audio_qc_set)

    p_ab = sub.add_parser("audio-bump", help="Create next audio version folder for a shot")
    p_ab.add_argument("shot_id", help="e.g. SH002")
    p_ab.set_defaults(func=cmd_audio_bump)

    p_fa = sub.add_parser("finalize-audio", help="Finalize audio if latest audio_qc status is fixed")
    p_fa.add_argument("shot_id", help="e.g. SH002")
    p_fa.set_defaults(func=cmd_finalize_audio)

    p_as = sub.add_parser("assemble", help="Assemble deliverable from FINAL visual+audio")
    p_as.add_argument("shot_id", help="e.g. SH002")
    p_as.set_defaults(func=cmd_assemble)

    p_rep = sub.add_parser("report", help="Generate pipeline status report")
    p_rep.set_defaults(func=cmd_report)

    p_mx = sub.add_parser("mux", help="Mux FINAL deliverable into output.mp4 using ffmpeg")
    p_mx.add_argument("shot_id", help="e.g. SH002")
    p_mx.add_argument("version", help="deliverable version, e.g. v0002")
    p_mx.set_defaults(func=cmd_mux)

    p_rl = sub.add_parser("release", help="Create immutable release package from FINAL deliverable")
    p_rl.add_argument("shot_id", help="e.g. SH002")
    p_rl.add_argument("version", help="deliverable version, e.g. v0002")
    p_rl.set_defaults(func=cmd_release)

    p_dl = sub.add_parser("deliverable-latest", help="Print latest deliverable version for a shot")
    p_dl.add_argument("shot_id", help="e.g. SH002")
    p_dl.set_defaults(func=cmd_deliverable_latest)

    p_mxl = sub.add_parser("mux-latest", help="Mux latest deliverable")
    p_mxl.add_argument("shot_id", help="e.g. SH002")
    p_mxl.set_defaults(func=cmd_mux_latest)

    p_rll = sub.add_parser("release-latest", help="Release latest deliverable")
    p_rll.add_argument("shot_id", help="e.g. SH002")
    p_rll.set_defaults(func=cmd_release_latest)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
