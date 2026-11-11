from pathlib import Path
from unittest.mock import patch

from install_toolchain import _configure_ubuntu_mirror, _install_linux


def test_configure_ubuntu_mirror(tmp_path: Path) -> None:
    sources_dir = tmp_path / "sources.list.d"
    sources_dir.mkdir()
    contents = {
        tmp_path / "sources.list": "deb http://archive.ubuntu.com/ubuntu noble main\n",
        sources_dir / "extra.list": "deb https://archive.ubuntu.com/ubuntu noble-updates main\n",
        sources_dir / "ubuntu.sources": (
            "Types: deb\n"
            "URIs: http://archive.ubuntu.com/ubuntu\n"
            "Suites: noble noble-updates noble-backports\n"
            "Components: main universe\n"
            "Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg\n"
        ),
        sources_dir / "security.list": "deb http://security.ubuntu.com/ubuntu noble-security main\n",
        sources_dir / "microsoft.sources": "URIs: https://packages.microsoft.com/ubuntu/24.04/prod\n",
        sources_dir / "ubuntu.sources.save": "URIs: http://archive.ubuntu.com/ubuntu\n",
    }
    for source, content in contents.items():
        source.write_text(content, encoding="utf-8")

    _configure_ubuntu_mirror(tmp_path)
    _configure_ubuntu_mirror(tmp_path)

    for source, content in contents.items():
        expected = content if source.suffix == ".save" else content.replace(
            "://archive.ubuntu.com/", "://azure.archive.ubuntu.com/"
        )
        assert source.read_text(encoding="utf-8") == expected


def test_configure_ubuntu_mirror_missing_sources(tmp_path: Path) -> None:
    _configure_ubuntu_mirror(tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_install_linux_configures_mirror_before_apt() -> None:
    with patch("install_toolchain._configure_ubuntu_mirror") as configure, patch("install_toolchain.run") as run:
        run.side_effect = lambda *args: configure.assert_called_once_with()
        _install_linux("CLANGPDB", "")

    assert run.call_args_list[0].args[1] == ["apt-get", "update", "-y"]
    assert run.call_args_list[1].args[1] == ["apt-get", "install", "-y", "clang", "lld", "llvm"]