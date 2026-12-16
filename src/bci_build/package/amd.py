import json

import packaging
import requests
from jinja2 import Template

from bci_build.container_attributes import Arch
from bci_build.container_attributes import PackageType
from bci_build.container_attributes import SupportLevel
from bci_build.containercrate import ContainerCrate
from bci_build.os_version import OsVersion
from bci_build.package import DOCKERFILE_RUN
from bci_build.package import SET_BLKID_SCAN
from bci_build.package import _RELEASE_PLACEHOLDER
from bci_build.package import DevelopmentContainer
from bci_build.package import Package
from bci_build.package import generate_disk_size_constraints
from bci_build.package.helpers import generate_from_image_tag
from bci_build.package.thirdparty import ThirdPartyRepo
from bci_build.package.thirdparty import ThirdPartyRepoMixin
from bci_build.package.versions import AMD_DRIVER_JSON_PATH
from bci_build.repomdparser import RpmPackage

CUSTOM_END_TEMPLATE = Template(
    """
# decompress modules for getKmodsToSign (kmmmodule.go) since it expects uncompressed files
{{ DOCKERFILE_RUN }} \\
    find /lib/modules/{{ kernel_ga }} -name "*.ko.zst" -exec zstd -d --rm {} \\;; \\
    depmod {% if image.os_version.is_sl16 %}-m /lib/modules {% endif %}{{ kernel_ga }}

# copy modules to /opt since getKmodsToSign (kmmmodule.go) expects it there
{{ DOCKERFILE_RUN }} \\
    mkdir -p /target/opt/lib/modules/{{ kernel_ga }}/updates/dkms; \\
    cp /lib/modules/{{ kernel_ga }}/updates/amd* /target/opt/lib/modules/{{ kernel_ga }}/updates/dkms; \\
    cp /lib/modules/{{ kernel_ga }}/modules.* /target/opt/lib/modules/{{ kernel_ga }}/; \\
    cp -r /lib/modules/{{ kernel_ga }}/kernel /target/opt/lib/modules/{{ kernel_ga }}/kernel; \\
    depmod {% if image.os_version.is_sl16 %}-m /lib/modules {% endif %}-b /target/opt {{ kernel_ga }}

# copy firmware to /firmwareDir
{{ DOCKERFILE_RUN }} \\
    mkdir -p /target/firmwareDir/updates/amdgpu; \\
    cp -r /lib/firmware/updates/amdgpu/* /target/firmwareDir/updates/amdgpu; \\
    install -p -D /usr/share/doc/packages/amdgpu-dkms-firmware/LICENSE /target/usr/share/licenses/amdgpu-dkms-firmware/LICENSE

{{ DOCKERFILE_RUN }} if rpm --root /target -q compat-usrmerge-tools; then rpm --root /target -e compat-usrmerge-tools; fi
"""
)


KERNEL_GA_VERSIONS = {
    OsVersion.SP7: "6.4.0-150700.51",
    OsVersion.SL16_0: "6.12.0-160000.5",
    OsVersion.SL16_1: "6.12.0-160100.8",
}


