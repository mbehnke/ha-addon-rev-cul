ARG BUILD_FROM=ghcr.io/home-assistant/base:3.23
FROM ${BUILD_FROM}

RUN apk add --no-cache python3 py3-pip jq

WORKDIR /app
COPY requirements.txt ./
RUN pip3 install --no-cache-dir --break-system-packages -r requirements.txt
COPY mqtt_bridge.py protocols.py ./

COPY rootfs /

LABEL \
    org.opencontainers.image.title="REV CUL Controller" \
    org.opencontainers.image.description="Steuert REV 008342 Funksteckdosen ueber Busware CUL V3" \
    org.opencontainers.image.source="https://github.com/mbehnke/ha-addon-rev-cul"
