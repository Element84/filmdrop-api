# build python venv for inclusion into image
FROM debian:bookworm-slim AS app
ARG SETUPTOOLS_SCM_PRETEND_VERSION
RUN apt-get update && apt-get install -y git
WORKDIR /opt/filmdrop/copy
COPY --from=ghcr.io/astral-sh/uv:0.9.22 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/filmdrop/venv \
    UV_PYTHON_INSTALL_DIR=/opt/filmdrop/python
COPY uv.lock pyproject.toml .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-install-project --no-dev --extra docker
COPY . .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable --extra docker

FROM debian:bookworm-slim

COPY --from=app /opt/filmdrop/python /opt/filmdrop/python
COPY --from=app /opt/filmdrop/venv /opt/filmdrop/venv
ENV PATH=/opt/filmdrop/venv/bin:$PATH

WORKDIR /opt/filmdrop/venv

CMD ["uvicorn", "--host", "0.0.0.0", "filmdrop.api.main:app"]
