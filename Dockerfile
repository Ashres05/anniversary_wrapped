FROM public.ecr.aws/lambda/python:3.11

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV MPLBACKEND=Agg
ENV MPLCONFIGDIR=/tmp/matplotlib

WORKDIR ${LAMBDA_TASK_ROOT}

# Copy workspace root files and every member's pyproject.toml
COPY pyproject.toml uv.lock ./
COPY backend/pyproject.toml ./backend/
COPY etl/pyproject.toml ./etl/

RUN uv export --locked --no-dev --no-editable --no-emit-workspace --package "backend" -o requirements.txt && \
    uv pip install --system --no-cache -r requirements.txt

COPY backend/src/ ./src/

CMD ["src.main.handler"]