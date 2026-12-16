"""Abstraction for Operating System Version differences."""

import datetime
import enum


@enum.unique
class OsVersion(enum.Enum):
    """Enumeration of the base operating system versions for BCI."""

    #: SLE 15 Service Pack 7
    SP7 = 7
    #: SLE 15 Service Pack 6
    SP6 = 6
    #: SLE 15 Service Pack 5
    SP5 = 5
    #: SLE 15 Service Pack 4
    SP4 = 4
    #: SUSE Linux 16.0
    SL16_0 = "16.0"
    #: SUSE Linux 16.1
    SL16_1 = "16.1"
    #: SUSE Linux 16.2
    SL16_2 = "16.2"

    #: openSUSE Tumbleweed
    TUMBLEWEED = "Tumbleweed"

    @staticmethod
    def parse(val: str):
        try:
            return OsVersion(int(val))
        except ValueError:
            return OsVersion(val)

    def __str__(self) -> str:
        return str(self.value)

    @property
    def pretty_print(self) -> str:
        if self.is_sle15:
            return f"SP{self.value}"
        return self.value

    @property
    def dist_id(self) -> str | None:
        if self.is_sle15:
            return "sles15"
        return None

    @property
    def pretty_os_version_no_dash(self) -> str:
        if self.value == OsVersion.TUMBLEWEED.value:
            # TW has no version by itself and the "openSUSE Tumbleweed" is
            # already part of the base identifier
            return ""
        if self.is_sl16:
            return self.pretty_print

        return f"15 SP{self.value}"

    @property
    def distribution_base_name(self) -> str:
        if self.is_tumbleweed:
            return "openSUSE Tumbleweed"
        elif self.is_ltss:
            return "SLE LTSS"
        elif self.is_sle15:
            return "SLE"
        elif self.is_sl16:
            return "SUSE Linux"

        raise NotImplementedError(f"Unknown os_version: {self.value}")

    @property
    def pretty_distribution_base_name(self) -> str:
        if self.is_tumbleweed:
            return "openSUSE Tumbleweed"
        elif self.is_ltss:
            return "SUSE Linux Enterprise Long Term Service Pack Support (LTSS)"
        elif self.is_sle15 or self.is_sl16:
            return "SUSE Linux Enterprise Server"

        raise NotImplementedError(f"Unknown os_version: {self.value}")

    @property
    def short_product_name(self) -> str:
        if self.is_tumbleweed:
            return "openSUSE BCI"
        if self.is_sle15:
            return "SLE BCI"
        return "SUSE Linux BCI"

    @property
    def pretty_product_name(self) -> str:
        if self.is_tumbleweed:
            return "openSUSE Tumbleweed Base Container Images"
        if self.is_ltss:
            return "SLE LTSS Base Container Images"
        if self.is_sle15:
            return "SUSE Linux Enterprise Base Container Images"
        if self.is_sl16:
            return "SUSE Linux Base Container Images"

    @property
    def full_os_name(self) -> str:
        if self.is_tumbleweed:
            return self.distribution_base_name

        return f"{self.distribution_base_name} {self.pretty_os_version_no_dash}"

    @property
    def deployment_branch_name(self) -> str:
        if self.is_tumbleweed or self.is_sl16:
            return str(self.value)
        if self.is_sle15:
            return f"sle15-sp{self.value}"
        raise NotImplementedError("unhandled version {self.value}")

    @property
    def lifecycle_data_pkg(self) -> list[str]:
        if self.is_sle15:
            return ["lifecycle-data-sle-module-development-tools"]
        return []

    @property
    def common_devel_packages(self) -> list[str]:
        """Returns a list of common development packages that are needed for
        all development containers"""
        r = {"findutils", "gawk", "git-core", "curl", "procps"}
        if self.is_tumbleweed or self.is_sl16:
            r.add("util-linux")
        if self.is_sl16:
            r.add("libcurl-mini4")

        return sorted(list(r))

    @property
    def fips_compatibility_packages(self) -> list[str]:
        """Returns a list of packages to make the container FIPS ready"""
        r = set()
        if self.is_sl16:
            r.add("patterns-base-fips")

        return sorted(list(r))

    @property
    def is_sle15(self) -> bool:
        return self.value in (
            OsVersion.SP4.value,
            OsVersion.SP5.value,
            OsVersion.SP6.value,
            OsVersion.SP7.value,
        )

    @property
    def is_sl16(self) -> bool:
        return self.value in (
            OsVersion.SL16_0.value,
            OsVersion.SL16_1.value,
            OsVersion.SL16_2.value,
        )

    @property
    def major_version(self) -> str:
        if self.is_sle15:
            return "15"
        assert self.is_sl16
        return str(self.value).split(".")[0]

    @property
    def is_tumbleweed(self) -> bool:
        return self.value == OsVersion.TUMBLEWEED.value

    @property
    def is_ltss(self) -> bool:
        return self in ALL_OS_LTSS_VERSIONS

    @property
    def os_version(self) -> str:
        """Returns the numeric version of :py:class:`OsContainer` (or
        ``latest``).

        """
        if self.is_sle15 and not self.is_ltss:
            return f"15.{str(self.value)}"
        if self.value == OsVersion.SL16_2.value:
            return "16.2beta"
        if self.is_sl16:
            return str(self)

        # Tumbleweed rolls too fast, just use latest
        return "latest"

    @property
    def has_container_suseconnect(self) -> bool:
        return self.is_sle15 or self.is_sl16

    @property
    def suse_signing_key(self) -> str:
        if self.is_sle15:
            return "gpg-pubkey-3fa1d6ce-67c856ee.asc"
        if self.is_sl16:
            return "gpg-pubkey-09d9ea69-68595a8c.asc"
        assert self.is_tumbleweed
        return "gpg-pubkey-29b700a4-6a17fa38.asc"

    @property
    def eula_package_names(self) -> tuple[str, ...]:
        if self.is_ltss:
            return ("skelcd-EULA-sles",)
        if self.is_sle15:
            return ("skelcd-EULA-bci",)
        if self.is_sl16 and self not in RELEASED_OS_VERSIONS:
            return ("skelcd-EULA-SLES",)
        if self.is_sl16:
            return ("skelcd-EULA-BCI",)
        return ()

    @property
    def release_package_names(self) -> tuple[str, ...]:
        if self.value == OsVersion.TUMBLEWEED.value:
            return ("openSUSE-release", "openSUSE-release-appliance-docker")
        if self.is_sl16:
            return ("SLES-release",)
        if self.is_ltss:
            return ("sles-ltss-release", "sles-release")

        assert self.is_sle15
        return ("sles-release",)

    @property
    def libexecdir(self) -> str:
        if self.is_sle15:
            return "/usr/lib/"
        return "/usr/libexec/"


