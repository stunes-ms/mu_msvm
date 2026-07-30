"""Local verification for the legacy Hyper-V UEFI Python CI pipeline."""

from __future__ import annotations

import py_compile
import subprocess
import sys
from pathlib import Path

import yaml

_TESTS_DIR = Path(__file__).parent
_SCRIPTS_DIR = _TESTS_DIR.parent
_ONEBRANCH_DIR = _SCRIPTS_DIR.parent
_REPO_ROOT = _ONEBRANCH_DIR.parent.parent.parent


def _check_yaml_and_python() -> None:
    for path in sorted(_ONEBRANCH_DIR.rglob("*.yml")) + sorted(_ONEBRANCH_DIR.rglob("*.yaml")):
        yaml.safe_load(path.read_text())
        print(f"PASS YAML: {path.relative_to(_REPO_ROOT)}")

    for path in sorted(_SCRIPTS_DIR.rglob("*.py")):
        py_compile.compile(str(path), doraise=True)
        print(f"PASS Python: {path.relative_to(_REPO_ROOT)}")


def _check_matrix() -> None:
    matrix_path = _ONEBRANCH_DIR / "data" / "matrix.yml"
    matrix = yaml.safe_load(matrix_path.read_text())
    builds_parameter = next(parameter for parameter in matrix["parameters"] if parameter["name"] == "Builds")
    builds = builds_parameter["default"]
    expected = [
        {"Arch": "x64", "Target": "DEBUG", "Extra": "BLD_*_LEGACY_DEBUGGER=1"},
        {"Arch": "x64", "Target": "RELEASE", "Extra": ""},
        {"Arch": "AARCH64", "Target": "DEBUG", "Extra": ""},
        {"Arch": "AARCH64", "Target": "RELEASE", "Extra": ""},
    ]
    if builds != expected:
        raise AssertionError(f"Build matrix changed:\nexpected={expected!r}\nactual={builds!r}")

    pipeline_text = "\n".join(
        path.read_text()
        for path in [
            _ONEBRANCH_DIR / "CI-Build.yaml",
            _ONEBRANCH_DIR / "PR-Build.yaml",
            _ONEBRANCH_DIR / "common.yaml",
            matrix_path,
            _ONEBRANCH_DIR / "jobs.yml",
        ]
    )
    forbidden_tokens = ("Salt", "CLANGPDB", "GCC")
    found = [token for token in forbidden_tokens if token in pipeline_text]
    if found:
        raise AssertionError(f"Unsupported matrix concepts found: {found}")
    print("PASS matrix: four legacy VS2022 flavors")


def _check_requirements() -> None:
    requirements = (_REPO_ROOT / "pip_requirement_stable.txt").read_text().splitlines()
    expected_existing = [
        "edk2-pytool-library~=0.23.8",
        "edk2-pytool-extensions~=0.30.3",
        "regex==2025.9.18",
    ]
    for requirement in expected_existing:
        if requirement not in requirements:
            raise AssertionError(f"Existing requirement changed or removed: {requirement}")
    if "pytest~=9.0.3" not in requirements:
        raise AssertionError("pytest requirement is missing")
    print("PASS requirements: existing pins preserved; pytest added")


def _check_tests() -> None:
    subprocess.run(
        [sys.executable, "-m", "pytest", str(_TESTS_DIR / "test_get_vpack_name.py"), "-q"],
        cwd=_REPO_ROOT,
        check=True,
    )


def main() -> None:
    _check_yaml_and_python()
    _check_matrix()
    _check_requirements()
    _check_tests()
    print("All local CI verification passed.")


if __name__ == "__main__":
    main()