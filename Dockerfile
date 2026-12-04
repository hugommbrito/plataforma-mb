# syntax=docker/dockerfile:1
# Imagem única do Railway: o Node compila a SPA (frontend/) e a imagem final é só Python,
# com o build do Vite em frontend/dist, servido pelo WhiteNoise (ver WHITENOISE_ROOT no settings).

FROM node:22-alpine AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
# Usa os tipos da API já versionados (src/api/schema.d.ts); não precisa do Django aqui.
RUN npm run build


FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
COPY --from=frontend /frontend/dist ./frontend/dist

# Roda sem root. O collectstatic do start.sh escreve em /app/staticfiles.
RUN useradd --create-home --uid 1000 app && chown -R app:app /app
USER app

CMD ["sh", "start.sh"]
