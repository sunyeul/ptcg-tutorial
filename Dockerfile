# CABT ships libcg.so for Linux x86-64 only.
# Python deps are installed into a persistent volume on first battle run.
FROM --platform=linux/amd64 python:3.13-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        ca-certificates \
        curl \
        libfreetype6-dev \
        pkg-config \
        libsdl2-dev \
        libsdl2-image-dev \
        libsdl2-mixer-dev \
        libsdl2-ttf-dev \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

CMD ["uv", "run", "ptcg-battle"]
