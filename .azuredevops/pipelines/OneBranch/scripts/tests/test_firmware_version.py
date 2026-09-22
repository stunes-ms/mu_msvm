"""Verify CI version overrides reach the firmware blob and build macros."""

from __future__ import annotations

import importlib.util
import logging
import struct
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

import pytest
from edk2toolext.environment.var_dict import VarDict


_ROOT = Path(__file__).resolve().parents[5]


@dataclass
class FirmwareBuilder:
    """Provide the builder contract used by the version plugin."""

    env: VarDict

    def GetWorkspaceRoot(self) -> str:
        """Return the repository containing the firmware version manifest."""
        return str(_ROOT)


@pytest.fixture
def firmware_module() -> ModuleType:
    """Load the production plugin without invoking a firmware build."""
    path = _ROOT / "MsvmPkg/BuildPlugins/FirmwareVersionBlob/FirmwareVersionBlob.py"
    spec = importlib.util.spec_from_file_location("firmware_version_blob", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("dirty", [False, True])
@pytest.mark.parametrize(
    "shell_official,build_official,shell_base,build_base,official,release",
    [
        (None, None, None, None, False, None),
        ("1", None, "99.2", None, True, "99.2"),
        ("", None, "", None, False, None),
        ("0", None, None, None, False, None),
        (" FaLsE ", None, None, None, False, None),
        ("1", "0", "99.2", "88.1", False, "88.1"),
        ("1", "", "99.2", "", False, None),
        ("0", "1", None, "88.1", True, "88.1"),
    ],
)
def test_version_overrides(
    firmware_module: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
    dirty: bool,
    shell_official: str | None,
    build_official: str | None,
    shell_base: str | None,
    build_base: str | None,
    official: bool,
    release: str | None,
) -> None:
    """Build variables override shell values; blob, macros, and log must agree."""
    env = VarDict()
    env.SetValue("BUILD_OUTPUT_BASE", str(tmp_path), "test")
    for name, shell_value, build_value in (
        ("OFFICIAL_BUILD", shell_official, build_official),
        ("BASE_VERSION", shell_base, build_base),
    ):
        monkeypatch.delenv(name, raising=False)
        if shell_value is not None:
            monkeypatch.setenv(name, shell_value)
        if build_value is not None:
            env.SetValue(name, build_value, "test")

    plugin = firmware_module.FirmwareVersionBlob()
    commit = "a" * 40
    monkeypatch.setattr(plugin, "_GetGitCommit", lambda workspace: (commit, dirty))
    with (_ROOT / plugin.FW_VERSION_TOML_SUBPATH).open("rb") as manifest:
        default_release = str(firmware_module.tomllib.load(manifest)["release"]["version"])
    expected_release = release if release is not None else default_release
    expected_flags = int(dirty) | (2 if official else 0)

    with caplog.at_level(logging.INFO):
        assert plugin.do_pre_build(FirmwareBuilder(env)) == 0

    blob = (tmp_path / plugin.FW_VERSION_BLOB_SUBPATH).read_bytes()
    record = struct.unpack(plugin.FW_VERSION_STRUCT_FORMAT, blob)
    assert record[3] == expected_flags
    assert record[6].rstrip(b"\0").decode("ascii") == expected_release
    assert record[7].rstrip(b"\0").decode("ascii") == commit
    assert env.GetValue("BLD_*_MSVM_FW_FLAGS") == str(expected_flags)
    assert env.GetValue("BLD_*_MSVM_FW_BASE_VERSION") == expected_release
    assert env.GetValue("BLD_*_MSVM_FW_GIT_COMMIT") == commit
    assert (" (official)" in caplog.text) == official
    assert (" (dirty)" in caplog.text) == dirty