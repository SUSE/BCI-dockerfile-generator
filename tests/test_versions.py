from unittest.mock import patch

import pytest

from bci_build.container_attributes import Arch
from bci_build.os_version import OsVersion
from bci_build.package.versions import fetch_package_version
from bci_build.package.versions import fetch_package_versions
from bci_build.package.versions import format_version
from bci_build.package.versions import get_all_pkg_version
from bci_build.package.versions import get_pkg_version
from bci_build.package.versions import update_versions
from bci_build.util import ParseVersion


def fake_package_versions():
    return {
        "pkg1": {
            "latest": {
                "16.0": "1.0",
                "16.1": "1.0",
                "7": "1.0",
                "Tumbleweed": "1.5",
            },
            "version_format": "minor",
        },
        "pkg2": {
            "latest": {
                "16.0": "1.1.0",
                "Tumbleweed": "1.1.1",
            },
            "release_history": {
                "16.0": ["1.1.0"],
                "Tumbleweed": ["1.1.0", "1.1.1"],
            },
            "version_format": "patch",
        },
        "pkg3": {
            "latest": {
                "16.0": "6.12.0-160000.26",
            },
            "release_history": {
                "16.0": [
                    "6.12.0-160000.5",
                    "6.12.0-160000.6",
                    "6.12.0-160000.7",
                    "6.12.0-160000.8",
                    "6.12.0-160000.9",
                    "6.12.0-160000.26",
                ]
            },
            "version_format": "release",
        },
    }


def fake_fetch_package_versions(
    version_format: ParseVersion, os_version: OsVersion, package: str, arch: Arch
) -> list[str]:
    new_versions = {
        "pkg1": {
            OsVersion.SL16_0: ["1.5"],
            OsVersion.SL16_1: ["1.5"],
            OsVersion.SP7: ["1.5"],
            OsVersion.TUMBLEWEED: ["2.0"],
        },
        "pkg2": {
            OsVersion.SL16_0: ["1.1.1"],
            OsVersion.TUMBLEWEED: ["1.2.0"],
        },
        "pkg3": {
            OsVersion.SL16_0: ["6.12.0-160000.26.1", "6.12.0-160000.27.1"],
        },
    }

    return new_versions[package][os_version]


def test_get_pkg_version():
    with patch(
        "bci_build.package.versions.get_package_versions",
        return_value=fake_package_versions(),
    ):
        assert get_pkg_version("pkg1", "Tumbleweed") == "1.5"
        assert get_pkg_version("pkg1", "16.0") == "1.0"

        assert get_pkg_version("pkg2", "Tumbleweed") == "1.1.1"
        assert get_pkg_version("pkg2", "16.0") == "1.1.0"

        assert get_pkg_version("pkg3", "16.0") == "6.12.0-160000.26"


def test_get_all_pkg_version():
    with patch(
        "bci_build.package.versions.get_package_versions",
        return_value=fake_package_versions(),
    ):
        with pytest.raises(ValueError):
            get_all_pkg_version("pkg1", "Tumbleweed")
        with pytest.raises(ValueError):
            get_all_pkg_version("pkg1", "16.0")

        assert get_all_pkg_version("pkg2", "Tumbleweed") == ["1.1.0", "1.1.1"]
        assert get_all_pkg_version("pkg2", "16.0") == ["1.1.0"]

        assert get_all_pkg_version("pkg3", "16.0") == [
            "6.12.0-160000.5",
            "6.12.0-160000.6",
            "6.12.0-160000.7",
            "6.12.0-160000.8",
            "6.12.0-160000.9",
            "6.12.0-160000.26",
        ]


def test_update_versions():
    with patch(
        "bci_build.package.versions.get_package_versions",
        return_value=fake_package_versions(),
    ):
        with patch(
            "bci_build.package.versions.fetch_package_versions",
            side_effect=fake_fetch_package_versions,
        ):
            new_versions = update_versions()

            assert new_versions["pkg1"]["latest"]["Tumbleweed"] == "2.0"
            assert new_versions["pkg1"]["latest"]["16.0"] == "1.5"

            assert new_versions["pkg2"]["latest"]["Tumbleweed"] == "1.2.0"
            assert new_versions["pkg2"]["latest"]["16.0"] == "1.1.1"
            assert new_versions["pkg2"]["release_history"]["Tumbleweed"] == [
                "1.1.0",
                "1.1.1",
                "1.2.0",
            ]
            assert new_versions["pkg2"]["release_history"]["16.0"] == [
                "1.1.0",
                "1.1.1",
            ]

            assert new_versions["pkg3"]["latest"]["16.0"] == "6.12.0-160000.27"
            assert new_versions["pkg3"]["release_history"]["16.0"] == [
                "6.12.0-160000.5",
                "6.12.0-160000.6",
                "6.12.0-160000.7",
                "6.12.0-160000.8",
                "6.12.0-160000.9",
                "6.12.0-160000.26",
                "6.12.0-160000.27",
            ]


def test_fetch_package_version():
    with patch(
        "bci_build.package.versions.fetch_package_versions",
        return_value=["1.0.0", "1.1.0"],
    ):
        assert (
            fetch_package_version(
                ParseVersion.PATCH, OsVersion.SL16_0, "pkg", Arch.X86_64
            )
            == "1.1.0"
        )


def test_fetch_package_versions_empty():
    with (
        patch(
            "bci_build.package.versions.fetch_package_versions_from_scc",
            return_value=[],
        ),
        pytest.raises(ValueError, match="No package versions found"),
    ):
        fetch_package_versions(
            ParseVersion.RELEASE, OsVersion.SL16_0, "pkg", Arch.X86_64
        )


