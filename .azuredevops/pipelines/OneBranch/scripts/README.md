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
- `source_checks.py`: updates CI dependencies and runs MsvmPkg source checks

## Local usage

Run one local build variant from repo root:

```powershell
py .\.azuredevops\pipelines\OneBranch\scripts\run_local_ci.py --arch X64 --target DEBUG --tool-chain-tag VS2022
```

Run local verification checks:

```powershell
py .\.azuredevops\pipelines\OneBranch\scripts\tests\verify_ci.py
```

## Stuart Source Checks

This ports mu_msvm commit `61216d796b1f873680c89b8e00141fb049c8efcd`
(audit-mode onboarding). It does not port the subsequent formatting or
enforcement commits. `.github/workflows/Platform-Build.yml` mirrors that
upstream revision for future ports; ADO executes OneBranch, not GitHub Actions.
The mirrored workflow is not an authenticated GitHub build of this private
repository, whose MU_BASECORE submodule requires ADO access.

Run from an existing development checkout with the stable Python requirements
installed and top-level submodules initialized:

```powershell
python .\.azuredevops\pipelines\OneBranch\scripts\source_checks.py
```

Use `--setup` on a fresh checkout to install the stable Python requirements and
initialize top-level submodules at their pinned revisions. Authenticate to the
private MU_BASECORE repository first. The script does not provision compilers,
Rust, firmware binary dependencies, or nested submodules. This matches upstream's
non-recursive source-check checkout instead of the firmware setup path.

The shared OneBranch template includes one Windows `SourceChecks` job for both
PR and Official builds, with non-gating findings during this onboarding phase.
It uses the existing NuGet, pip, and ADO repository authentication and always
removes the repository authentication afterward. Job-level `GIT_CONFIG_*`
variables disable automatic line-ending conversion for Git processes, including
checkout, without changing the agent's global Git configuration. The job uses
the container's Python, as existing OneBranch jobs do; GitHub pins Python 3.12.

The settings select only the `cibuild` scope, `MsvmPkg`, `NO-TARGET`, and both
X64/AARCH64. All plugins are disabled except GuidCheck, LineEndingCheck, and
UncrustifyCheck. The workspace root is a package search root so internal sibling
packages participate in GUID comparisons; only MsvmPkg is selected for checks.
The upstream GUID exception list is unchanged. The upstream DSC line-ending
normalization is intentionally deferred to the next normalization PR. Both DSC
files remain unchanged in this onboarding PR, so their existing mixed line
endings are expected audit findings rather than blocking CI failures.

The pinned GuidCheck and LineEndingCheck plugins do not implement `AuditOnly`.
Their findings remain failures in the local command and JUnit report. Only
UncrustifyCheck has `AuditOnly: true`, which reports formatting findings as a
skipped JUnit test. No C-source formatting is applied.

ADO implements non-gating audit behavior at the task boundary: the source-check
invocation has `continueOnError: true` and test publication has
`failTaskOnFailedTests: false`. Setup/update/check errors still produce nonzero
local exits and visible pipeline warnings; they are not silently discarded.
Feed/repository authentication and cleanup task failures are not suppressed.
Firmware matrix jobs have no dependency on `SourceChecks` and run independently.
The mirrored GitHub workflow retains upstream's release gating; it is not the
ADO rollout policy.

The check job does not publish NuGet or vpack packages. It publishes
`Build/TestSuites.xml` to ADO Test Results and stages the CI/update logs and
`Build/MsvmPkg` reports even when checks fail. Log staging is best-effort so a
missing `Build/` after a setup failure does not add another blocking error.

At the pinned MU_BASECORE revision, Uncrustify is the SHA-256-pinned
`tianocore-uncrustify-release` 73.0.11 ZIP from GitHub, not a Project Mu NuGet
feed. Governed-container egress and Component Governance approval for the
CI-scoped binary dependencies still need confirmation; non-gating execution
does not establish approval. No internal mirror is configured. Before enforcing line
endings, establish a repository `.gitattributes` policy for reproducible
developer and CI checkouts.

Local tests validate orchestration, failure propagation, and the audit policy.
`verify_ci.py` validates YAML parsing and the Python scripts, but cannot expand
the governed OneBranch template. Queue an ADO PR build to validate checkout
environment propagation, private feed/submodule access, results publication,
non-gating findings, and independent firmware jobs on a hosted runner.
