# One image recipe for laptops, GitHub and the server.
#   dev:  has the test and lint tools, and reloads when code changes
#   prod: only what the live backend needs

FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

# Opens every kind of recording a phone or browser can make. Installing it also brings graphics
# tools we never use, so take only the files it needs. That makes the image about 300 MB smaller.
FROM python:3.13-slim AS ffmpeg
RUN apt-get update \
    && apt-get install --yes --no-install-recommends ffmpeg \
    && mkdir /opt/ffmpeg \
    && ldd /usr/bin/ffmpeg | grep -o '/[^ ]*' | xargs cp --dereference --target-directory /opt/ffmpeg \
    && cp /usr/bin/ffmpeg /opt/ffmpeg/ \
    && printf '#!/bin/sh\nLD_LIBRARY_PATH=/opt/ffmpeg exec /opt/ffmpeg/ffmpeg "$@"\n' > /opt/ffmpeg/run \
    && chmod +x /opt/ffmpeg/run

FROM python:3.13-slim AS base
# Libraries live outside /app, so sharing your code folder does not hide them.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
COPY --from=uv /uv /usr/local/bin/uv
COPY --from=ffmpeg /opt/ffmpeg /opt/ffmpeg
RUN ln -s /opt/ffmpeg/run /usr/local/bin/ffmpeg && ffmpeg -version > /dev/null
WORKDIR /app
COPY pyproject.toml uv.lock ./

FROM base AS dev
RUN uv sync --locked --no-cache
# Tool caches go to /tmp, so they never appear in your code folder.
ENV HOME=/tmp \
    UV_CACHE_DIR=/tmp/uv \
    RUFF_CACHE_DIR=/tmp/ruff \
    MYPY_CACHE_DIR=/tmp/mypy
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

FROM base AS prod
RUN uv sync --locked --no-dev --no-cache
COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app
# Copies of covers. The live server puts a volume here
RUN install --directory --owner nobody /covers
USER nobody
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
