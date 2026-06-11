# OneBranch CI Scripts

Python entrypoints used by `.azuredevops/pipelines/OneBranch/jobs.yml`.

## Main scripts

- `setup.py`: pip install + Stuart setup/update
- `install_toolchain.py`: pool/toolchain-specific tool install logic
- `build.py`: runs `PlatformBuild.py` for one variant and prints command/logs
- `stage_artifacts.py`: stages logs, firmware binaries, maps, and PDBs
- `set_repo_auth.py`: sets/unsets git extraheader auth for internal ADO repos
- `run_local_ci.py`: local developer entrypoint (setup + build + optional staging)
- `get_vpack_name.py`: reference implementation for vpack naming

## Local usage

Run one local build variant from repo root:

```powershell
py .\.azuredevops\pipelines\OneBranch\scripts\run_local_ci.py --arch X64 --target DEBUG --tool-chain-tag VS2022
```

Run local verification checks:

```powershell
py .\.azuredevops\pipelines\OneBranch\scripts\tests\verify_ci.py
```