class AMDDriverBCI(ThirdPartyRepoMixin, DevelopmentContainer):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.custom_end = SET_BLKID_SCAN if self.os_version.is_sle15 else ""

        self.extra_files.update(
            {
                "_constraints": generate_disk_size_constraints(4),
            }
        )

    @property
    def labelprefix(self) -> str:
        labelprefix = "com.suse"
        if self.os_version.is_tumbleweed:
            labelprefix = "org.opensuse"
        return f"{labelprefix}.third-party.{(self.custom_labelprefix_end or self.name)}"

    @property
    def registry_prefix(self):
        return "third-party"

    @property
    def build_tags(self) -> list[str]:
        # addition tags should match sles-15.7-6.4.0-150700.51-default-7.0.3
        return [
            f"{self.registry_prefix}/amd/amdgpu-driver:{self.image_ref_name}-{_RELEASE_PLACEHOLDER}",
            f"{self.registry_prefix}/amd/amdgpu-driver:{self.image_ref_name}",
        ] + [
            f"{self.registry_prefix}/amd/amdgpu-driver:sles-{self.os_version.os_version}-{v}-default-{self.tag_version}"
            for v in self.additional_versions
        ]

    @property
    def image_ref_name(self) -> str:
        return f"sles-%OS_VERSION_ID_SP%-{self.tag_version}"

    @property
    def build_name(self) -> str:
        return f"{self.name}-{self.tag_version}"

    @property
    def build_version(self) -> str:
        return f"{self.os_version.os_version}.{self.version}"

    @property
    def reference(self) -> str:
        return f"{self.registry}/{self.registry_prefix}/amd/amdgpu-driver:{self.image_ref_name}-{_RELEASE_PLACEHOLDER}"

    @property
    def pretty_reference(self) -> str:
        return f"{self.registry}/{self.registry_prefix}/amd/amdgpu-driver:{self.image_ref_name}"

    def fetch_rpm_packages(self) -> list[RpmPackage]:
        """Fetches all the required packages from the repository.

        Returns:
            list of :py:class:`RpmPackage` representing the downloaded rpms
        """
        if self._rpms:
            return self._rpms

        super().fetch_rpm_packages()

        if self.os_version == OsVersion.SP7:
            project = "SUSE:SLE-15-SP7:GA"
            repo = "pool"
            package = None
            version = "6.4.0"
            release = "150700.51.1"
            arches = self.exclusive_arch
            subpackages = [
                {
                    "name": "kernel-default",
                    "package": "kernel-default",
                },
                {
                    "name": "kernel-default-devel",
                    "package": "kernel-default",
                },
                {
                    "name": "kernel-syms",
                    "package": "kernel-syms",
                },
                {
                    "name": "kernel-devel",
                    "package": "kernel-source",
                    "no_arch": True,
                },
                {
                    "name": "kernel-macros",
                    "package": "kernel-source",
                    "no_arch": True,
                },
            ]
        elif self.os_version == OsVersion.SL16_0:
            project = "SUSE:SLFO:1.2"
            repo = "standard"
            package = "patchinfo.ga"
            version = "6.12.0"
            release = "160000.5.1"
            arches = self.exclusive_arch
            subpackages = [
                {
                    "name": "kernel-default",
                },
                {
                    "name": "kernel-default-devel",
                },
                {
                    "name": "kernel-syms",
                },
                {
                    "name": "kernel-devel",
                    "no_arch": True,
                },
                {
                    "name": "kernel-macros",
                    "no_arch": True,
                },
            ]
        elif self.os_version == OsVersion.SL16_1:
            project = "SUSE:SLFO:1.3"
            repo = "standard"
            package = "patchinfo.ga"
            version = "6.12.0"
            release = "160100.8.1"
            arches = self.exclusive_arch
            subpackages = [
                {
                    "name": "kernel-default",
                },
                {
                    "name": "kernel-default-devel",
                },
                {
                    "name": "kernel-syms",
                },
                {
                    "name": "kernel-devel",
                    "no_arch": True,
                },
                {
                    "name": "kernel-macros",
                    "no_arch": True,
                },
            ]
        else:
            raise ValueError(f"Unsupported OS version {self.os_version.os_version}")

        for subpkg in subpackages:
            subpkg_name = subpkg["name"]
            pkg_name = subpkg.get("package", package)
            no_arch = subpkg.get("no_arch", False)
            rel = subpkg.get("release", release)

            for arch in arches:
                filename_in_image = f"{subpkg_name}-{version}-{rel}.{arch}.rpm"

                if no_arch:
                    filename_in_repo = f"{subpkg_name}-{version}-{rel}.noarch.rpm"
                else:
                    filename_in_repo = f"{subpkg_name}-{version}-{rel}.{arch}.rpm"

                self._rpms.append(
                    RpmPackage(
                        name=subpkg_name,
                        arch=str(arch),
                        evr=("", version, rel),
                        filename=filename_in_image,
                        url=f"https://api.opensuse.org/public/build/{project}/{repo}/{arch}/{pkg_name}/{filename_in_repo}",
                    )
                )

        return self._rpms

    def prepare_template(self) -> None:
        super().prepare_template()

        kernel_ga_version = KERNEL_GA_VERSIONS[self.os_version]
        kernel_ga_rpms = filter(lambda p: p.name.startswith("kernel-"), self._rpms)

        # ensure Kernel packages exist, otherwise the build will fail
        for pkg in kernel_ga_rpms:
            requests.head(
                pkg.url, headers={"User-Agent": "BCI Generator"}
            ).raise_for_status()

        self.build_stage_custom_end += "\n" + CUSTOM_END_TEMPLATE.render(
            image=self,
            DOCKERFILE_RUN=DOCKERFILE_RUN,
            kernel_ga=f"{kernel_ga_version}-default",
        )


