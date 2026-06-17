#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE_NAME="${IMAGE_NAME:-ptcg-simulation}"
VENV_VOLUME="${VENV_VOLUME:-${IMAGE_NAME}-venv}"

deps_hash() {
  openssl dgst -sha256 "${ROOT_DIR}/Dockerfile" | awk '{print $2}'
}

build_image_if_needed() {
  local hash stored=""

  hash="$(deps_hash)"

  if [[ "${REBUILD_IMAGE:-}" != "1" ]] \
    && docker image inspect "${IMAGE_NAME}" >/dev/null 2>&1; then
    stored="$(
      docker image inspect -f '{{ index .Config.Labels "ptcg.deps-hash" }}' "${IMAGE_NAME}" \
        2>/dev/null \
        || true
    )"
    if [[ "${stored}" == "${hash}" ]]; then
      return
    fi
  fi

  docker build --platform linux/amd64 \
    --label "ptcg.deps-hash=${hash}" \
    -t "${IMAGE_NAME}" \
    "${ROOT_DIR}"
}

build_image_if_needed

if [[ "${BUILD_ONLY:-}" == "1" ]]; then
  exit 0
fi

docker run --rm --platform linux/amd64 \
  -v "${ROOT_DIR}:/app" \
  -v "${VENV_VOLUME}:/app/.venv" \
  -w /app \
  "${IMAGE_NAME}" \
    bash -c 'uv sync --frozen --no-dev && uv run ptcg-battle "$@"' _ "$@"
