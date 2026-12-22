"""PHP BCI containers"""

import enum
import textwrap
from itertools import product
from typing import Literal

from bci_build.container_attributes import TCP
from bci_build.container_attributes import SupportLevel
from bci_build.containercrate import ContainerCrate
from bci_build.os_version import ALL_NONBASE_SLFO_OS_VERSIONS
from bci_build.os_version import CAN_BE_LATEST_SLFO_OS_VERSION
from bci_build.os_version import OsVersion
from bci_build.package import DOCKERFILE_RUN
from bci_build.package import _BASH_SET
from bci_build.package import DevelopmentContainer
from bci_build.package.helpers import generate_from_image_tag
from bci_build.package.helpers import generate_systemd_tmpfiles_command
from bci_build.replacement import Replacement


@enum.unique
class PhpVariant(enum.Enum):
    """Supported PHP variant configurations."""

    cli = "PHP"
    apache = "PHP-Apache"
    fpm = "PHP-FPM"

    def __str__(self) -> str:
        return str(self.value)


def _php_entrypoint(variant: PhpVariant) -> str:
    """Generate the contents of the `docker-php-entrypoint` script for the
    given PHP variant.
    """
    cmd: str = {
        PhpVariant.cli: "php",
        PhpVariant.apache: "apache2-foreground",
        PhpVariant.fpm: "php-fpm",
    }[variant]
    return f"""#!/bin/sh
set -e

# first arg is `-f` or `--some-option`
if [ "${{1#-}}" != "$1" ]; then
	set -- {cmd} "$@"
fi

exec "$@"
"""


_EMPTY_SCRIPT = """#!/bin/sh
echo "This script is not required in this PHP container."
"""

_PHP_VERSION_T = Literal[8]
_PHP_VERSIONS: tuple[_PHP_VERSION_T, ...] = (8,)
_LATEST_PHP_VERSION = sorted(_PHP_VERSIONS, reverse=True)[0]


