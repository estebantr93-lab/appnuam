FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Archivos estáticos listos para servirse con DEBUG=False (WhiteNoise).
RUN DJANGO_DEBUG=False DJANGO_SECRET_KEY=solo-para-collectstatic python manage.py collectstatic --noinput

RUN useradd --create-home --uid 1000 nuam \
    && mkdir -p /app/media /app/logs \
    && chown -R nuam /app/media /app/logs
USER nuam

EXPOSE 8000
CMD ["sh", "docker/iniciar.sh"]
