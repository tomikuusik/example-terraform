# The tools that CI and scripts/container run, each copied from its official image. The checkout is mounted at /repo.
# Keep the versions the same as in mise.toml.
FROM docker.io/library/debian:trixie-slim

RUN apt-get update \
 && apt-get install --yes --no-install-recommends ca-certificates git \
 && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/opentofu/opentofu:1.13.9-minimal /usr/local/bin/tofu /usr/local/bin/
COPY --from=ghcr.io/terraform-linters/tflint:v0.66.0 /usr/local/bin/tflint /usr/local/bin/
COPY --from=ghcr.io/jqlang/jq:1.8.2 /jq /usr/local/bin/
# dev-only:start
COPY --from=docker.io/koalaman/shellcheck:v0.11.0 /bin/shellcheck /usr/local/bin/
COPY --from=ghcr.io/astral-sh/uv:0.13.8 /uv /usr/local/bin/
# Not the .venv of the mounted checkout: that one belongs to the host.
ENV UV_PROJECT_ENVIRONMENT=/tmp/venv
# dev-only:end

# The caller's user ID has no home folder in the image.
ENV HOME=/tmp
WORKDIR /repo