def _create_php_bci(
    os_version: OsVersion,
    php_variant: PhpVariant,
    php_version: _PHP_VERSION_T,
    build_flavor: str | None = None,
) -> DevelopmentContainer:
    """Create a PHP DevelopmentContainer with the specified variant, version,
    and optional build flavor (such as "base" or "micro").
    """

    assert php_version in _PHP_VERSIONS, f"PHP version {php_version} is not supported"
    common_end = textwrap.dedent("""
        COPY docker-php-source docker-php-entrypoint docker-php-ext-configure docker-php-ext-enable docker-php-ext-install /target/usr/local/bin/
        RUN chmod +x /target/usr/local/bin/docker-php-*
    """)
    build_stage_custom_end = None
    exposes_ports = None
    use_systemd_tmpfiles = os_version == OsVersion.TUMBLEWEED

    if php_variant == PhpVariant.apache:
        extra_pkgs = [f"apache2-mod_php{php_version}"]
        extra_env = {
            "APACHE_CONFDIR": "/etc/apache2",
        }
        # Tumbleweed apache has dropped envvars
        if os_version != OsVersion.TUMBLEWEED:
            extra_env["APACHE_ENVVARS"] = "/usr/sbin/envvars"
        exposes_ports = [TCP(80)]
        cmd = ["apache2-foreground"]
        build_stage_custom_end = (
            common_end
            + (
                generate_systemd_tmpfiles_command("apache2.conf", use_target=True)
                if use_systemd_tmpfiles
                else ""
            )
            + textwrap.dedent(f"""
            # create our own apache2-foreground from the systemd startup script
            {DOCKERFILE_RUN} sed 's|^exec $apache_bin|exec $apache_bin -DFOREGROUND|' /target/usr/sbin/start_apache2 > /target/usr/local/bin/apache2-foreground
            {DOCKERFILE_RUN} chmod +x /target/usr/local/bin/apache2-foreground
            """)
            # apache fails to start without its log folder
            + (
                ""
                if use_systemd_tmpfiles
                else f"{DOCKERFILE_RUN} install -d -m 0750 /target/var/log/apache2"
            )
        )

        custom_end = textwrap.dedent("""
            STOPSIGNAL SIGWINCH
            WORKDIR /srv/www/htdocs""")
    elif php_variant == PhpVariant.fpm:
        extra_pkgs = [f"php{php_version}-fpm"]
        extra_env = {}
        cmd = ["php-fpm"]
        exposes_ports = [TCP(9000)]

        build_stage_custom_end = common_end + textwrap.dedent(rf"""
            {DOCKERFILE_RUN} cd /target/etc/php{php_version}/fpm/; \
            test -e php-fpm.d/www.conf.default && cp -p php-fpm.d/www.conf.default php-fpm.d/www.conf; \
            test -e php-fpm.conf.default && cp -p php-fpm.conf.default php-fpm.conf; \
            {{ \
                echo '[global]'; \
                echo 'error_log = /proc/self/fd/2'; \
                echo; echo '; https://github.com/docker-library/php/pull/725#issuecomment-443540114'; echo 'log_limit = 8192'; \
                echo; \
                echo '[www]'; \
                echo '; if we send this to /proc/self/fd/1, it never appears'; \
                echo 'access.log = /proc/self/fd/2'; \
                echo; \
                echo 'clear_env = no'; \
                echo; \
                echo '; Ensure worker stdout and stderr are sent to the main error log.'; \
                echo 'catch_workers_output = yes'; \
                echo 'decorate_workers_output = no'; \
            }} | tee php-fpm.d/docker.conf; \
            {{ \
                echo '[global]'; \
                echo 'daemonize = no'; \
            }} | tee php-fpm.d/zz-docker.conf""")

        custom_end = textwrap.dedent("""
            WORKDIR /srv/www/htdocs

            # Override stop signal to stop process gracefully
            # https://github.com/php/php-src/blob/17baa87faddc2550def3ae7314236826bc1b1398/sapi/fpm/php-fpm.8.in#L163
            STOPSIGNAL SIGQUIT
            """)
    else:
        # required for the interactive shell to work
        extra_pkgs = [f"php{php_version}-readline"]
        extra_env = {}
        cmd = ["php", "-a"]
        custom_end = ""
        build_stage_custom_end = common_end

    is_micro = build_flavor == "micro"

    return DevelopmentContainer(
        name=str(php_variant).lower(),
        build_flavor=build_flavor,
        no_recommends=False,
        version="%%php_version%%",
        tag_version=php_version,
        from_target_image=(
            "opensuse/tumbleweed:latest"
            if os_version.is_tumbleweed and not is_micro
            else generate_from_image_tag(
                os_version, "bci-micro" if is_micro else "bci-base"
            )
        ),
        pretty_name=(
            f"{str(php_variant)} {php_version} runtime"
            if is_micro
            else f"{str(php_variant)} {php_version} development"
        ),
        package_name=f"{str(php_variant).lower()}{php_version}-image",
        additional_versions=(
            # plain version tag only on SP7 or tumbleweed
            ([str(php_version)] if not is_micro and os_version.is_tumbleweed else [])
            + ([f"{php_version}-{os_version.dist_id}"] if os_version.dist_id else [])
        ),
        os_version=os_version,
        is_latest=(
            php_version == _LATEST_PHP_VERSION
            and os_version in CAN_BE_LATEST_SLFO_OS_VERSION
            and not is_micro
        ),
        package_list=[
            f"php{php_version}",
            f"php{php_version}-cli",
            "php-composer2",
            f"php{php_version}-curl",
            f"php{php_version}-zip",
            f"php{php_version}-zlib",
            f"php{php_version}-phar",
            f"php{php_version}-mbstring",
        ]
        + os_version.lifecycle_data_pkg
        + os_version.fips_compatibility_packages
        + extra_pkgs,
        replacements_via_service=[
            Replacement("%%composer_version%%", package_name="php-composer2"),
            Replacement("%%php_version%%", package_name=f"php{php_version}"),
        ],
        cmd=cmd,
        support_level=SupportLevel.L3,
        entrypoint=["docker-php-entrypoint"],
        exposes_ports=exposes_ports,
        env={
            "PHP_VERSION": "%%php_version%%",
            "PHP_INI_DIR": f"/etc/php{php_version}/",
            "PHPIZE_DEPS": f"php{php_version}-devel awk make findutils",
            "COMPOSER_VERSION": "%%composer_version%%",
            **extra_env,
        },
        extra_files={
            "docker-php-entrypoint": _php_entrypoint(php_variant),
            "docker-php-source": _EMPTY_SCRIPT,
            "docker-php-ext-configure": _EMPTY_SCRIPT,
            "docker-php-ext-enable": _EMPTY_SCRIPT,
            "docker-php-ext-install": f"""#!/bin/bash
{_BASH_SET}

extensions=()

for ext in "$@"; do
    [[ "$ext" =~ ^- ]] || extensions+=("php{php_version}-$ext")
done

zypper -n install "${{extensions[@]}}"
""",
        },
        custom_end=custom_end,
        build_stage_custom_end=build_stage_custom_end,
    )


PHP_CONTAINERS = [
    _create_php_bci(os_version, variant, 8)
    for os_version, variant in product(
        (OsVersion.SP7,),
        (PhpVariant.cli, PhpVariant.apache, PhpVariant.fpm),
    )
] + [
    _create_php_bci(os_version, variant, 8, flavor)
    for os_version, variant, flavor in product(
        ALL_NONBASE_SLFO_OS_VERSIONS,
        (PhpVariant.cli, PhpVariant.apache, PhpVariant.fpm),
        ("base", "micro"),
    )
]


PHP_CRATE = ContainerCrate(PHP_CONTAINERS)
