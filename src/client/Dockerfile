# T11 - client1/client2 test istemcisi (Grup 4)
FROM debian:trixie-slim@sha256:353279db7fe205451ab3aaf24621c31ce51c344b72fc8a1e9e8003dc03833747
ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      bind9-dnsutils curl openssl ca-certificates tcpdump \
      iproute2 iputils-ping mosquitto-clients \
 && rm -rf /var/lib/apt/lists/*
CMD ["sleep", "infinity"]
