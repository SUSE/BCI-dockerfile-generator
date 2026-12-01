from datetime import date

import pytest

from bci_build.container_attributes import TCP
from bci_build.container_attributes import Arch
from bci_build.container_attributes import BuildType
from bci_build.container_attributes import PackageType
from bci_build.container_attributes import SupportLevel
from bci_build.os_version import OsVersion
from bci_build.package import ApplicationStackContainer
from bci_build.package import DevelopmentContainer
from bci_build.package import OsContainer
from bci_build.package import Package
from bci_build.package import _build_tag_prefix
from bci_build.registry import publish_registry
from bci_build.templates import DOCKERFILE_TEMPLATE
from bci_build.templates import KIWI_TEMPLATE


@pytest.mark.parametrize(
    "dockerfile,kiwi_xml,image",
    [
        (
            """# SPDX-License-Identifier: MIT

# Copyright header

#!UseOBSRepositories

#!BuildTag: bci/test:27-%RELEASE%
#!BuildTag: bci/test:27
#!BuildName: bci-test-27
#!BuildVersion: 15.7.27
FROM registry.suse.com/bci/bci-base:15.7

RUN \\
    zypper -n install --no-recommends gcc emacs

# cleanup logs and temporary files
RUN zypper -n clean -a; \\
    ##LOGCLEAN##
# set the day of last password change to empty
RUN sed -i 's/^\\([^:]*:[^:]*:\\)[^:]*\\(:.*\\)$/\\1\\2/' /etc/shadow

# Define labels according to https://en.opensuse.org/Building_derived_containers
# labelprefix=com.suse.bci.test
LABEL org.opencontainers.image.authors="https://github.com/SUSE/bci/discussions"
LABEL org.opencontainers.image.title="SLE BCI Test"
LABEL org.opencontainers.image.description="Test container based on the SUSE Linux Enterprise Base Container Image."
LABEL org.opencontainers.image.version="27"
LABEL org.opencontainers.image.url="https://www.suse.com/products/base-container-images/"
LABEL org.opencontainers.image.created="%BUILDTIME%"
LABEL org.opencontainers.image.vendor="SUSE LLC"
LABEL org.opencontainers.image.source="%SOURCEURL%"
LABEL org.opencontainers.image.ref.name="27-%RELEASE%"
LABEL org.opensuse.reference="registry.suse.com/bci/test:27-%RELEASE%"
LABEL org.openbuildservice.disturl="%DISTURL%"
LABEL com.suse.supportlevel="techpreview"
LABEL com.suse.supportlevel.until="2024-02-01"
LABEL com.suse.eula="sle-bci"
LABEL com.suse.lifecycle-url="https://www.suse.com/lifecycle#suse-linux-enterprise-server-15"
LABEL com.suse.release-stage="released"
# endlabelprefix
LABEL org.opencontainers.image.base.name="%BASE_REFNAME%"
LABEL org.opencontainers.image.base.digest="%BASE_DIGEST%"
LABEL io.artifacthub.package.readme-url="%SOURCEURL_WITH(README.md)%"
COPY test.el .
RUN emacs -Q --batch test.el
""",
            """<?xml version="1.0" encoding="utf-8"?>
<!-- SPDX-License-Identifier: MIT -->
<!--
Copyright header
-->
<!-- OBS-AddTag: bci/test:27-%RELEASE% bci/test:27 -->
<!-- OBS-Imagerepo: obsrepositories:/ -->

<image schemaversion="7.4" name="test-27-image" xmlns:suse_label_helper="com.suse.label_helper">
  <description type="system">
    <author>SUSE LLC</author>
    <contact>https://www.suse.com/</contact>
    <specification>SLE BCI Test Container Image</specification>
  </description>
  <preferences>
    <type image="docker" derived_from="obsrepositories:/bci/bci-base#15.7">
      <containerconfig
          name="bci/test"
          tag="27-%RELEASE%"
          additionaltags="27">
        <labels>
          <suse_label_helper:add_prefix prefix="com.suse.bci.test">
            <label name="org.opencontainers.image.authors" value="https://github.com/SUSE/bci/discussions"/>
            <label name="org.opencontainers.image.title" value="SLE BCI Test"/>
            <label name="org.opencontainers.image.description" value="Test container based on the SUSE Linux Enterprise Base Container Image."/>
            <label name="org.opencontainers.image.version" value="27"/>
            <label name="org.opencontainers.image.created" value="%BUILDTIME%"/>
            <label name="org.opencontainers.image.vendor" value="SUSE LLC"/>
            <label name="org.opencontainers.image.source" value="%SOURCEURL%"/>
            <label name="org.opencontainers.image.url" value="https://www.suse.com/products/base-container-images/"/>
            <label name="org.opencontainers.image.ref.name" value="27-%RELEASE%"/>
            <label name="org.opensuse.reference" value="registry.suse.com/bci/test:27-%RELEASE%"/>
            <label name="org.openbuildservice.disturl" value="%DISTURL%"/>
            <label name="com.suse.supportlevel" value="techpreview"/>
            <label name="com.suse.supportlevel.until" value="2024-02-01"/>
            <label name="com.suse.eula" value="sle-bci"/>
            <label name="com.suse.release-stage" value="released"/>
            <label name="com.suse.lifecycle-url" value="https://www.suse.com/lifecycle#suse-linux-enterprise-server-15"/>
          </suse_label_helper:add_prefix>
          <label name="org.opencontainers.image.base.name" value="%BASE_REFNAME%"/>
          <label name="org.opencontainers.image.base.digest" value="%BASE_DIGEST%"/>
          <label name="io.artifacthub.package.readme-url" value="%SOURCEURL_WITH(README.md)%"/>
        </labels>
      </containerconfig>
    </type>
    <version>15.7.27</version>
    <packagemanager>zypper</packagemanager>
    <rpm-excludedocs>true</rpm-excludedocs>
  </preferences>
  <repository type="rpm-md">
    <source path="obsrepositories:/"/>
  </repository>
  <packages type="image">
    <package name="gcc"/>
    <package name="emacs"/>
  </packages>

</image>""",
            DevelopmentContainer(
                name="test",
                pretty_name="Test",
                supported_until=date(2024, 2, 1),
                package_list=["gcc", "emacs"],
                package_name="test-image",
                os_version=OsVersion.SP7,
                version="27",
                custom_end="""COPY test.el .
RUN emacs -Q --batch test.el
""",
            ),
        ),
        (
            """# SPDX-License-Identifier: MIT

# Copyright header

#!UseOBSRepositories

#!BuildTag: bci/test:%%emacs_ver%%-1.%RELEASE%
#!BuildTag: bci/test:%%emacs_ver%%
#!BuildTag: bci/test:stable
#!BuildName: bci-test-stable
#!BuildVersion: 16.2
#!BuildRelease: 10
FROM bci/bci-base:16.2beta

RUN \\
    zypper -n install --no-recommends gcc emacs

# cleanup logs and temporary files
RUN zypper -n clean -a; \\
    ##LOGCLEAN##
# set the day of last password change to empty
RUN sed -i 's/^\\([^:]*:[^:]*:\\)[^:]*\\(:.*\\)$/\\1\\2/' /etc/shadow

# Define labels according to https://en.opensuse.org/Building_derived_containers
# labelprefix=com.suse.bci.test
LABEL org.opencontainers.image.authors="https://github.com/SUSE/bci/discussions"
LABEL org.opencontainers.image.title="SUSE Linux BCI DevelopmentContainer Test"
LABEL org.opencontainers.image.description="DevelopmentContainer Test container based on the SUSE Linux Base Container Image."
LABEL org.opencontainers.image.version="%%emacs_ver%%"
LABEL org.opencontainers.image.url="https://www.suse.com/products/base-container-images/"
LABEL org.opencontainers.image.created="%BUILDTIME%"
LABEL org.opencontainers.image.vendor="SUSE LLC"
LABEL org.opencontainers.image.source="%SOURCEURL%"
LABEL org.opencontainers.image.ref.name="%%emacs_ver%%-1.%RELEASE%"
LABEL org.opensuse.reference="registry.suse.com/bci/test:%%emacs_ver%%-1.%RELEASE%"
LABEL org.openbuildservice.disturl="%DISTURL%"
LABEL com.suse.supportlevel="techpreview"
LABEL com.suse.eula="sle-beta"
LABEL com.suse.lifecycle-url="https://www.suse.com/lifecycle#suse-linux-enterprise-server-16"
LABEL com.suse.release-stage="beta"
# endlabelprefix
LABEL io.artifacthub.package.readme-url="%SOURCEURL_WITH(README.md)%"
""",
            """<?xml version="1.0" encoding="utf-8"?>
<!-- SPDX-License-Identifier: MIT -->
<!--
Copyright header
-->
<!-- OBS-AddTag: bci/test:stable-1.%RELEASE% bci/test:stable bci/test:%%emacs_ver%%-1.%RELEASE% bci/test:%%emacs_ver%% -->
<!-- OBS-Imagerepo: obsrepositories:/ -->

<image schemaversion="7.4" name="test-%%emacs_ver%%-image" xmlns:suse_label_helper="com.suse.label_helper">
  <description type="system">
    <author>SUSE LLC</author>
    <contact>https://www.suse.com/</contact>
    <specification>SUSE Linux BCI DevelopmentContainer Test Container Image</specification>
  </description>
  <preferences>
    <type image="docker" derived_from="obsrepositories:/bci/bci-base#16.2beta">
      <containerconfig
          name="bci/test"
          tag="stable-1.%RELEASE%"
          additionaltags="stable,%%emacs_ver%%-1.%RELEASE%,%%emacs_ver%%">
        <labels>
          <suse_label_helper:add_prefix prefix="com.suse.bci.test">
            <label name="org.opencontainers.image.authors" value="https://github.com/SUSE/bci/discussions"/>
            <label name="org.opencontainers.image.title" value="SUSE Linux BCI DevelopmentContainer Test"/>
            <label name="org.opencontainers.image.description" value="DevelopmentContainer Test container based on the SUSE Linux Base Container Image."/>
            <label name="org.opencontainers.image.version" value="%%emacs_ver%%"/>
            <label name="org.opencontainers.image.created" value="%BUILDTIME%"/>
            <label name="org.opencontainers.image.vendor" value="SUSE LLC"/>
            <label name="org.opencontainers.image.source" value="%SOURCEURL%"/>
            <label name="org.opencontainers.image.url" value="https://www.suse.com/products/base-container-images/"/>
            <label name="org.opencontainers.image.ref.name" value="%%emacs_ver%%-1.%RELEASE%"/>
            <label name="org.opensuse.reference" value="registry.suse.com/bci/test:%%emacs_ver%%-1.%RELEASE%"/>
            <label name="org.openbuildservice.disturl" value="%DISTURL%"/>
            <label name="com.suse.supportlevel" value="techpreview"/>
            <label name="com.suse.eula" value="sle-beta"/>
            <label name="com.suse.release-stage" value="beta"/>
            <label name="com.suse.lifecycle-url" value="https://www.suse.com/lifecycle#suse-linux-enterprise-server-16"/>
          </suse_label_helper:add_prefix>
          <label name="io.artifacthub.package.readme-url" value="%SOURCEURL_WITH(README.md)%"/>
        </labels>
      </containerconfig>
    </type>
    <version>16.2</version>
    <packagemanager>zypper</packagemanager>
    <rpm-excludedocs>true</rpm-excludedocs>
  </preferences>
  <repository type="rpm-md">
    <source path="obsrepositories:/"/>
  </repository>
  <packages type="image">
    <package name="gcc"/>
    <package name="emacs"/>
  </packages>

</image>""",
            DevelopmentContainer(
                name="test",
                pretty_name="DevelopmentContainer Test",
                package_list=["gcc", "emacs"],
                package_name="test-image",
                stability_tag="stable",
                os_version=OsVersion.SL16_2,
                version="%%emacs_ver%%",
                min_release_counter={OsVersion.SL16_2: 10},
            ),
        ),
        (
            """# SPDX-License-Identifier: MIT

# Copyright header

#!UseOBSRepositories

#!BuildTag: bci/test:29-%RELEASE%
#!BuildTag: bci/test:29
#!BuildName: bci-test-29
#!BuildVersion: 15.7.29
FROM registry.suse.com/bci/bci-base:15.7

RUN \\
    zypper -n install --no-recommends gcc emacs

# cleanup logs and temporary files
RUN zypper -n clean -a; \\
    ##LOGCLEAN##
# set the day of last password change to empty
RUN sed -i 's/^\\([^:]*:[^:]*:\\)[^:]*\\(:.*\\)$/\\1\\2/' /etc/shadow

# Define labels according to https://en.opensuse.org/Building_derived_containers
# labelprefix=com.suse.bci.test
LABEL org.opencontainers.image.authors="https://github.com/SUSE/bci/discussions"
LABEL org.opencontainers.image.title="SLE BCI Test"
LABEL org.opencontainers.image.description="Test container based on the SUSE Linux Enterprise Base Container Image."
LABEL org.opencontainers.image.version="29"
LABEL org.opencontainers.image.url="https://www.suse.com/products/base-container-images/"
LABEL org.opencontainers.image.created="%BUILDTIME%"
LABEL org.opencontainers.image.vendor="SUSE LLC"
LABEL org.opencontainers.image.source="%SOURCEURL%"
LABEL org.opencontainers.image.ref.name="29-%RELEASE%"
LABEL org.opensuse.reference="registry.suse.com/bci/test:29-%RELEASE%"
LABEL org.openbuildservice.disturl="%DISTURL%"
LABEL com.suse.supportlevel="techpreview"
LABEL com.suse.eula="sle-bci"
LABEL com.suse.lifecycle-url="https://www.suse.com/lifecycle#suse-linux-enterprise-server-15"
LABEL com.suse.release-stage="released"
# endlabelprefix
LABEL org.opencontainers.image.base.name="%BASE_REFNAME%"
LABEL org.opencontainers.image.base.digest="%BASE_DIGEST%"
LABEL io.artifacthub.package.readme-url="%SOURCEURL_WITH(README.md)%"
USER emacs""",
            """<?xml version="1.0" encoding="utf-8"?>
<!-- SPDX-License-Identifier: MIT -->
<!--
Copyright header
-->
<!-- OBS-AddTag: bci/test:29-%RELEASE% bci/test:29 -->
<!-- OBS-Imagerepo: obsrepositories:/ -->

<image schemaversion="7.4" name="test-29-image" xmlns:suse_label_helper="com.suse.label_helper">
  <description type="system">
    <author>SUSE LLC</author>
    <contact>https://www.suse.com/</contact>
    <specification>SLE BCI Test Container Image</specification>
  </description>
  <preferences>
    <type image="docker" derived_from="obsrepositories:/bci/bci-base#15.7">
      <containerconfig
          name="bci/test"
          tag="29-%RELEASE%"
          additionaltags="29"
          user="emacs">
        <labels>
          <suse_label_helper:add_prefix prefix="com.suse.bci.test">
            <label name="org.opencontainers.image.authors" value="https://github.com/SUSE/bci/discussions"/>
            <label name="org.opencontainers.image.title" value="SLE BCI Test"/>
            <label name="org.opencontainers.image.description" value="Test container based on the SUSE Linux Enterprise Base Container Image."/>
            <label name="org.opencontainers.image.version" value="29"/>
            <label name="org.opencontainers.image.created" value="%BUILDTIME%"/>
            <label name="org.opencontainers.image.vendor" value="SUSE LLC"/>
            <label name="org.opencontainers.image.source" value="%SOURCEURL%"/>
            <label name="org.opencontainers.image.url" value="https://www.suse.com/products/base-container-images/"/>
            <label name="org.opencontainers.image.ref.name" value="29-%RELEASE%"/>
            <label name="org.opensuse.reference" value="registry.suse.com/bci/test:29-%RELEASE%"/>
            <label name="org.openbuildservice.disturl" value="%DISTURL%"/>
            <label name="com.suse.supportlevel" value="techpreview"/>
            <label name="com.suse.eula" value="sle-bci"/>
            <label name="com.suse.release-stage" value="released"/>
            <label name="com.suse.lifecycle-url" value="https://www.suse.com/lifecycle#suse-linux-enterprise-server-15"/>
          </suse_label_helper:add_prefix>
          <label name="org.opencontainers.image.base.name" value="%BASE_REFNAME%"/>
          <label name="org.opencontainers.image.base.digest" value="%BASE_DIGEST%"/>
          <label name="io.artifacthub.package.readme-url" value="%SOURCEURL_WITH(README.md)%"/>
        </labels>
      </containerconfig>
    </type>
    <version>15.7.29</version>
    <packagemanager>zypper</packagemanager>
    <rpm-excludedocs>true</rpm-excludedocs>
  </preferences>
  <repository type="rpm-md">
    <source path="obsrepositories:/"/>
  </repository>
  <packages type="image">
    <package name="gcc"/>
    <package name="emacs"/>
  </packages>

</image>""",
            DevelopmentContainer(
                name="test",
                pretty_name="Test",
                package_list=["gcc", "emacs"],
                package_name="emacs-image",
                os_version=OsVersion.SP7,
                entrypoint_user="emacs",
                version="29",
            ),
        ),
        (
            """# SPDX-License-Identifier: BSD

# Copyright header

#!UseOBSRepositories
#!ExclusiveArch: x86_64 s390x
#!BuildTag: opensuse/bci/test:28.2-%RELEASE%
#!BuildTag: opensuse/bci/test:28.2
#!BuildTag: opensuse/bci/test:28
#!BuildTag: opensuse/bci/test:latest
#!BuildTag: opensuse/bci/emacs:28.2-%RELEASE%
#!BuildTag: opensuse/bci/emacs:28.2
#!BuildTag: opensuse/bci/emacs:28
#!BuildTag: opensuse/bci/emacs:latest

#!BuildRelease: 50
FROM suse/base:18

RUN \\
    zypper -n install --no-recommends gcc emacs

# cleanup logs and temporary files
RUN zypper -n clean -a; \\
    ##LOGCLEAN##
# set the day of last password change to empty
RUN sed -i 's/^\\([^:]*:[^:]*:\\)[^:]*\\(:.*\\)$/\\1\\2/' /etc/shadow

# Define labels according to https://en.opensuse.org/Building_derived_containers
# labelprefix=org.opensuse.bci.test
LABEL org.opencontainers.image.authors="invalid@suse.com"
LABEL org.opencontainers.image.title="openSUSE Tumbleweed BCI Tumbleweed Emacs"
LABEL org.opencontainers.image.description="Tumbleweed Emacs container based on the openSUSE Tumbleweed Base Container Image."
LABEL org.opencontainers.image.version="28.2"
LABEL org.opencontainers.image.url="https://www.opensuse.org"
LABEL org.opencontainers.image.created="%BUILDTIME%"
LABEL org.opencontainers.image.vendor="openSUSE Project"
LABEL org.opencontainers.image.source="%SOURCEURL%"
LABEL org.opencontainers.image.ref.name="28.2-%RELEASE%"
LABEL org.opensuse.reference="registry.opensuse.org/opensuse/bci/test:28.2-%RELEASE%"
LABEL org.openbuildservice.disturl="%DISTURL%"
LABEL org.opensuse.lifecycle-url="https://en.opensuse.org/Lifetime#openSUSE_BCI"
LABEL org.opensuse.release-stage="released"
# endlabelprefix
LABEL io.artifacthub.package.readme-url="%SOURCEURL_WITH(README.md)%"
LABEL io.artifacthub.package.logo-url="https://suse.com/assets/emacs-logo.svg"
LABEL emacs_version="28"
LABEL GCC_version="15"
ENV EMACS_VERSION="28"
ENV GPP_path="/usr/bin/g++"
ENV ZZZ="LAST VALUE"
ENTRYPOINT ["/usr/bin/emacs"]
CMD ["/usr/bin/gcc"]
EXPOSE 22/tcp 1111/tcp
RUN emacs -Q --batch
VOLUME /bin/ /usr/bin/""",
            """<?xml version="1.0" encoding="utf-8"?>
<!-- SPDX-License-Identifier: BSD -->
<!--
Copyright header
-->
<!-- OBS-AddTag: opensuse/bci/test:28.2-%RELEASE% opensuse/bci/test:28.2 opensuse/bci/test:28 opensuse/bci/test:latest opensuse/bci/emacs:28.2-%RELEASE% opensuse/bci/emacs:28.2 opensuse/bci/emacs:28 opensuse/bci/emacs:latest -->
<!-- OBS-ExclusiveArch: x86_64 s390x -->
<!-- OBS-Imagerepo: obsrepositories:/ -->

<image schemaversion="7.4" name="test-28-image" xmlns:suse_label_helper="com.suse.label_helper">
  <description type="system">
    <author>openSUSE Project</author>
    <contact>https://www.suse.com/</contact>
    <specification>openSUSE Tumbleweed BCI Tumbleweed Emacs Container Image</specification>
  </description>
  <preferences>
    <type image="docker" derived_from="obsrepositories:/suse/base#18">
      <containerconfig
          name="opensuse/bci/test"
          tag="28.2-%RELEASE%"
          additionaltags="28.2,28,latest">
        <labels>
          <suse_label_helper:add_prefix prefix="org.opensuse.bci.test">
            <label name="org.opencontainers.image.authors" value="invalid@suse.com"/>
            <label name="org.opencontainers.image.title" value="openSUSE Tumbleweed BCI Tumbleweed Emacs"/>
            <label name="org.opencontainers.image.description" value="Tumbleweed Emacs container based on the openSUSE Tumbleweed Base Container Image."/>
            <label name="org.opencontainers.image.version" value="28.2"/>
            <label name="org.opencontainers.image.created" value="%BUILDTIME%"/>
            <label name="org.opencontainers.image.vendor" value="openSUSE Project"/>
            <label name="org.opencontainers.image.source" value="%SOURCEURL%"/>
            <label name="org.opencontainers.image.url" value="https://www.opensuse.org"/>
            <label name="org.opencontainers.image.ref.name" value="28.2-%RELEASE%"/>
            <label name="org.opensuse.reference" value="registry.opensuse.org/opensuse/bci/test:28.2-%RELEASE%"/>
            <label name="org.openbuildservice.disturl" value="%DISTURL%"/>
            <label name="org.opensuse.release-stage" value="released"/>
            <label name="org.opensuse.lifecycle-url" value="https://en.opensuse.org/Lifetime#openSUSE_BCI"/>
            <label name="emacs_version" value="28"/>
            <label name="GCC_version" value="15"/>
          </suse_label_helper:add_prefix>
          <label name="io.artifacthub.package.readme-url" value="%SOURCEURL_WITH(README.md)%"/>
          <label name="io.artifacthub.package.logo-url" value="https://suse.com/assets/emacs-logo.svg"/>
        </labels>
        <subcommand execute="/usr/bin/gcc"/>
        <entrypoint execute="/usr/bin/emacs"/>
        <volumes>
          <volume name="/bin/" />
          <volume name="/usr/bin/" />
        </volumes>
        <expose>
          <port number="22/tcp" />
          <port number="1111/tcp" />
        </expose>
        <environment>
          <env name="EMACS_VERSION" value="28"/>
          <env name="GPP_path" value="/usr/bin/g++"/>
          <env name="ZZZ" value="LAST VALUE"/>
        </environment>

      </containerconfig>
    </type>
    <version>__CURRENT_YEAR__.0.28</version>
    <packagemanager>zypper</packagemanager>
    <rpm-excludedocs>true</rpm-excludedocs>
  </preferences>
  <repository type="rpm-md">
    <source path="obsrepositories:/"/>
  </repository>
  <packages type="image">
    <package name="gcc"/>
    <package name="emacs"/>
  </packages>

</image>""".replace("__CURRENT_YEAR__", str(date.today().year)),
            DevelopmentContainer(
                exclusive_arch=[Arch.X86_64, Arch.S390X],
                name="test",
                pretty_name="Tumbleweed Emacs",
                package_list=["gcc", "emacs"],
                package_name="test-image",
                os_version=OsVersion.TUMBLEWEED,
                is_latest=True,
                from_image="suse/base:18",
                entrypoint=["/usr/bin/emacs"],
                cmd=["/usr/bin/gcc"],
                oci_authors="invalid@suse.com",
                logo_url="https://suse.com/assets/emacs-logo.svg",
                volumes=["/bin/", "/usr/bin/"],
                # does nothing on TW
                supported_until=date(2024, 2, 1),
                exposes_ports=[TCP(22), TCP(1111)],
                license="BSD",
                version="28.2",
                tag_version="28",
                min_release_counter={OsVersion.TUMBLEWEED: 50},
                additional_names=["emacs"],
                extra_labels={"emacs_version": "28", "GCC_version": "15"},
                env={
                    "ZZZ": "LAST VALUE",
                    "EMACS_VERSION": 28,
                    "GPP_path": "/usr/bin/g++",
                },
                custom_end="""RUN emacs -Q --batch""",
            ),
        ),
    ],
)
def test_build_recipe_templates(
    dockerfile: str, kiwi_xml: str, image: DevelopmentContainer
) -> None:
    image.build_recipe_type = BuildType.DOCKER
    assert (
        DOCKERFILE_TEMPLATE.render(
            DOCKERFILE_RUN="RUN",
            image=image,
            INFOHEADER="# Copyright header",
            LOG_CLEAN="##LOGCLEAN##",
            TARGET_REBUILDDB="##TARGET_REBUILDDB##",
        )
        == dockerfile
    )
    image.build_recipe_type = BuildType.KIWI
    assert KIWI_TEMPLATE.render(image=image, INFOHEADER="Copyright header") == kiwi_xml


