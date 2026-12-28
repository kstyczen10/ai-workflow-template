# Container image for releasenote (Spec 003, ADR-0015). Usage: docs/docker.md.
# Every image is pinned by version and digest. The uv version equals UV_VERSION in CI.

FROM ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f AS uv

FROM python:3.13.18-slim-trixie@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_PYTHON=/usr/local/bin/python UV_PYTHON_DOWNLOADS=never UV_NO_CACHE=1
WORKDIR /src
COPY pyproject.toml README.md LICENSE ./
COPY docker/build-constraints.txt docker/
COPY src/releasenote/ src/releasenote/
# --no-config: only the constraints file counts, not the pins for uv in pyproject.toml (ADR-0018).
RUN uv build --wheel --no-config --build-constraint docker/build-constraints.txt --require-hashes -o /dist
# The lock file is a leftover of uv and does not belong to the package.
RUN --network=none uv pip install --no-index --no-deps --target /opt/site /dist/*.whl \
    && rm -f /opt/site/.lock

# Only the installed package is added to the Python base image.
FROM python:3.13.18-slim-trixie@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f
COPY --from=build /opt/site/ /usr/local/lib/python3.13/site-packages/
WORKDIR /work
USER 10001:10001
# Isolated mode ignores PYTHON* variables and modules in the working directory.
ENTRYPOINT ["/usr/local/bin/python", "-I", "-m", "releasenote"]
