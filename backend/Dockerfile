FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app/backend
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/data && chown appuser:appuser /app/data

COPY app ./app
COPY alembic ./alembic
COPY alembic.ini .

USER appuser
EXPOSE 8000
# Sem JWT_SECRET_KEY configurada, gera uma chave aleatória na primeira inicialização e
# a guarda no volume (JWT_SECRET_KEY_FILE). Nenhum segredo fica no repositório.
CMD ["sh", "-c", "if [ -z \"$JWT_SECRET_KEY\" ] && [ -n \"$JWT_SECRET_KEY_FILE\" ] && [ ! -s \"$JWT_SECRET_KEY_FILE\" ]; then echo 'JWT_SECRET_KEY vazia: gerando chave aleatoria em JWT_SECRET_KEY_FILE.' >&2; (umask 077 && python -c 'import secrets; print(secrets.token_urlsafe(32))' > \"$JWT_SECRET_KEY_FILE\"); fi; python -m alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