def _get_packages(os_version: OsVersion):
    packages: list[Package] = [
        Package("rpm-ndb" if os_version.is_sle15 else "rpm", PackageType.IMAGE),
        # needed by kernel GA packages
        # since kernel GA packages are using RemoteAssetUrl a few dependencies
        # are not solved by zypper automatically
        Package("awk", PackageType.BOOTSTRAP),
        Package("dwarves", PackageType.BOOTSTRAP),
        Package("elfutils", PackageType.BOOTSTRAP),
        Package("gcc", PackageType.BOOTSTRAP),
        Package("libelf-devel", PackageType.BOOTSTRAP),
        Package("pesign-obs-integration", PackageType.BOOTSTRAP),
        Package("zstd", PackageType.BOOTSTRAP),
        # build requirements for amdgpu-dkms
        Package("autoconf", PackageType.BOOTSTRAP),
        Package("automake", PackageType.BOOTSTRAP),
        Package("bc", PackageType.BOOTSTRAP),
        Package("bison", PackageType.BOOTSTRAP),
        Package("dracut", PackageType.BOOTSTRAP),
        Package("flex", PackageType.BOOTSTRAP),
        Package("gawk", PackageType.BOOTSTRAP),
        Package("libzstd-devel", PackageType.BOOTSTRAP),
        Package("make", PackageType.BOOTSTRAP),
        Package("mokutil", PackageType.BOOTSTRAP),
        Package("perl", PackageType.BOOTSTRAP),
        Package("perl-Bootloader", PackageType.BOOTSTRAP),
        Package("python3", PackageType.BOOTSTRAP),
        Package("python3-setuptools", PackageType.BOOTSTRAP),
        Package("python3-wheel", PackageType.BOOTSTRAP),
        # runtime requirement to load amdgpu-dkms
        Package("kmod", PackageType.IMAGE),
        *os_version.fips_compatibility_packages,
        *os_version.release_package_names,
    ]

    if os_version in [OsVersion.SL16_0, OsVersion.SL16_1]:
        packages += [
            # GA kernel explicitly requires gcc13
            Package("gcc13", PackageType.BOOTSTRAP),
            Package("suse-kernel-rpm-scriptlets", PackageType.BOOTSTRAP),
        ]

    return packages


with open(AMD_DRIVER_JSON_PATH, "r") as f:
    _AMD_DRIVER_VERSIONS = json.load(f)["supported"]


AMD_CONTAINERS: list[AMDDriverBCI] = []

for os_version in (OsVersion.SP7, OsVersion.SL16_0, OsVersion.SL16_1):
    for ver in _AMD_DRIVER_VERSIONS:
        v = packaging.version.parse(ver)

        # SLE 16.x only has version 31+
        if v.major < 31 and os_version.is_sl16:
            continue

        # SLE 16.1 only has version 31.70+
        if v.major == 31 and v.minor < 70 and os_version == OsVersion.SL16_1:
            continue

        # starting with 31.70, the repo for 16.x is called 16
        # before it was called 16.0 or 15.7.
        if v.major >= 31 and v.minor >= 70 and os_version.is_sl16:
            repo_os = "16"
        else:
            repo_os = os_version.os_version

        amd_repo = ThirdPartyRepo(
            name=f"radeon-{ver}-x86_64",
            arch=Arch.X86_64,
            url=f"https://repo.radeon.com/amdgpu/{ver}/sle/{repo_os}/main/x86_64/",
            key_url="https://repo.radeon.com/rocm/rocm.gpg.key",
        )

        AMD_CONTAINERS.append(
            AMDDriverBCI(
                os_version=os_version,
                version=ver,
                tag_version=ver,
                additional_versions=[KERNEL_GA_VERSIONS[os_version]],
                version_in_uid=True,
                use_build_flavor_in_tag=False,
                build_flavor=ver,
                name="amd-driver",
                pretty_name="AMD GPU Driver",
                license="GPL-2.0 WITH Linux-syscall-note",
                is_latest=False,
                from_image=generate_from_image_tag(os_version, "bci-base"),
                from_target_image=generate_from_image_tag(os_version, "bci-micro"),
                support_level=SupportLevel.L3,
                supported_until="",
                exclusive_arch=[Arch.X86_64],
                package_list=_get_packages(os_version),
                third_party_repos=[amd_repo],
                third_party_package_list=[
                    "amdgpu-dkms",
                    "amdgpu-dkms-firmware",
                    "dkms",
                ],
            )
        )

AMD_CRATE = ContainerCrate(AMD_CONTAINERS)
