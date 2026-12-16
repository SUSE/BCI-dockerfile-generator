# The OpenShell sandbox runtime container image

![Support Level](https://img.shields.io/badge/Support_Level-techpreview-blue)
[![SLSA](https://img.shields.io/badge/SLSA_(v0.1)-Level_4-Green)](https://documentation.suse.com/sbp/security/html/SBP-SLSA4/)
[![Provenance: Available](https://img.shields.io/badge/Provenance-Available-Green)](https://documentation.suse.com/container/all/html/Container-guide/index.html#container-verify)

## Description

[OpenShell](https://github.com/ai-openshell/openshell) provides isolated environments
for executing untrusted AI and agent workloads securely.

This container image contains the static OpenShell sandbox runtime binary
(`/openshell-sandbox`). The OpenShell Podman driver side-loads this image as a
read-only volume at `/opt/openshell/bin` inside workload containers to execute
commands in an isolated environment.

## Usage

The sandbox runtime image is intended to be side-loaded as an image volume into
workload containers by the OpenShell Podman driver.

To test or execute the sandbox runtime binary directly using Podman:

```ShellSession
podman run --rm registry.suse.com/bci/openshell-sandbox:0
```

## Licensing

`SPDX-License-Identifier: Apache-2.0`

This documentation and the build recipe are licensed as Apache-2.0.
The container itself contains various software components under various open source licenses listed in the associated
Software Bill of Materials (SBOM).

This image is a technology preview. Do not use it for production.
Your feedback is welcome.
Please report any issues to the [SUSE Bugzilla](https://bugzilla.suse.com/enter_bug.cgi?product=PUBLIC%20SUSE%20Linux%20Enterprise%20Base%20Container%20Images).
