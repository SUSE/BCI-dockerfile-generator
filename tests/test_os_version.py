"""Tests for the EULA package names of the different OS versions."""

import pytest

from bci_build.os_version import OsVersion


@pytest.mark.parametrize(
    ("os_version", "expected_package_names"),
    [
        (OsVersion.SL16_0, ("skelcd-EULA-BCI",)),
        (OsVersion.SL16_1, ("skelcd-EULA-BCI",)),
        (OsVersion.SL16_2, ("skelcd-EULA-SLES",)),
    ],
)
def test_eula_package_names(
    os_version: OsVersion, expected_package_names: tuple[str, ...]
) -> None:
    assert os_version.eula_package_names == expected_package_names
