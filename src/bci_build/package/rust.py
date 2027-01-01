"""Rust language BCI container"""

import datetime
import textwrap
from itertools import product

import packaging.version

from bci_build.container_attributes import SupportLevel
from bci_build.os_version import ALL_NONBASE_OS_VERSIONS
from bci_build.os_version import CAN_BE_LATEST_OS_VERSION
from bci_build.os_version import OsVersion
from bci_build.package import DevelopmentContainer
from bci_build.package import generate_disk_size_constraints
from bci_build.replacement import Replacement

# release dates are coming from upstream - https://raw.githubusercontent.com/rust-lang/rust/master/RELEASES.md
# we expect a new release every 6 weeks, two releases are supported at any point in time
# and we give us three weeks of buffer, leading to release date + 6 + 6 + 3
_RUST_SUPPORT_OVERLAP: datetime.timedelta = datetime.timedelta(weeks=6 + 6 + 3)
_RUST_SUPPORT_ENDS = {
    "1.101": datetime.date(2026, 12, 24) + _RUST_SUPPORT_OVERLAP,
    "1.100": datetime.date(2026, 11, 12) + _RUST_SUPPORT_OVERLAP,
    "1.99": datetime.date(2026, 10, 1) + _RUST_SUPPORT_OVERLAP,
    "1.98": datetime.date(2026, 8, 20) + _RUST_SUPPORT_OVERLAP,
    "1.97": datetime.date(2026, 7, 9) + _RUST_SUPPORT_OVERLAP,
    "1.96": datetime.date(2026, 5, 28) + _RUST_SUPPORT_OVERLAP,
    "1.95": datetime.date(2026, 4, 16) + _RUST_SUPPORT_OVERLAP,
    "1.94": datetime.date(2026, 3, 5) + _RUST_SUPPORT_OVERLAP,
    "1.93": datetime.date(2026, 1, 22) + _RUST_SUPPORT_OVERLAP,
    "1.92": datetime.date(2025, 12, 11) + _RUST_SUPPORT_OVERLAP,
    "1.91": datetime.date(2025, 10, 30) + _RUST_SUPPORT_OVERLAP,
    "1.90": datetime.date(2025, 9, 18) + _RUST_SUPPORT_OVERLAP,
}

# ensure that the **latest** rust version is the last one!
_RUST_VERSIONS: list[str] = ["1.99", "1.100"]

_RUST_SL16_VERSIONS: list[str] = ["1.98", "1.99"]

_RUST_TW_VERSIONS: list[str] = ["1.100", "1.101"]


def _rust_is_stable_version(os_version: OsVersion, rust_version: str) -> bool:
    """Return the latest stable rust version"""
    if os_version in (OsVersion.TUMBLEWEED,):
        return _RUST_TW_VERSIONS[-1] == rust_version
    if os_version in (OsVersion.SL16_0, OsVersion.SL16_1):
        return _RUST_SL16_VERSIONS[-1] == rust_version

    return _RUST_VERSIONS[-1] == rust_version


assert len(_RUST_VERSIONS) == 2, (
    "Only two versions of rust must be supported at the same time"
)

assert packaging.version.parse(_RUST_VERSIONS[0]) < packaging.version.parse(
    _RUST_VERSIONS[1]
), "Newest rust version must be listed as last"

RUST_CONTAINERS = [
    DevelopmentContainer(
        name="rust",
        stability_tag=(
            stability_tag := (
                "stable"
                if _rust_is_stable_version(os_version, rust_version)
                else "oldstable"
            )
        ),
        package_name=f"rust-{stability_tag}-image",
        os_version=os_version,
        support_level=SupportLevel.L3,
        is_latest=(
            _rust_is_stable_version(os_version, rust_version)
            and os_version in CAN_BE_LATEST_OS_VERSION
        ),
        supported_until=_RUST_SUPPORT_ENDS.get(rust_version),
        pretty_name=f"Rust {rust_version}",
        package_list=[
            f"rust{rust_version}",
            f"cargo{rust_version}",
        ]
        + os_version.lifecycle_data_pkg,
        version="%%RUST_VERSION%%",
        tag_version=rust_version,
        additional_versions=(
            [f"{rust_version}-{os_version.dist_id}"] if os_version.dist_id else []
        ),
        env={
            "RUST_VERSION": "%%RUST_VERSION%%",
            "CARGO_VERSION": "%%CARGO_VERSION%%",
        }
        | ({"CC": "/usr/bin/gcc-15"} if os_version.is_sle15 else {}),
        extra_files={
            # prevent ftbfs on workers with a root partition with 4GB
            "_constraints": generate_disk_size_constraints(6),
            (
                check_fname := "rust-and-cargo-pin.check"
            ): f"""requires:cargo{rust_version}
requires:rust{rust_version}
""",
        },
        replacements_via_service=[
            Replacement(
                regex_in_build_description="%%RUST_VERSION%%",
                package_name=f"rust{rust_version}",
            ),
            Replacement(
                regex_in_build_description="%%CARGO_VERSION%%",
                package_name=f"cargo{rust_version}",
            ),
        ],
        custom_end=textwrap.dedent(
            """
            # ensure we point $CC to a gcc that is pulled in by rust
            RUN ${CC} --version
            """
            if os_version.is_sle15
            else ""
        )
        + f"COPY {check_fname} /etc/zypp/systemCheck.d/{check_fname}\n",
    )
    for rust_version, os_version in (
        *product(
            _RUST_VERSIONS,
            set(ALL_NONBASE_OS_VERSIONS)
            - set(
                [
                    OsVersion.TUMBLEWEED,
                    OsVersion.SL16_0,
                    OsVersion.SL16_1,
                    OsVersion.SL16_2,
                ]
            ),
        ),
        *product(_RUST_TW_VERSIONS, [OsVersion.TUMBLEWEED]),
        *product(
            _RUST_SL16_VERSIONS,
            [
                OsVersion.SL16_1,
            ],
        ),
    )
]
