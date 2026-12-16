# teardown3d/ — shared resource pointers

| File | Holds | Loaded by |
|---|---|---|
| `shared/contracts.md` | run-dir layout + every handoff file's fields and rules | every stage |
| `shared/lib/contracts.py` | stdlib validators for those files (one per contract) | every stage + tests |
| `shared/search-policy.md` | dork rules: public docs only, robots/ToS, no login bypass | 02, 03 |
| `shared/hosts.md` | what runs where; gpu-host venv + Blender + image→3D install | 04, 05, 06, 08 |
| `shared/tools-catalog.md` | third-party tools adopted per stage, licences, rejected options | when changing a stage's tooling |

## Environment facts
- Orchestrator: phone (proot Ubuntu, aarch64, no GPU, no Blender). Claude does vision + search.
- Heavy work: **gpu-host** (RTX 2060 SUPER 8 GB, tailnet `$T3D_HOST`). Everything needed
  is installed there; see `shared/hosts.md`.
- Python on the phone has no pytest/jsonschema/trimesh → stdlib only in phone-side stages.