def test_format_version():
    v = "1"
    assert format_version(v, ParseVersion.MAJOR) == "1"
    assert format_version(v, ParseVersion.MINOR) == "1.0"
    assert format_version(v, ParseVersion.PATCH) == "1.0.0"
    assert format_version(v, ParseVersion.PATCH_UPDATE) == "1.0.0.0"
    assert format_version(v, ParseVersion.RELEASE) == "1.0.0-1"
    assert format_version(v, ParseVersion.RELEASE_INCREMENT) == "1.0.0-1.1"

    v = "1.2"
    assert format_version(v, ParseVersion.MAJOR) == "1"
    assert format_version(v, ParseVersion.MINOR) == "1.2"
    assert format_version(v, ParseVersion.PATCH) == "1.2.0"
    assert format_version(v, ParseVersion.PATCH_UPDATE) == "1.2.0.0"
    assert format_version(v, ParseVersion.RELEASE) == "1.2.0-1"
    assert format_version(v, ParseVersion.RELEASE_INCREMENT) == "1.2.0-1.1"

    v = "1.2.3"
    assert format_version(v, ParseVersion.MAJOR) == "1"
    assert format_version(v, ParseVersion.MINOR) == "1.2"
    assert format_version(v, ParseVersion.PATCH) == "1.2.3"
    assert format_version(v, ParseVersion.PATCH_UPDATE) == "1.2.3.0"
    assert format_version(v, ParseVersion.RELEASE) == "1.2.3-1"
    assert format_version(v, ParseVersion.RELEASE_INCREMENT) == "1.2.3-1.1"

    v = "1.2.3~alpha1"
    assert format_version(v, ParseVersion.MAJOR) == "1"
    assert format_version(v, ParseVersion.MINOR) == "1.2"
    assert format_version(v, ParseVersion.PATCH) == "1.2.3"
    assert format_version(v, ParseVersion.PATCH_UPDATE) == "1.2.3.0"
    assert format_version(v, ParseVersion.RELEASE) == "1.2.3-1"
    assert format_version(v, ParseVersion.RELEASE_INCREMENT) == "1.2.3-1.1"

    v = "1.2.3beta2"
    assert format_version(v, ParseVersion.MAJOR) == "1"
    assert format_version(v, ParseVersion.MINOR) == "1.2"
    assert format_version(v, ParseVersion.PATCH) == "1.2.3"
    assert format_version(v, ParseVersion.PATCH_UPDATE) == "1.2.3.0"
    assert format_version(v, ParseVersion.RELEASE) == "1.2.3-1"
    assert format_version(v, ParseVersion.RELEASE_INCREMENT) == "1.2.3-1.1"

    v = "1.2.3.50+g994fd9e0cc"
    assert format_version(v, ParseVersion.MAJOR) == "1"
    assert format_version(v, ParseVersion.MINOR) == "1.2"
    assert format_version(v, ParseVersion.PATCH) == "1.2.3"
    assert format_version(v, ParseVersion.PATCH_UPDATE) == "1.2.3.50"
    assert format_version(v, ParseVersion.RELEASE) == "1.2.3-1"
    assert format_version(v, ParseVersion.RELEASE_INCREMENT) == "1.2.3-1.1"

    v = "3.0.6~git86.dce421a0d-160000.1.1"
    assert format_version(v, ParseVersion.MAJOR) == "3"
    assert format_version(v, ParseVersion.MINOR) == "3.0"
    assert format_version(v, ParseVersion.PATCH) == "3.0.6"
    assert format_version(v, ParseVersion.PATCH_UPDATE) == "3.0.6.0"
    assert format_version(v, ParseVersion.RELEASE) == "3.0.6-160000.1"
    assert format_version(v, ParseVersion.RELEASE_INCREMENT) == "3.0.6-160000.1.1"

    v = "1.2.3.50+git994fd9e0cc-150700.0.1.1"
    assert format_version(v, ParseVersion.MAJOR) == "1"
    assert format_version(v, ParseVersion.MINOR) == "1.2"
    assert format_version(v, ParseVersion.PATCH) == "1.2.3"
    assert format_version(v, ParseVersion.PATCH_UPDATE) == "1.2.3.50"
    assert format_version(v, ParseVersion.RELEASE) == "1.2.3-150700.0.1"
    assert format_version(v, ParseVersion.RELEASE_INCREMENT) == "1.2.3-150700.0.1.1"

    v = "6.4.0-150700.53.31.1"
    assert format_version(v, ParseVersion.MAJOR) == "6"
    assert format_version(v, ParseVersion.MINOR) == "6.4"
    assert format_version(v, ParseVersion.PATCH) == "6.4.0"
    assert format_version(v, ParseVersion.PATCH_UPDATE) == "6.4.0.0"
    assert format_version(v, ParseVersion.RELEASE) == "6.4.0-150700.53.31"
    assert format_version(v, ParseVersion.RELEASE_INCREMENT) == "6.4.0-150700.53.31.1"


@patch("bci_build.package.versions.requests.get")
def test_fetch_amd_drivers_versions(mock_get):
    from bci_build.package.versions import fetch_amd_drivers_versions

    mock_get.return_value.text = """
    <a href="22.20/">22.20/</a>
    <a href="30.10/">30.10/</a>
    <a href="31.40.1/">31.40.1/</a>
    <a href="31.50/">31.50/</a>
    <a href="31.50.2.3/">31.50.2.3/</a>
    """
    mock_get.return_value.status_code = 200

    versions = fetch_amd_drivers_versions()
    assert versions == ["31.50.2.3", "31.50", "31.40.1", "30.10"]
