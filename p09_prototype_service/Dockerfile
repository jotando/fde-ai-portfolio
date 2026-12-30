# Construire depuis la racine du dépôt :
#   docker build -f p09_prototype_service/Dockerfile -t assistant:1.0 .
FROM python:3.13-slim AS dependances
RUN pip install --no-cache-dir --quiet uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-cache --only-group service

FROM python:3.13-slim
WORKDIR /app
COPY --from=dependances /app/.venv .venv
COPY commun/ commun/
COPY p08_rag_securise/ p08_rag_securise/
COPY p09_prototype_service/ p09_prototype_service/
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "p09_prototype_service.service:creer", "--factory", "--host", "0.0.0.0", "--port", "8000", \
     "--no-access-log", "--timeout-graceful-shutdown", "25"]
