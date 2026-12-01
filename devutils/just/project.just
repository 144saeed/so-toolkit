# Enable devutils repomix bundling in mix-all
devutils-on:
    @python3 -c 'import json; from pathlib import Path; p = Path("devutils/configs/bundles.json"); d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}; d["bundle_devutils"] = True; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8"); print("[OK] bundle_devutils -> True")'

# Disable devutils repomix bundling in mix-all
devutils-off:
    @python3 -c 'import json; from pathlib import Path; p = Path("devutils/configs/bundles.json"); d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}; d["bundle_devutils"] = False; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8"); print("[OK] bundle_devutils -> False")'

# Force-build the devutils repomix bundle regardless of toggle state
mix-devutils:
    @mkdir -p devutils/reports
    @python3 devutils/scripts/run_mix.py --devutils --force