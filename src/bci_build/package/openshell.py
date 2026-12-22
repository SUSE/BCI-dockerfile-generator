"""OpenShell related containers"""

from bci_build.container_attributes import Arch
from bci_build.container_attributes import SupportLevel
from bci_build.os_version import CAN_BE_LATEST_OS_VERSION
from bci_build.os_version import OsVersion
from bci_build.package import DOCKERFILE_RUN
from bci_build.package import DevelopmentContainer
from bci_build.package.helpers import generate_from_image_tag
from bci_build.package.helpers import generate_package_version_check
from bci_build.replacement import Replacement
from bci_build.util import ParseVersion

OPENSHELL_EXCLUSIVE_ARCH: list[Arch] = [Arch.AARCH64, Arch.X86_64]

OPENSHELL_SUPERVISOR_CONTAINERS = [
    DevelopmentContainer(
        name="openshell-supervisor",
        pretty_name="OpenShell sandbox supervisor",
        custom_description="OpenShell sandbox supervisor {based_on_container}. Used by the OpenShell Podman driver.",
        os_version=os_version,
        is_latest=os_version in CAN_BE_LATEST_OS_VERSION,
        is_singleton_image=True,
        version_in_uid=False,
        version=(openshell_version := "%%openshell_version%%"),
        exclusive_arch=OPENSHELL_EXCLUSIVE_ARCH,
        tag_version=(openshell_tag_version := "0"),
        from_target_image=generate_from_image_tag(os_version, "bci-micro"),
        package_list=["openshell-supervisor"],
        replacements_via_service=[
            Replacement(
                regex_in_build_description=openshell_version,
                package_name="openshell-supervisor",
            )
        ],
        license="Apache-2.0",
        entrypoint=["/openshell-supervisor"],
        custom_labelprefix_end="openshell.supervisor",
        support_level=SupportLevel.TECHPREVIEW,
        build_stage_custom_end=(
            generate_package_version_check(
                "openshell-supervisor",
                openshell_tag_version,
                parse_version=ParseVersion.MAJOR,
                use_target=True,
            )
            + f"\n# the driver hardcodes /openshell-supervisor\n"
            f"{DOCKERFILE_RUN} ln -s usr/bin/openshell-supervisor /target/openshell-supervisor"
        ),
    )
    for os_version in (OsVersion.TUMBLEWEED, OsVersion.SL16_2)
]

OPENSHELL_SANDBOX_CONTAINERS = [
    DevelopmentContainer(
        name="openshell-sandbox",
        pretty_name="OpenShell sandbox runtime",
        custom_description="OpenShell sandbox runtime {based_on_container}. Used for workload containers by the OpenShell Podman driver.",
        os_version=os_version,
        is_latest=os_version in CAN_BE_LATEST_OS_VERSION,
        is_singleton_image=True,
        version_in_uid=False,
        version=(openshell_version := "%%openshell_version%%"),
        exclusive_arch=OPENSHELL_EXCLUSIVE_ARCH,
        tag_version=(openshell_tag_version := "0"),
        from_target_image=generate_from_image_tag(os_version, "bci-nano"),
        package_list=["openshell-sandbox"],
        replacements_via_service=[
            Replacement(
                regex_in_build_description=openshell_version,
                package_name="openshell-sandbox",
            )
        ],
        license="Apache-2.0",
        entrypoint_user="65532:65532",
        entrypoint=["/openshell-sandbox"],
        custom_labelprefix_end="openshell.sandbox",
        support_level=SupportLevel.TECHPREVIEW,
        build_stage_custom_end=(
            generate_package_version_check(
                "openshell-sandbox",
                openshell_tag_version,
                parse_version=ParseVersion.MAJOR,
                use_target=True,
            )
            + f"\n# the driver hardcodes /openshell-sandbox\n"
            f"{DOCKERFILE_RUN} ln -s usr/bin/openshell-sandbox /target/openshell-sandbox"
        ),
    )
    for os_version in (OsVersion.TUMBLEWEED, OsVersion.SL16_2)
]
