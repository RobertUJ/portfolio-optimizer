# Same image runs locally, on AWS Lambda (through Lambda Web Adapter) and on ECS Fargate.
FROM public.ecr.aws/docker/library/python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.14 /uv /bin/uv
# The adapter is a Lambda extension: outside Lambda it is inert.
COPY --from=public.ecr.aws/awsguru/aws-lambda-adapter:1.1.0 /lambda-adapter /opt/extensions/lambda-adapter

ENV PORT=8080 \
    AWS_LWA_READINESS_CHECK_PATH=/health \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Dependencies first, in their own layer: they change far less often than the code.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-default-groups --no-install-project

COPY README.md ./
COPY src ./src
RUN uv sync --frozen --no-default-groups

EXPOSE 8080
CMD ["/app/.venv/bin/uvicorn", "portfolio_optimizer.adapters.inbound.http.app:app", "--host", "0.0.0.0", "--port", "8080"]
