FROM debian:trixie-slim

ARG TOFU_VERSION=1.13.9
ARG SOPS_VERSION=3.13.3
ARG AGE_VERSION=1.3.2
ARG JQ_VERSION=1.8.2
ARG UV_VERSION=0.13.8
ARG PYTHON_VERSION=3.14
ARG SHELLCHECK_VERSION=0.11.0
ARG ACTIONLINT_VERSION=1.7.12
ARG HADOLINT_VERSION=2.15.1
ARG TFLINT_VERSION=0.66.0
ARG AGE_SHA256=cbe24006683f8eb669266162894b9a522a1af52f2665fbc63a4bb032ed26ac10
ARG SHELLCHECK_SHA256=8c3be12b05d5c177a04c29e3c78ce89ac86f1595681cab149b65b97c4e227198

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl git openssl unzip xz-utils \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /tmp
RUN base="https://github.com/opentofu/opentofu/releases/download/v${TOFU_VERSION}" \
 && zip="tofu_${TOFU_VERSION}_linux_amd64.zip" \
 && curl -fsSLO "${base}/${zip}" \
 && curl -fsSL "${base}/tofu_${TOFU_VERSION}_SHA256SUMS" | grep " ${zip}\$" | sha256sum -c - \
 && unzip -q "${zip}" tofu -d /usr/local/bin \
 && rm "${zip}" \
 && tofu version

RUN base="https://github.com/getsops/sops/releases/download/v${SOPS_VERSION}" \
 && bin="sops-v${SOPS_VERSION}.linux.amd64" \
 && curl -fsSLO "${base}/${bin}" \
 && curl -fsSL "${base}/sops-v${SOPS_VERSION}.checksums.txt" | grep " ${bin}\$" | sha256sum -c - \
 && install -m 0755 "${bin}" /usr/local/bin/sops \
 && rm "${bin}" \
 && sops --version

RUN tar="age-v${AGE_VERSION}-linux-amd64.tar.gz" \
 && curl -fsSLO "https://github.com/FiloSottile/age/releases/download/v${AGE_VERSION}/${tar}" \
 && echo "${AGE_SHA256}  ${tar}" | sha256sum -c - \
 && tar -xzf "${tar}" --strip-components=1 -C /usr/local/bin age/age age/age-keygen \
 && rm "${tar}" \
 && age --version

RUN base="https://github.com/jqlang/jq/releases/download/jq-${JQ_VERSION}" \
 && curl -fsSLO "${base}/jq-linux-amd64" \
 && curl -fsSL "${base}/sha256sum.txt" | grep " jq-linux-amd64\$" | sha256sum -c - \
 && install -m 0755 jq-linux-amd64 /usr/local/bin/jq \
 && rm jq-linux-amd64 \
 && jq --version

RUN tar="shellcheck-v${SHELLCHECK_VERSION}.linux.x86_64.tar.xz" \
 && curl -fsSLO "https://github.com/koalaman/shellcheck/releases/download/v${SHELLCHECK_VERSION}/${tar}" \
 && echo "${SHELLCHECK_SHA256}  ${tar}" | sha256sum -c - \
 && tar -xJf "${tar}" --strip-components=1 -C /usr/local/bin "shellcheck-v${SHELLCHECK_VERSION}/shellcheck" \
 && rm "${tar}" \
 && shellcheck --version

RUN base="https://github.com/rhysd/actionlint/releases/download/v${ACTIONLINT_VERSION}" \
 && tar="actionlint_${ACTIONLINT_VERSION}_linux_amd64.tar.gz" \
 && curl -fsSLO "${base}/${tar}" \
 && curl -fsSL "${base}/actionlint_${ACTIONLINT_VERSION}_checksums.txt" | grep " ${tar}\$" | sha256sum -c - \
 && tar -xzf "${tar}" -C /usr/local/bin actionlint \
 && rm "${tar}" \
 && actionlint -version

RUN base="https://github.com/hadolint/hadolint/releases/download/v${HADOLINT_VERSION}" \
 && curl -fsSLO "${base}/hadolint-linux-x86_64" \
 && curl -fsSL "${base}/checksums.sha256" | grep "[*]hadolint-linux-x86_64\$" | sha256sum -c - \
 && install -m 0755 hadolint-linux-x86_64 /usr/local/bin/hadolint \
 && rm hadolint-linux-x86_64 \
 && hadolint --version

RUN base="https://github.com/terraform-linters/tflint/releases/download/v${TFLINT_VERSION}" \
 && zip="tflint_linux_amd64.zip" \
 && curl -fsSLO "${base}/${zip}" \
 && curl -fsSL "${base}/checksums.txt" | grep " ${zip}\$" | sha256sum -c - \
 && unzip -q "${zip}" tflint -d /usr/local/bin \
 && rm "${zip}" \
 && tflint --version

RUN base="https://github.com/astral-sh/uv/releases/download/${UV_VERSION}" \
 && tar="uv-x86_64-unknown-linux-gnu.tar.gz" \
 && curl -fsSLO "${base}/${tar}" \
 && curl -fsSL "${base}/${tar}.sha256" | sha256sum -c - \
 && tar -xzf "${tar}" --strip-components=1 -C /usr/local/bin uv-x86_64-unknown-linux-gnu/uv \
 && rm "${tar}" \
 && uv --version

ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_PYTHON_INSTALL_DIR=/opt/python UV_CACHE_DIR=/tmp/uv-cache UV_LINK_MODE=copy
WORKDIR /repo
COPY pyproject.toml uv.lock ./
COPY tools/src tools/src
COPY bootstrap/src bootstrap/src
RUN uv python install "${PYTHON_VERSION}" \
 && uv sync --frozen \
 && rm -rf /tmp/uv-cache \
 && /opt/venv/bin/python --version

ENV PATH="/opt/venv/bin:/repo/bin:${PATH}" UV_NO_SYNC=1 UV_OFFLINE=1 UV_PYTHON_DOWNLOADS=never TF_IN_AUTOMATION=1 HOME=/tmp
CMD ["bash"]
