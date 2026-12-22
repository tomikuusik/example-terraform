# The tools of CI, each copied from its official image, in the versions of mise.toml. The checkout is mounted at /repo.
FROM docker.io/library/alpine:3.23

RUN apk add --no-cache bash

COPY --from=ghcr.io/opentofu/opentofu:1.13.9-minimal /usr/local/bin/tofu /usr/local/bin/
COPY --from=ghcr.io/terraform-linters/tflint:v0.66.0 /usr/local/bin/tflint /usr/local/bin/
COPY --from=ghcr.io/jqlang/jq:1.8.2 /jq /usr/local/bin/

WORKDIR /repo