@pytest.mark.parametrize(
    "kiwi_xml,image",
    [
        (
            """<?xml version="1.0" encoding="utf-8"?>\n<!-- SPDX-License-Identifier: MIT -->
<!--
Copyright header
-->
<!-- OBS-AddTag: opensuse/bci/bci-test:%OS_VERSION_ID_SP%-%RELEASE% opensuse/bci/bci-test:%OS_VERSION_ID_SP% opensuse/bci/bci-test:latest -->
<!-- OBS-Imagerepo: obsrepositories:/ -->

<image schemaversion="7.4" name="test-image" xmlns:suse_label_helper="com.suse.label_helper">
  <description type="system">
    <author>openSUSE Project</author>
    <contact>https://www.suse.com/</contact>
    <specification>openSUSE Tumbleweed BCI Test Container Image</specification>
  </description>
  <preferences>
    <type image="docker">
      <containerconfig
          name="opensuse/bci/bci-test"
          tag="%OS_VERSION_ID_SP%-%RELEASE%"
          additionaltags="%OS_VERSION_ID_SP%,latest">
        <labels>
          <suse_label_helper:add_prefix prefix="org.opensuse.bci.test">
            <label name="org.opencontainers.image.title" value="openSUSE Tumbleweed BCI Test"/>
            <label name="org.opencontainers.image.description" value="A test environment for containers."/>
            <label name="org.opencontainers.image.version" value="%OS_VERSION_ID_SP%-%RELEASE%"/>
            <label name="org.opencontainers.image.created" value="%BUILDTIME%"/>
            <label name="org.opencontainers.image.vendor" value="openSUSE Project"/>
            <label name="org.opencontainers.image.source" value="%SOURCEURL%"/>
            <label name="org.opencontainers.image.url" value="https://www.opensuse.org"/>
            <label name="org.opencontainers.image.ref.name" value="%OS_VERSION_ID_SP%-%RELEASE%"/>
            <label name="org.opensuse.reference" value="registry.opensuse.org/opensuse/bci/bci-test:%OS_VERSION_ID_SP%-%RELEASE%"/>
            <label name="org.openbuildservice.disturl" value="%DISTURL%"/>
            <label name="org.opensuse.release-stage" value="released"/>
            <label name="org.opensuse.lifecycle-url" value="https://en.opensuse.org/Lifetime#openSUSE_BCI"/>
          </suse_label_helper:add_prefix>
          <label name="io.artifacthub.package.readme-url" value="%SOURCEURL_WITH(README.md)%"/>
          <label name="io.artifacthub.package.logo-url" value="https://opensource.suse.com/bci/SLE_BCI_logomark_green.svg"/>
        </labels>
      </containerconfig>
    </type>
    <version>%OS_VERSION_ID_SP%.0.0</version>
    <packagemanager>zypper</packagemanager>
    <rpm-excludedocs>true</rpm-excludedocs>
  </preferences>
  <repository type="rpm-md">
    <source path="obsrepositories:/"/>
  </repository>
  <packages type="bootstrap">
    <package name="bash"/>
    <package name="ca-certificates-mozilla-prebuilt"/>
    <package name="coreutils"/>
    <package name="skelcd-EULA-test"/>
    <package name="Test-release"/>
  </packages>

</image>""".replace("__CURRENT_YEAR__", str(date.today().year)),
            OsContainer(
                name="test",
                os_version=OsVersion.TUMBLEWEED,
                support_level=SupportLevel.L3,
                package_name="test-image",
                logo_url="https://opensource.suse.com/bci/SLE_BCI_logomark_green.svg",
                is_latest=True,
                pretty_name=f"{OsVersion.TUMBLEWEED.pretty_os_version_no_dash} Test",
                custom_description="A test environment for containers.",
                from_image=None,
                build_recipe_type=BuildType.KIWI,
                package_list=[
                    Package(name, pkg_type=PackageType.BOOTSTRAP)
                    for name in (
                        "bash",
                        "ca-certificates-mozilla-prebuilt",
                        # ca-certificates-mozilla-prebuilt requires /bin/cp, which is otherwise not resolved…
                        "coreutils",
                    )
                    + tuple(("skelcd-EULA-test",))
                    + tuple(("Test-release",))
                ],
                # intentionally empty
                config_sh_script="""
""",
            ),
        ),
    ],
)
def test_os_build_recipe_templates(kiwi_xml: str, image: OsContainer) -> None:
    assert KIWI_TEMPLATE.render(image=image, INFOHEADER="Copyright header") == kiwi_xml


