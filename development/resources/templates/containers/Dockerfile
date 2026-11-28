# Requires a reviewed preloaded image. Supply BASE_IMAGE as name@sha256:actual_digest.
# Inspect/preload the exact local image before building; no image/runtime is included.
# --pull=false --network=none does not deny registry lookup for a missing base.
# Offline proof requires network denial for the daemon/build service as well.
ARG BASE_IMAGE
FROM ${BASE_IMAGE}
WORKDIR /workspace
COPY . /workspace
USER 65532:65532
