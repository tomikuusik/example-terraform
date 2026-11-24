FROM debian:trixie-slim

ARG TOFU_VERSION=1.13.9
ARG TARGETARCH=amd64

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# hadolint ignore=DL3008
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl jq unzip \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /tmp
RUN base="https://github.com/opentofu/opentofu/releases/download/v${TOFU_VERSION}" \
 && zip="tofu_${TOFU_VERSION}_linux_${TARGETARCH}.zip" \
 && curl -fsSLO "${base}/${zip}" \
 && curl -fsSL "${base}/tofu_${TOFU_VERSION}_SHA256SUMS" | grep " ${zip}\$" | sha256sum -c - \
 && unzip -q "${zip}" tofu -d /usr/local/bin \
 && rm "${zip}" \
 && tofu version

ENV PATH="/repo/bin:${PATH}" TF_IN_AUTOMATION=1
WORKDIR /repo
CMD ["bash"]
