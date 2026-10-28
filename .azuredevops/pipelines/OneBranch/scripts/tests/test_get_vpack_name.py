"""
Pytest tests for get_vpack_name.py.

These tests lock the case-sensitive vpack naming rules so they cannot
silently drift from the YAML's inline ob_createvpack_packagename composition.

Run locally:
    pytest .azuredevops/pipelines/OneBranch/scripts/tests/test_get_vpack_name.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).parent.parent))

from get_vpack_name import get_vpack_name  # noqa: E402


class TestProductionNames:
    """Production package names remain independent of the selected toolchain."""

    def test_official_x64_debug_no_test_suffix(self) -> None:
        assert get_vpack_name("MsvmPkgX64", "Official", "X64", "DEBUG") == "MsvmPkgX64.mscoreuefi.X64.DEBUG"

    def test_official_x64_release_no_test_suffix(self) -> None:
        assert get_vpack_name("MsvmPkgX64", "Official", "X64", "RELEASE") == "MsvmPkgX64.mscoreuefi.X64.RELEASE"


class TestProductionMatrix:
    @pytest.mark.parametrize("arch,target", [("X64", "DEBUG"), ("X64", "RELEASE"), ("AARCH64", "RELEASE")])
    def test_production_uses_windows_org_clang_with_existing_name(self, arch: str, target: str) -> None:
        onebranch = Path(__file__).resolve().parents[2]
        matrix = yaml.safe_load((onebranch / "data/matrix.yml").read_text())
        builds = next(param["default"] for param in matrix["parameters"] if param["name"] == "Builds")
        production = [row for row in builds if row["Arch"] == arch and row["Target"] == target and not row.get("Salt")]
        assert len(production) == 1
        build = production[0]
        assert build["Pool"] == "Windows"
        assert build["ToolChainTag"] == "CLANGPDB"
        assert build["ClangWindows"] is True
        assert build["Env"]["CLANG_BIN"] == "$(CLANGWIN_BIN)/"
        expected_extra = "BLD_*_USE_LEGACY_C_CORE=TRUE"
        if target == "DEBUG":
            expected_extra += " BLD_*_LEGACY_DEBUGGER=1"
        assert build["Extra"] == expected_extra
        assert get_vpack_name("R", "Official", build["Arch"], build["Target"], build.get("Salt", "")) == f"R.mscoreuefi.{arch}.{target}"

    @pytest.mark.parametrize("target,salt", [("DEBUG", "XDV"), ("RELEASE", "XRV")])
    def test_vs2022_is_salted_and_package_names_are_unique(self, target: str, salt: str) -> None:
        onebranch = Path(__file__).resolve().parents[2]
        matrix = yaml.safe_load((onebranch / "data/matrix.yml").read_text())
        builds = next(param["default"] for param in matrix["parameters"] if param["name"] == "Builds")
        build = next(row for row in builds if row["Arch"] == "X64" and row["Target"] == target and row["ToolChainTag"] == "VS2022")
        assert build["Salt"] == salt
        assert get_vpack_name("R", "Official", "X64", build["Target"], build["Salt"]) == f"R.mscoreuefi.X64.{target}.{salt}.Test"
        names = [get_vpack_name("R", "Official", row["Arch"], row["Target"], row.get("Salt", "")) for row in builds]
        assert len(names) == len(set(names))

    def test_nuget_uses_vpack_package_id(self) -> None:
        onebranch = Path(__file__).resolve().parents[2]
        jobs = yaml.safe_load((onebranch / "jobs.yml").read_text())
        job = next(iter(jobs["jobs"][0].values()))[0]
        pack = next(step for step in job["steps"] if step.get("task") == "NuGetCommand@2")
        assert pack["inputs"]["buildProperties"].startswith("id=$(ob_createvpack_packagename);")


class TestPRPipeline:
    """PR pipeline always produces .Test names (with and without salt)."""

    def test_pr_no_salt_has_pr_prefix_and_test(self) -> None:
        assert (
            get_vpack_name("MsvmPkgX64", "PR", "X64", "RELEASE")
            == "MsvmPkgX64.mscoreuefi.PR.X64.RELEASE.Test"
        )

    def test_pr_with_salt_exactly_one_test(self) -> None:
        assert (
            get_vpack_name("MsvmPkgX64", "PR", "X64", "DEBUG", "XDCV")
            == "MsvmPkgX64.mscoreuefi.PR.X64.DEBUG.XDCV.Test"
        )


class TestOfficialSaltedVariants:
    """Official pipeline + salt -> .Test (non-shippable side-by-side variants)."""

    def test_official_salt_xdcv(self) -> None:
        assert (
            get_vpack_name("MsvmPkgX64", "Official", "X64", "DEBUG", "XDCV")
            == "MsvmPkgX64.mscoreuefi.X64.DEBUG.XDCV.Test"
        )

    def test_official_salt_arcv_aarch64(self) -> None:
        assert (
            get_vpack_name("MsvmPkgX64", "Official", "AARCH64", "RELEASE", "ARCV")
            == "MsvmPkgX64.mscoreuefi.AARCH64.RELEASE.ARCV.Test"
        )

    def test_official_salt_xrg_linux_gcc(self) -> None:
        assert (
            get_vpack_name("MsvmPkgX64", "Official", "X64", "RELEASE", "XRG")
            == "MsvmPkgX64.mscoreuefi.X64.RELEASE.XRG.Test"
        )

    def test_official_salt_adcw_aarch64_debug(self) -> None:
        """AARCH64 ClangWindows DEBUG gets salt ADCW."""
        assert (
            get_vpack_name("MsvmPkgX64", "Official", "AARCH64", "DEBUG", "ADCW")
            == "MsvmPkgX64.mscoreuefi.AARCH64.DEBUG.ADCW.Test"
        )

    def test_official_salt_arcw_aarch64_release(self) -> None:
        """AARCH64 ClangWindows RELEASE gets salt ARCW."""
        assert (
            get_vpack_name("MsvmPkgX64", "Official", "AARCH64", "RELEASE", "ARCW")
            == "MsvmPkgX64.mscoreuefi.AARCH64.RELEASE.ARCW.Test"
        )


class TestCaseSensitivity:
    """Arch, target, salt, and repo name are passed through as-is."""

    def test_preserves_aarch64_casing(self) -> None:
        assert get_vpack_name("MsvmPkgX64", "Official", "AARCH64", "RELEASE") == "MsvmPkgX64.mscoreuefi.AARCH64.RELEASE"

    def test_preserves_repo_name_casing(self) -> None:
        assert get_vpack_name("WeirdCaseRepo", "Official", "X64", "DEBUG") == "WeirdCaseRepo.mscoreuefi.X64.DEBUG"


class TestInvariants:
    @pytest.mark.parametrize(
        "pipeline,salt",
        [
            ("Official", ""),
            ("Official", "XDCV"),
            ("PR", ""),
            ("PR", "XDCV"),
        ],
    )
    def test_test_suffix_appears_at_most_once(self, pipeline: str, salt: str) -> None:
        name = get_vpack_name("R", pipeline, "X64", "DEBUG", salt)  # type: ignore[arg-type]
        assert name.count(".Test") <= 1, f"Multiple .Test in: {name!r}"

    def test_pr_prefix_iff_pr_pipeline(self) -> None:
        assert ".mscoreuefi.PR." in get_vpack_name("R", "PR", "X64", "DEBUG")
        assert ".mscoreuefi.PR." not in get_vpack_name("R", "Official", "X64", "DEBUG")