#: Operating system versions that have the label ``com.suse.release-stage`` set
#: to ``released``.
RELEASED_OS_VERSIONS: list[OsVersion] = [
    OsVersion.SP4,
    OsVersion.SP5,
    OsVersion.SP6,
    OsVersion.SP7,
    OsVersion.SL16_0,
    OsVersion.SL16_1,
    OsVersion.TUMBLEWEED,
]

# For which versions to create Application and Language Containers?
ALL_NONBASE_OS_VERSIONS: list[OsVersion] = [
    OsVersion.SP7,
    OsVersion.TUMBLEWEED,
    OsVersion.SL16_1,
]

# For which versions to create Application and Language Containers - only SLFO+
ALL_NONBASE_SLFO_OS_VERSIONS: list[OsVersion] = [
    OsVersion.TUMBLEWEED,
    OsVersion.SL16_1,
]

# For which versions to create Base Container Images?
ALL_BASE_OS_VERSIONS: list[OsVersion] = [
    OsVersion.SP7,
    OsVersion.TUMBLEWEED,
    OsVersion.SL16_0,
    OsVersion.SL16_1,
    OsVersion.SL16_2,
]

# List of SPs that are already under LTSS
ALL_OS_LTSS_VERSIONS: list[OsVersion] = [OsVersion.SP4, OsVersion.SP5, OsVersion.SP6]

# joint set of BASE, NON_BASE and LTSS versions
ALL_OS_VERSIONS: set[OsVersion] = {
    v for v in (*ALL_BASE_OS_VERSIONS, *ALL_NONBASE_OS_VERSIONS, *ALL_OS_LTSS_VERSIONS)
}

CAN_BE_LATEST_BASE_OS_VERSION: list[OsVersion] = [
    OsVersion.SP7,
    OsVersion.TUMBLEWEED,
]

CAN_BE_LATEST_OS_VERSION: list[OsVersion] = [
    OsVersion.SP7,
    OsVersion.TUMBLEWEED,
]

CAN_BE_LATEST_SLFO_OS_VERSION: list[OsVersion] = [
    OsVersion.SL16_1,
    OsVersion.TUMBLEWEED,
]

CAN_BE_LATEST_IN_MAJOR_OS_VERSION: list[OsVersion] = [
    OsVersion.SP7,
    OsVersion.SL16_1,
]

CAN_BE_SAC_VERSION: list[OsVersion] = [
    OsVersion.SP7,
    OsVersion.SL16_0,
]

# End of General Support Dates
_SUPPORTED_UNTIL_SLE: dict[OsVersion, datetime.date | None] = {
    OsVersion.SP4: datetime.date(2023, 12, 31),
    OsVersion.SP5: datetime.date(2024, 12, 31),
    OsVersion.SP6: datetime.date(2025, 12, 31),
    OsVersion.SP7: datetime.date(2031, 7, 31),
    OsVersion.SL16_0: datetime.date(2027, 11, 30),
    OsVersion.SL16_1: datetime.date(2028, 11, 30),
}


def get_supported_until_ltss(os_version: OsVersion) -> datetime.date | None:
    """Returns the end of LTSS for images under LTSS, otherwise end of general support if known"""
    match os_version:
        case OsVersion.SP4:
            return datetime.date(2026, 12, 31)
        case OsVersion.SP5:
            return datetime.date(2027, 12, 31)
        case OsVersion.SP6:
            return datetime.date(2028, 12, 31)
        case _:
            return _SUPPORTED_UNTIL_SLE.get(os_version)
