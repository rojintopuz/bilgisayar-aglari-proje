# Sabit sürüm + digest (latest yasak), compose.yaml ile aynı imaj
FROM python:3.14.11-slim-trixie@sha256:f184ac0582d6fbb935f7398493e0e2dc0a378afb0ee0ce9fe9cf42529e419f76

WORKDIR /app
COPY app.py .

RUN useradd --no-create-home appuser
USER appuser

ENV PORT=8080
EXPOSE 8080

CMD ["python", "app.py"]
