"""The PostgreSQL database container definitions."""

from pathlib import Path

from bci_build.container_attributes import TCP
from bci_build.container_attributes import SupportLevel
from bci_build.containercrate import ContainerCrate
from bci_build.os_version import CAN_BE_LATEST_OS_VERSION
from bci_build.os_version import _SUPPORTED_UNTIL_SLE
from bci_build.os_version import OsVersion
from bci_build.package import DOCKERFILE_RUN
from bci_build.package import SET_BLKID_SCAN
from bci_build.package import ApplicationStackContainer
from bci_build.package import StableUser
from bci_build.package import generate_disk_size_constraints
from bci_build.package.helpers import generate_from_image_tag
from bci_build.replacement import Replacement
from bci_build.util import ParseVersion

_POSTGRES_ENTRYPOINT = (
    Path(__file__).parent / "postgres" / "entrypoint.sh"
).read_bytes()
_POSTGRES_LICENSE = (Path(__file__).parent / "postgres" / "LICENSE").read_bytes()

# first list the SLE15 versions, then the TW specific versions
_POSTGRES_MAJOR_VERSIONS = [18, 17, 16, 15, 14] + [13, 18, 19]
# postgres versions that supports stable user id and stable group ids
# starting from version _STABLE_USER_GROUP_ID_SUPPORTED_SINCE
_STABLE_USER_GROUP_ID_SUPPORTED_SINCE = 18
POSTGRES_CONTAINERS = [
    ApplicationStackContainer(
        name="postgres",
        package_name=f"postgres-{ver}-image",
        os_version=os_version,
        is_latest=(
            ver == _POSTGRES_MAJOR_VERSIONS[0]
            and os_version in CAN_BE_LATEST_OS_VERSION
            and flavor == "default"
        ),
        pretty_name=f"PostgreSQL {ver}",
        build_flavor=flavor,
        use_build_flavor_in_tag=(flavor != "default"),
        support_level=SupportLevel.ACC,
        supported_until=(
            _SUPPORTED_UNTIL_SLE[os_version]
            if os_version in (OsVersion.SP5, OsVersion.SP6)
            else None
        ),
        from_target_image=generate_from_image_tag(os_version, "bci-micro"),
        package_list=sorted(
            [
                "libpq5",
                f"postgresql{ver}-server",
                "findutils",
                "grep",
                "sed",
                "tar",
                "gzip",
                "zstd",
                "util-linux",  # for setpriv :-(
            ]
            + os_version.fips_compatibility_packages
            + (["coreutils-single"] if not os_version.is_sle15 else ["coreutils"])
            + (
                [
                    f"postgresql{ver}-contrib",
                    f"postgresql{ver}-pgvector",
                ]
                if flavor == "contrib"
                else []
            )
        ),
        version="%%pg_patch_version%%",
        tag_version=str(ver),
        min_release_counter={
            OsVersion.SP7: 70 if ver == 16 else 60,
        },
        additional_versions=[
            "%%pg_minor_version%%"
            if flavor == "default"
            else f"%%pg_minor_version%%-{flavor}"
        ],
        entrypoint=["/usr/local/bin/docker-entrypoint.sh"],
        cmd=["postgres"],
        env={
            "LANG": "en_US.utf8",
            "PG_MAJOR": f"{ver}",
            "PG_VERSION": "%%pg_minor_version%%",
            "PGDATA": "/var/lib/pgsql/data",
        },
        license="PostgreSQL",
        extra_files={
            "docker-entrypoint.sh": _POSTGRES_ENTRYPOINT,
            "LICENSE": _POSTGRES_LICENSE,
            # prevent ftbfs on workers with a root partition with 4GB
            "_constraints": generate_disk_size_constraints(8),
        },
        replacements_via_service=[
            Replacement(
                regex_in_build_description="%%pg_minor_version%%",
                package_name=f"postgresql{ver}-server",
                parse_version=ParseVersion.MINOR,
            ),
            Replacement(
                regex_in_build_description="%%pg_patch_version%%",
                package_name=f"postgresql{ver}-server",
                parse_version=ParseVersion.PATCH,
            ),
        ],
        volumes=["$PGDATA"],
        exposes_ports=[TCP(5432)],
        user_chown=(
            StableUser(
                user_name="postgres",
                user_id=999,
                group_name="postgres",
                group_id=999,
            )
        )
        if ver >= _STABLE_USER_GROUP_ID_SUPPORTED_SINCE
        else None,
        custom_end=(f"{SET_BLKID_SCAN}\n" if os_version.is_sle15 else "")
        + (
            rf"""COPY docker-entrypoint.sh /usr/local/bin/
{DOCKERFILE_RUN} chmod +x /usr/local/bin/docker-entrypoint.sh; \
    sed -i -e 's/exec gosu postgres "/exec setpriv --reuid=postgres --regid=postgres --clear-groups -- "/g' /usr/local/bin/docker-entrypoint.sh; \
    mkdir /docker-entrypoint-initdb.d; \
    install -m 1775 -o postgres -g postgres -d /run/postgresql; \
    install -d -m 0700 -o postgres -g postgres $PGDATA; \
    sed -ri "s|^#?(listen_addresses)\s*=\s*\S+.*|\1 = '*'|" /usr/share/postgresql{ver}/postgresql.conf.sample
STOPSIGNAL SIGINT
HEALTHCHECK --interval=10s --start-period=10s --timeout=5s \
    CMD pg_isready -U ${{POSTGRES_USER:-postgres}} -h localhost -p 5432
"""
        ),
    )
    for ver, os_version in (
        [(14, OsVersion.TUMBLEWEED)]
        + [(15, OsVersion.TUMBLEWEED)]
        + [
            (16, variant)
            for variant in (
                OsVersion.SP7,
                OsVersion.SL16_1,
                OsVersion.TUMBLEWEED,
            )
        ]
        + [
            (17, variant)
            for variant in (
                OsVersion.SP7,
                OsVersion.SL16_1,
                OsVersion.TUMBLEWEED,
            )
        ]
        + [
            (18, variant)
            for variant in (
                OsVersion.SP7,
                OsVersion.SL16_1,
                OsVersion.TUMBLEWEED,
            )
        ]
        + [(19, OsVersion.TUMBLEWEED)]
    )
    for flavor in ("default", "contrib")
]

POSTGRES_CRATE = ContainerCrate(POSTGRES_CONTAINERS)
