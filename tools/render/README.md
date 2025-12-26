# Render Adapter (v1)

This is NOT a real renderer.
It reads:
- active project from DURUM.json
- shot input.json
- shot presets from plan/shotlist.json
- preset jsons from configs/presets

Then it simulates one frame into outputs/<version>/frames and sets qc.json status.
