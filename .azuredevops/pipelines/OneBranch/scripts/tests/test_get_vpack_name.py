"""Tests for legacy OneBranch vpack package names."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from get_vpack_name import get_vpack_name  # noqa: E402


@pytest.mark.parametrize(
    "pipeline,arch,target,expected",
    [
        ("Official", "x64", "DEBUG", "MsvmPkgX64.mscoreuefi.x64.DEBUG"),
        ("Official", "AARCH64", "RELEASE", "MsvmPkgX64.mscoreuefi.AARCH64.RELEASE"),
        ("PR", "x64", "RELEASE", "MsvmPkgX64.mscoreuefi.PR.x64.RELEASE.Test"),
        ("PR", "AARCH64", "DEBUG", "MsvmPkgX64.mscoreuefi.PR.AARCH64.DEBUG.Test"),
    ],
)
def test_vpack_name(pipeline: str, arch: str, target: str, expected: str) -> None:
    assert get_vpack_name("MsvmPkgX64", pipeline, arch, target) == expected  # type: ignore[arg-type]