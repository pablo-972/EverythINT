FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH

WORKDIR /app

# Dependencies first, so code changes do not reinstall them.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

# Editable install on purpose: paths resolve from /app, so the work
# folder is /app/.evint (mounted as a volume).
COPY README.md main.py ./
COPY cli ./cli
COPY core ./core
RUN uv sync --locked --no-dev

RUN useradd --create-home evint \
    && mkdir -p /app/.evint \
    && chown evint /app/.evint
USER evint

ENTRYPOINT ["evint"]
CMD ["--help"]