@pytest.mark.parametrize(
    "os_version,major_version_tag",
    [
        (OsVersion.SP7, "15"),
        (OsVersion.SL16_0, None),
        (OsVersion.SL16_1, "16"),
        (OsVersion.SL16_2, None),
        (OsVersion.TUMBLEWEED, None),
    ],
)
def test_os_container_major_version_tag(
    os_version: OsVersion, major_version_tag: str | None
) -> None:
    image = OsContainer(
        name="test",
        os_version=os_version,
        support_level=SupportLevel.L3,
        package_name="test-image",
        pretty_name="Test",
        from_image=None,
        build_recipe_type=BuildType.KIWI,
        package_list=["bash"],
    )
    tags = [tag.rsplit(":", 1)[1] for tag in image.build_tags]
    if major_version_tag:
        assert major_version_tag in tags
    else:
        assert not any(tag.isdigit() for tag in tags)


@pytest.mark.parametrize(
    "dockerfile,image",
    [
        (
            """# SPDX-License-Identifier: MIT

# Copyright header

#!UseOBSRepositories
#!ExclusiveArch: aarch64 x86_64
#!BuildTag: containers/test:%%emacs_version%%-%RELEASE%
#!BuildTag: containers/test:%%emacs_version%%
#!BuildTag: containers/test:42
#!ForceMultiVersion
#!BuildName: containers-test-42
#!BuildVersion: %%emacs_version%%
#!BuildRelease: 30
#!FilterBaseContainerPkgs
FROM registry.suse.com/bci/bci-micro:15.7 AS target
FROM bci/bci-base:15.7 AS builder
COPY --from=target / /target

RUN \\
    export CHKSTAT_ALLOW_INSECURE_MODE_IF_NO_PROC=1; \\
    zypper -n --installroot /target --gpg-auto-import-keys install --no-recommends emacs; \\
    zypper -n --installroot /target remove util-linux

# cleanup logs and temporary files
RUN zypper -n --installroot /target clean -a; \\
    ##LOGCLEAN##
# set the day of last password change to empty
RUN sed -i 's/^\\([^:]*:[^:]*:\\)[^:]*\\(:.*\\)$/\\1\\2/' /target/etc/shadow
FROM registry.suse.com/bci/bci-micro:15.7
COPY --from=builder /target /
# Define labels according to https://en.opensuse.org/Building_derived_containers
# labelprefix=com.suse.application.test
LABEL org.opencontainers.image.authors=""
LABEL org.opencontainers.image.title="Test"
LABEL org.opencontainers.image.description="Test container based on the SUSE Linux Enterprise Base Container Image."
LABEL org.opencontainers.image.version="%%emacs_version%%"
LABEL org.opencontainers.image.url="https://apps.rancher.io/applications/test"
LABEL org.opencontainers.image.created="%BUILDTIME%"
LABEL org.opencontainers.image.vendor="SUSE LLC"
LABEL org.opencontainers.image.source="%SOURCEURL%"
LABEL org.opencontainers.image.ref.name="%%emacs_version%%-%RELEASE%"
LABEL org.opensuse.reference="dp.apps.rancher.io/containers/test:%%emacs_version%%-%RELEASE%"
LABEL org.openbuildservice.disturl="%DISTURL%"
LABEL com.suse.supportlevel="techpreview"
LABEL com.suse.supportlevel.until="2024-02-01"
LABEL com.suse.eula="sle-eula"
LABEL com.suse.lifecycle-url="https://www.suse.com/lifecycle#suse-linux-enterprise-server-15"
LABEL com.suse.release-stage="released"
# endlabelprefix
LABEL org.opencontainers.image.base.name="%BASE_REFNAME%"
LABEL org.opencontainers.image.base.digest="%BASE_DIGEST%"
LABEL io.artifacthub.package.readme-url="%SOURCEURL_WITH(README.md)%"
""",
            ApplicationStackContainer(
                name="test",
                pretty_name="Test",
                supported_until=date(2024, 2, 1),
                package_list=["emacs", Package("util-linux", PackageType.DELETE)],
                package_name="test-image",
                os_version=(os_version := OsVersion.SP7),
                _publish_registry=publish_registry(os_version, app_collection=True),
                from_target_image=f"{_build_tag_prefix(os_version)}/bci-micro:{OsContainer.version_to_container_os_version(os_version)}",
                version="%%emacs_version%%",
                tag_version=42,
                min_release_counter={os_version: 30},
            ),
        ),
        (
            """# SPDX-License-Identifier: MIT

# Copyright header

#!UseOBSRepositories
#!ExclusiveArch: aarch64 x86_64
#!BuildTag: containers/git:%%git_version%%-%RELEASE%
#!BuildTag: containers/git:%%git_version%%
#!BuildTag: containers/git:42
#!ForceMultiVersion
#!BuildName: containers-git-42
#!BuildVersion: %%git_version%%
#!BuildRelease: 60
#!FilterBaseContainerPkgs
FROM registry.suse.com/bci/bci-micro:15.7 AS target
FROM bci/bci-base:15.7 AS builder
COPY --from=target / /target

RUN \\
    export CHKSTAT_ALLOW_INSECURE_MODE_IF_NO_PROC=1; \\
    zypper -n --installroot /target --gpg-auto-import-keys install --no-recommends git-core; \\
    zypper -n --installroot /target remove util-linux

# cleanup logs and temporary files
RUN zypper -n --installroot /target clean -a; \\
    ##LOGCLEAN##
# set the day of last password change to empty
RUN sed -i 's/^\\([^:]*:[^:]*:\\)[^:]*\\(:.*\\)$/\\1\\2/' /target/etc/shadow
FROM registry.suse.com/bci/bci-micro:15.7
COPY --from=builder /target /
# Define labels according to https://en.opensuse.org/Building_derived_containers
# labelprefix=com.suse.application.git
LABEL org.opencontainers.image.authors=""
LABEL org.opencontainers.image.title="Git"
LABEL org.opencontainers.image.description="Git container based on the SUSE Linux Enterprise Base Container Image."
LABEL org.opencontainers.image.version="%%git_version%%"
LABEL org.opencontainers.image.url="https://apps.rancher.io/applications/git"
LABEL org.opencontainers.image.created="%BUILDTIME%"
LABEL org.opencontainers.image.vendor="SUSE LLC"
LABEL org.opencontainers.image.source="%SOURCEURL%"
LABEL org.opencontainers.image.ref.name="%%git_version%%-%RELEASE%"
LABEL org.opensuse.reference="dp.apps.rancher.io/containers/git:%%git_version%%-%RELEASE%"
LABEL org.openbuildservice.disturl="%DISTURL%"
LABEL com.suse.supportlevel="techpreview"
LABEL com.suse.supportlevel.until="2024-02-01"
LABEL com.suse.eula="sle-eula"
LABEL com.suse.lifecycle-url="https://www.suse.com/lifecycle#suse-linux-enterprise-server-15"
LABEL com.suse.release-stage="released"
# endlabelprefix
LABEL org.opencontainers.image.base.name="%BASE_REFNAME%"
LABEL org.opencontainers.image.base.digest="%BASE_DIGEST%"
LABEL io.artifacthub.package.readme-url="%SOURCEURL_WITH(README.md)%"
""",
            ApplicationStackContainer(
                name="git",
                pretty_name="Git",
                supported_until=date(2024, 2, 1),
                package_list=["git-core", Package("util-linux", PackageType.DELETE)],
                package_name="test-image",
                os_version=(os_version := OsVersion.SP7),
                _publish_registry=publish_registry(os_version, app_collection=True),
                from_target_image=f"{_build_tag_prefix(os_version)}/bci-micro:{OsContainer.version_to_container_os_version(os_version)}",
                version="%%git_version%%",
                tag_version=42,
            ),
        ),
    ],
)
def test_appcollection_app_templates(
    dockerfile: str, image: ApplicationStackContainer
) -> None:
    assert (
        DOCKERFILE_TEMPLATE.render(
            DOCKERFILE_RUN="RUN",
            image=image,
            INFOHEADER="# Copyright header",
            LOG_CLEAN="##LOGCLEAN##",
            TARGET_REBUILDDB="##TARGET_REBUILDDB##",
        )
        == dockerfile
    )
