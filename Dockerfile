FROM python:3.12.14-slim
WORKDIR /app
ENV PYTHONPATH=/app/src PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN --mount=type=secret,id=ca,target=/tmp/trust.pem if [ -f /tmp/trust.pem ]; then export PIP_CERT=/tmp/trust.pem; fi; pip install --no-cache-dir --require-hashes -r requirements.txt
COPY src src
COPY alembic alembic
COPY alembic.ini .
RUN chmod -R a+rX /app
USER 10001
CMD ["python","-m","commerce","api"]
