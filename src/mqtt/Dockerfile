# T09/T10 - sensor1, sensor2 ve collector aynı imajı kullanır (Grup 4)
# Sabit sürüm + digest (latest yasak), compose.yaml ile aynı imaj
FROM python:3.14.11-slim-trixie@sha256:f184ac0582d6fbb935f7398493e0e2dc0a378afb0ee0ce9fe9cf42529e419f76
ARG DEBIAN_FRONTEND=noninteractive
# iproute2 + ping: scripts/netem.sh için; mosquitto-clients: T13 yetki testleri için
RUN apt-get update \
 && apt-get install -y --no-install-recommends iproute2 iputils-ping mosquitto-clients \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY ortak.py sensor.py collector.py ./
ENV PYTHONUNBUFFERED=1
CMD ["python", "sensor.py"]
