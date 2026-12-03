FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

COPY main.py ./
COPY cli ./cli
COPY config ./config
COPY core ./core

RUN useradd --create-home evint \
    && mkdir -p /app/.evint \
    && chown evint /app/.evint
USER evint

ENTRYPOINT ["python", "main.py"]
CMD ["--help"]
