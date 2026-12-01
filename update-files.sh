#!/bin/bash
# SPDX-License-Identifier: MIT
# Copyright 2022-2024 SUSE LLC
#
# Note: when fetching external files, make sure to include their license declarations!
#
set -ex

mkdir -p src/bci_build/package/{postgres,nginx,grafana,mariadb,postfix/entrypoint/ldap}

### postgres: PostgreSQL license
curl -sf -o src/bci_build/package/postgres/LICENSE https://raw.githubusercontent.com/docker-library/postgres/master/LICENSE
curl -sf -o src/bci_build/package/postgres/entrypoint.sh https://raw.githubusercontent.com/docker-library/postgres/master/docker-entrypoint.sh

### nginx BSD-2-Clause
curl -sf -o src/bci_build/package/nginx/LICENSE https://raw.githubusercontent.com/nginxinc/docker-nginx/master/LICENSE
curl -sf -o src/bci_build/package/nginx/docker-entrypoint.sh https://raw.githubusercontent.com/nginxinc/docker-nginx/master/entrypoint/docker-entrypoint.sh
curl -sf -o src/bci_build/package/nginx/20-envsubst-on-templates.sh https://raw.githubusercontent.com/nginxinc/docker-nginx/master/entrypoint/20-envsubst-on-templates.sh
curl -sf -o src/bci_build/package/nginx/30-tune-worker-processes.sh https://raw.githubusercontent.com/nginxinc/docker-nginx/master/entrypoint/30-tune-worker-processes.sh

patch src/bci_build/package/nginx/docker-entrypoint.sh src/bci_build/package/nginx/sles-entrypoint.patch -o src/bci_build/package/nginx/docker-entrypoint.sles.sh

### grafana: AGPL
curl -sf -o src/bci_build/package/grafana/LICENSE https://raw.githubusercontent.com/grafana/grafana/main/LICENSE
curl -sf -o src/bci_build/package/grafana/run.sh https://raw.githubusercontent.com/grafana/grafana/main/packaging/docker/run.sh

### mariadb: GPLv2
command -v jq > /dev/null || { echo "we need jq installed for update to work"; exit 1; }
rm -f src/bci_build/package/mariadb/*/entrypoint.sh src/bci_build/package/mariadb/*/healthcheck.sh
for v in $(jq -r '.mariadb | .latest | .[]' src/bci_build/package/package_versions.json | cut -d. -f1-2 | sort -u); do
    mkdir -p "src/bci_build/package/mariadb/$v"
    upstream_version=$v
    test "$v" = "13.0" && { echo "upstream already dropped 13.0 while we stil have it in openSUSE Tumbleweed";
        git restore src/bci_build/package/mariadb/$v/entrypoint.sh src/bci_build/package/mariadb/$v/healthcheck.sh
        continue;
    }
    curl -sf -o "src/bci_build/package/mariadb/$v/LICENSE" "https://raw.githubusercontent.com/MariaDB/mariadb-docker/master/LICENSE"
    curl -sf -o "src/bci_build/package/mariadb/$v/entrypoint.sh" "https://raw.githubusercontent.com/MariaDB/mariadb-docker/master/$upstream_version/docker-entrypoint.sh"
    curl -sf -o "src/bci_build/package/mariadb/$v/healthcheck.sh" "https://raw.githubusercontent.com/MariaDB/mariadb-docker/master/$upstream_version/healthcheck.sh"
done

# TODO add license to upstream helm chart repo and fetch it here
curl -sf -o src/bci_build/package/templates/rmt_helm_chart_readme.j2 https://raw.githubusercontent.com/SUSE/helm-charts/main/rmt-helm/README.md

### postfix: MIT
curl -sf -o src/bci_build/package/postfix/entrypoint/entrypoint.sh https://raw.githubusercontent.com/thkukuk/containers-mailserver/master/postfix/entrypoint.sh
curl -sf -o src/bci_build/package/postfix/entrypoint/ldap/smtpd_sender_login_maps https://raw.githubusercontent.com/thkukuk/containers-mailserver/master/postfix/ldap/smtpd_sender_login_maps
curl -sf -o src/bci_build/package/postfix/entrypoint/ldap/virtual_alias_domains https://raw.githubusercontent.com/thkukuk/containers-mailserver/master/postfix/ldap/virtual_alias_domains
curl -sf -o src/bci_build/package/postfix/entrypoint/ldap/virtual_alias_maps https://raw.githubusercontent.com/thkukuk/containers-mailserver/master/postfix/ldap/virtual_alias_maps
curl -sf -o src/bci_build/package/postfix/entrypoint/ldap/virtual_gid_maps https://raw.githubusercontent.com/thkukuk/containers-mailserver/master/postfix/ldap/virtual_gid_maps
curl -sf -o src/bci_build/package/postfix/entrypoint/ldap/virtual_mailbox_maps https://raw.githubusercontent.com/thkukuk/containers-mailserver/master/postfix/ldap/virtual_mailbox_maps
curl -sf -o src/bci_build/package/postfix/entrypoint/ldap/virtual_uid_maps https://raw.githubusercontent.com/thkukuk/containers-mailserver/master/postfix/ldap/virtual_uid_maps

patch src/bci_build/package/postfix/entrypoint/entrypoint.sh src/bci_build/package/postfix/entrypoint/sles-entrypoint.patch -o src/bci_build/package/postfix/entrypoint/entrypoint.sles.sh

### nvidia-driver: NVIDIA DEEP LEARNING CONTAINER LICENSE
curl -sf -o src/bci_build/package/nvidia-driver/NGC-DL-CONTAINER-LICENSE https://gitlab.com/nvidia/container-images/cuda/-/raw/master/NGC-DL-CONTAINER-LICENSE

### rabbitmq: MIT
curl -sf -o src/bci_build/package/rabbitmq-server/entrypoint.sh  https://raw.githubusercontent.com/docker-library/rabbitmq/refs/heads/master/docker-entrypoint.sh
curl -sf -o src/bci_build/package/rabbitmq-server/10-defaults.conf https://raw.githubusercontent.com/docker-library/rabbitmq/refs/heads/master/4.2/alpine/10-defaults.conf
curl -sf -o src/bci_build/package/rabbitmq-server/20-management_agent.disable_metrics_collector.conf https://raw.githubusercontent.com/docker-library/rabbitmq/refs/heads/master/4.2/ubuntu/20-management_agent.disable_metrics_collector.conf
