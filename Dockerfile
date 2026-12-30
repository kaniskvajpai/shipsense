FROM node:22-alpine AS frontend
WORKDIR /build
COPY web/package*.json ./
RUN npm ci --no-audit --no-fund
COPY web/index.html web/vite.config.js ./
COPY web/src ./src
RUN npm run build
FROM python:3.12-slim
WORKDIR /app
COPY requirements-web.txt requirements-postgres.txt ./
RUN pip install --no-cache-dir -r requirements-web.txt -r requirements-postgres.txt \
 && groupadd --system shipsense && useradd --system --gid shipsense --create-home shipsense
COPY api ./api
COPY ml ./ml
COPY benchmarks/v2 ./benchmarks/v2
COPY benchmarks/v3 ./benchmarks/v3
COPY benchmarks/v4 ./benchmarks/v4
RUN mkdir -p /var/lib/shipsense && chown shipsense:shipsense /var/lib/shipsense
COPY --from=frontend /build/dist ./web/dist
USER shipsense
ENV PORT=8000 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 SHIPSENSE_RUNTIME_DIR=/var/lib/shipsense SHIPSENSE_PUBLIC_MODE=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.getenv('PORT','8000')+'/api/health',timeout=2)"
CMD ["sh","-c","exec uvicorn api.main:app --host 0.0.0.0 --port ${PORT}"]
