#!/bin/sh
# Start do container no Railway (CMD do Dockerfile). Mesmas etapas de antes do Dockerfile:
# estáticos do admin → migrations → servidor. O deploy só recebe tráfego depois que
# /api/v1/saude/ responde (healthcheck em railway.json).
set -e
python manage.py collectstatic --noinput
python manage.py migrate --noinput
# gthread: 2 processos × 4 threads. Timeout de 120 s para a análise de documentos com IA (entrega 6).
exec gunicorn config.wsgi \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers 2 --threads 4 --worker-class gthread \
    --timeout 120 \
    --log-file -
